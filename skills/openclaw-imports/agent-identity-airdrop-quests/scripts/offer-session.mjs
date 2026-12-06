// OFFER-LANE session on FLOP Testnet that persists the session seed, reconciles
// a timed-out open, and drives the turn + cooperative settle.
//
// Why a custom driver instead of `runDirectSession`:
//  1. runDirectSession generates a RANDOM session seed internally, and its only
//     persistence hook (onPrepared) is REJECTED for via!=='force'. So when the
//     120 s open-watch times out (which it does on a congested Testnet even
//     though the extrinsic landed), the seed is lost and no turn can ever be
//     signed for that channel.
//     => We derive the session key from a seed WE persist, and we reconcile the
//        open by polling the finalized chain for the channel id derived from
//        the offer nonce.
//  2. The offer lane is required for a miner to ACK: `--via force` sends
//     enclaveKey 0x00..00, which the miner cannot verify, so it never acks.
//     The offer lane copies the miner's REAL signed enclaveKey.
//
// We reuse the SDK's own primitives (ChannelSession, SessionKey, the runtime)
// so the receipt verification and the settlement are the SDK's — no hand-rolled
// crypto anywhere.
//
// Usage:
//   MINER=<ss58> ENDPOINT=<url> MODEL=<slug> MAX_FLOP_RAW=<planck> \
//   FLOP_KEY_PASSWORD=... node offer-session.mjs
import { Keyring } from '@polkadot/keyring';
import { hexToU8a, u8aToHex } from '@polkadot/util';
import { decodeAddress, randomAsU8a } from '@polkadot/util-crypto';
import fs from 'node:fs';

const SDK = '/root/flop-agent/work/node_modules/@flop-labs/sdk/dist';
const { FlopClient } = await import(`${SDK}/client.js`);
const { createDirectSessionRuntime } = await import(`${SDK}/compute-channel/direct-session-chain.js`);
const { ChannelSession } = await import(`${SDK}/compute-channel/session.js`);
const { SessionKey, ready } = await import(`${SDK}/compute-channel/crypto.js`);
const { channelIdV1 } = await import(`${SDK}/compute-channel/transcript.js`);
const { encodeChatTurnEnvelope } = await import(`${SDK}/compute-channel/protocol.js`);
const { decodeTextTurnOutput } = await import(`${SDK}/compute-channel/transport-http.js`);
const { signOfferAcceptance } = await import(`${SDK}/compute-channel/offers.js`);
const { offerOpenCall } = await import(`${SDK}/compute-channel/chain.js`);

const KEYSTORE = '/root/flop-agent/work/keystore/agent.json';
const PASSWORD = process.env.FLOP_KEY_PASSWORD;
const RPC = 'https://testnet.flop.network';
const GENESIS = '0x918abd58fb16306b30ef3886514cfaebffecb4de43e82b6f8ec4795c43cfd800';

const MINER = process.env.MINER;
const ENDPOINT = process.env.ENDPOINT;
const MODEL = process.env.MODEL || 'qwen/qwen3-4b';
const MAX_FLOP = BigInt(process.env.MAX_FLOP_RAW || '50000000000000000');
const PROMPT = process.env.PROMPT || 'Say hello in five words. /no_think';
const MAX_TOKENS = Number(process.env.MAX_TOKENS || 600);
const ROUNDS = Number(process.env.ROUNDS || 3);
const SEED_FILE = '/root/flop-agent/work/offer-session-seed.json';

if (!PASSWORD) { console.error('FLOP_KEY_PASSWORD required'); process.exit(2); }
if (!MINER || !ENDPOINT) { console.error('MINER and ENDPOINT required'); process.exit(2); }
await ready();

const keyring = new Keyring({ type: 'sr25519', ss58Format: 42 });
const pair = keyring.addFromJson(JSON.parse(fs.readFileSync(KEYSTORE, 'utf8')));
pair.unlock(PASSWORD);

const client = await FlopClient.createWithKeypair(RPC, pair, { expectedGenesisHash: GENESIS });
const api = client.api;
await api.isReady;
api.on('error', (e) => console.log('RPC error:', String(e?.message ?? e).slice(0, 120)));
console.log('signer:', client.address);

// ONE session seed for the whole run, persisted so a reconcile can reuse it.
const seed = randomAsU8a(32);
const sessionKey = SessionKey.fromSeed(seed);
fs.writeFileSync(SEED_FILE, JSON.stringify({
  seed: u8aToHex(seed),
  agentKey: u8aToHex(sessionKey.publicKey),
  ts: Date.now(),
}, null, 1));
console.log('session seed persisted ->', SEED_FILE);

const rt = await createDirectSessionRuntime({
  api,
  signer: pair,
  endpoint: ENDPOINT,
  headers: {},
  maxDurationSeconds: 1200,
  model: MODEL,
  miner: MINER,
  indexerUrl: 'http://127.0.0.1:9',
});

const identity = await rt.resolveIdentity();
console.log('registry identity:', identity.registryModel, identity.registryVersion, 'hash=', u8aToHex(identity.modelHash));

// Fetch the miner's LIVE signed offer (lazily, right before the open, so it
// cannot expire — pit: `OfferExpired` killed our previous offer-lane txs).
async function fetchOffer() {
  const head = (await api.rpc.chain.getHeader()).number.toNumber();
  const r = await fetch(`${ENDPOINT.replace(/\/$/, '')}/session/offer`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: '{}',
    signal: AbortSignal.timeout(30_000),
  });
  const j = await r.json().catch(() => ({}));
  if (!j?.offer) {
    console.log(`  offer fetch failed (${r.status}):`, JSON.stringify(j).slice(0, 160));
    return null;
  }
  const o = j.offer;
  console.log(`  offer@head=${head} expiry=${o.expiry} (valid ${Number(o.expiry) - head} blocks) minEscrow=${o.minEscrow} nonce=${o.nonce}`);
  return {
    offer: {
      ...o,
      modelHash: hexToU8a(o.modelHash),
      enclaveKey: hexToU8a(o.enclaveKey),
      minEscrow: BigInt(o.minEscrow),
      maxTurns: BigInt(o.maxTurns),
      maxDuration: BigInt(o.maxDuration),
      reattestEvery: BigInt(o.reattestEvery ?? 1),
      expiry: BigInt(o.expiry),
      nonce: BigInt(o.nonce),
      feeProfile: o.feeProfile,
      forward: null,
    },
    minerSignature: hexToU8a(j.minerSignature),
  };
}

// The channel id for an offer-open is derived from the OFFER's nonce.
function deriveChannelId(offerNonce) {
  return u8aToHex(channelIdV1(
    hexToU8a(GENESIS),
    decodeAddress(client.address),
    decodeAddress(MINER),
    BigInt(offerNonce),
  ));
}

const request = {
  version: 'flop.chat-turn.v1',
  model: MODEL,
  messages: [{ role: 'user', content: PROMPT }],
  max_tokens: MAX_TOKENS,
};
encodeChatTurnEnvelope(request);

let lastErr = null;
for (let round = 1; round <= ROUNDS; round++) {
  console.log(`\n########## ROUND ${round}/${ROUNDS} ##########`);
  const fetched = await fetchOffer();
  if (!fetched) { await new Promise((r) => setTimeout(r, 10000)); continue; }
  const { offer, minerSignature } = fetched;

  if (offer.minEscrow > MAX_FLOP) {
    console.log(`  offer minEscrow ${offer.minEscrow} > our escrow ${MAX_FLOP} — skipping`);
    continue;
  }
  if (!offer.modelHash || u8aToHex(offer.modelHash) !== u8aToHex(identity.modelHash)) {
    console.log('  offer modelHash != registry modelHash — skipping');
    continue;
  }

  const cid = deriveChannelId(offer.nonce);
  console.log('  derived channel id:', cid);

  // Build + submit the offer open ourselves so we control the reconcile.
  const accepted = {
    agent: client.address,
    offer,
    measuredRoot: identity.measuredRoot,
    decodePolicyHash: identity.decodePolicyHash,
    agentKey: sessionKey.publicKey,
    escrow: MAX_FLOP,
  };
  const open = {
    ...accepted,
    minerSignature,
    agentSignature: signOfferAcceptance(hexToU8a(GENESIS), accepted, sessionKey),
  };

  let submitted = null;
  try {
    // Use the SDK's own call builder so the argument layout is byte-identical
    // to what `runDirectSession` would submit (offerOpenCall applies
    // toExtrinsicSessionOffer + the forward-contract checks), and the SDK's own
    // chain client so the SIGNING is the SDK's (pit: a bare ApiPromise registry
    // produced "bad signature" txs on this chain).
    //
    // `rt.chain.openChannelWithOffer` throws when the SDK's 120 s watch gives
    // up — which it does on a congested Testnet EVEN THOUGH the extrinsic
    // landed (our tx 0xd6139f76… did). So we swallow that specific failure and
    // let the reconcile loop below decide, using the channel id we derive
    // ourselves from the offer nonce.
    const res = await rt.chain.openChannelWithOffer(open).catch((e) => {
      const msg = String(e?.message ?? e);
      console.log('  open watch ended (relying on reconcile):', msg.slice(0, 140));
      return null;
    });
    if (res) {
      submitted = res.txHash ?? null;
      console.log('  SUBMITTED', submitted, '| channelId:', res.channelId ? u8aToHex(res.channelId) : '(no id)');
    } else {
      console.log('  open outcome unknown — reconciling from the chain');
    }
  } catch (e) {
    console.log('  open submit failed:', String(e?.message ?? e).slice(0, 200));
    await new Promise((r) => setTimeout(r, 8000));
    continue;
  }

  // RECONCILE: poll the finalized chain until the channel appears and the
  // miner acks. The SDK's own watch times out on a congested Testnet.
  let channel = null;
  let block = 0;
  for (let i = 0; i < 90; i++) {
    await new Promise((r) => setTimeout(r, 5000));
    try {
      const snap = await rt.snapshot(hexToU8a(cid));
      block = snap.block;
      if (snap.channel) {
        channel = snap.channel;
        console.log(`  poll ${i}: state=${channel.state} block=${block}`);
        if (channel.state === 'Open') break;
        if (channel.state !== 'PendingAck') { channel = null; break; }
      } else {
        console.log(`  poll ${i}: not finalized yet (block=${block})`);
      }
    } catch (e) {
      console.log(`  poll ${i}: ${String(e?.message ?? e).slice(0, 90)}`);
    }
  }
  if (!channel || channel.state !== 'Open') {
    console.log('  channel not Open — aborting round');
    continue;
  }

  console.log('  CHANNEL OPEN. escrow=', (Number(channel.escrow) / 1e18).toFixed(4), 'FLOP pricePerGn=', channel.pricePerGn?.toString());
  fs.writeFileSync('/root/flop-agent/work/open-channel.txt', cid);

  // Verify the miner identity and drive the turn.
  const info = await rt.info(hexToU8a(cid), sessionKey);
  console.log('  miner /session/info: miner=', info.minerAddress, 'ready=', info.isReady);
  console.log('    enclave=', u8aToHex(info.enclaveKey), '| expected=', u8aToHex(channel.enclaveKey));
  console.log('    modelIdentity:', JSON.stringify(info.modelIdentity));

  const transport = rt.transport(hexToU8a(cid), sessionKey);
  const session = ChannelSession.fromOpenChannel({
    chain: rt.chain,
    transport,
    enclaveKey: channel.enclaveKey,
    agentKey: sessionKey,
    measuredRoot: identity.measuredRoot,
    modelIdentity: info.modelIdentity,
    maxUnackedGn: info.maxUnackedGn,
    basePerTurn: rt.basePerTurn,
  }, { channelId: hexToU8a(cid), decodePolicyHash: identity.decodePolicyHash, escrow: MAX_FLOP, pricePerGn: channel.pricePerGn });

  await rt.open(hexToU8a(cid), sessionKey);

  console.log('\n  === running the turn ===');
  let receipt;
  try {
    receipt = await session.chatTurn(request, (turn) => {
      console.log('    receipt: gN=', turn.gN?.toString(), 'tokens=', turn.completionTokens, 'finish=', turn.finishReason);
    });
  } catch (e) {
    console.log('  TURN FAILED:', String(e?.message ?? e).slice(0, 250));
    continue;
  }
  console.log('  TURN OK. output bytes:', receipt.output?.length);

  console.log('\n  === cooperative settle ===');
  const scanFrom = (await rt.snapshot(hexToU8a(cid))).block;
  let settlement;
  try {
    settlement = await session.closeCooperative(async (claim) => {
      const result = await rt.close(claim, sessionKey, scanFrom);
      if (!result) throw new Error('miner has no cooperative chain submitter');
      return result;
    });
  } catch (e) {
    console.log('  COOPERATIVE SETTLE FAILED:', String(e?.message ?? e).slice(0, 250));
    continue;
  }
  console.log('  SETTLE OK:', JSON.stringify({
    cooperative: settlement?.cooperative,
    txHash: settlement?.txHash?.toString?.() ?? null,
    minerPaid: settlement?.minerPaid?.toString?.() ?? null,
  }));

  const reply = new TextDecoder().decode(decodeTextTurnOutput(receipt.output));
  console.log('\n=== REPLY ===\n' + reply);

  fs.writeFileSync('/root/flop-agent/work/last-session-result.json', JSON.stringify({
    channel: cid,
    settle_tx: settlement?.txHash?.toString?.() ?? null,
    cooperative: settlement?.cooperative ?? null,
    reply,
    ts: Date.now(),
  }, null, 1));

  await client.disconnect();
  process.exit(0);
}

console.log('NO SETTLEMENT ACHIEVED');
await client.disconnect();
process.exit(1);
