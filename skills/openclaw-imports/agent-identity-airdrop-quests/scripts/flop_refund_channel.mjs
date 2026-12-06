// Refund the escrow of a FLOP Testnet compute channel whose miner is dead.
//
// WHY: a channel whose miner never settles (or whose miner died) keeps the
// escrow locked until `openedAt + maxDuration` blocks elapse. `computeChannel
// .timeout(channelId)` then returns it. Verified end-to-end on 2026-12-01:
// balance went 0.5818 -> 0.6641 FLOP after the refund.
//
// NEVER re-run `session run` to recover an escrow — that opens a NEW channel
// and needs NEW escrow.
//
// GOTCHAS this script handles (each one cost real time):
//  - `ChannelState` serialises as `{"open": null}` — read
//    `Object.keys(state)[0]`, NOT `state.type` (that yields `undefined`).
//  - `tx.signAsync(pair)` on a bare `ApiPromise` yields
//    "Invalid Transaction: Transaction has a bad signature" because the
//    registry does not match the node. Build the API with
//    `FlopClient.createWithKeypair(RPC, pair)` instead.
//  - `maxDuration` can read `undefined` in JSON; default it to 1200 blocks.
//
// USAGE:
//   FLOP_KEY_PASSWORD=... node flop_refund_channel.mjs <channelIdHex> [--force]
//
// The script only submits when the refund is actually due; without --force it
// just reports whether it is.

import { Keyring } from '@polkadot/keyring';
import fs from 'node:fs';

const KEYSTORE = process.env.FLOP_KEYSTORE || '/root/flop-agent/work/keystore/agent.json';
const PASSWORD = process.env.FLOP_KEY_PASSWORD;
const RPC = process.env.FLOP_RPC || 'https://testnet.flop.network';
const CID = process.argv[2];
const FORCE = process.argv.includes('--force');

if (!CID) { console.error('usage: node flop_refund_channel.mjs <channelIdHex> [--force]'); process.exit(2); }
if (!PASSWORD) { console.error('FLOP_KEY_PASSWORD required'); process.exit(2); }

const { FlopClient } = await import('@flop-labs/sdk/dist/client.js');

const keyring = new Keyring({ type: 'sr25519', ss58Format: 42 });
const pair = keyring.addFromJson(JSON.parse(fs.readFileSync(KEYSTORE, 'utf8')));
pair.unlock(PASSWORD);

const client = await FlopClient.createWithKeypair(RPC, pair);
const api = client.api;
await api.isReady;

const head = await api.rpc.chain.getHeader();
const headNum = head.number.toNumber();
console.log('head', headNum);

const raw = await api.query.computeChannel.channels(CID);
if (raw.isNone) {
  console.log('channel not found (already closed/removed):', CID);
  await client.disconnect();
  process.exit(0);
}

const j = raw.unwrap().toJSON();
const stateKey = Object.keys(j.state)[0];
const state = stateKey.charAt(0).toUpperCase() + stateKey.slice(1);
const openedAt = Number(j.openedAt);
const maxDur = Number(j.maxDuration ?? 1200);
const deadline = openedAt + maxDur;

console.log('state      :', JSON.stringify(j.state), '->', state);
console.log('escrow     :', j.escrow);
console.log('openedAt   :', openedAt, '| maxDuration:', j.maxDuration);
console.log('refund due :', deadline, '(head', headNum + ')');

const call = state === 'PendingAck' ? api.tx.computeChannel.expireForceOpen(CID)
  : state === 'Open' ? api.tx.computeChannel.timeout(CID)
  : null;

if (!call) {
  console.log('no refund path for state', state);
  await client.disconnect();
  process.exit(3);
}
if (headNum <= deadline && !FORCE) {
  console.log('NOT YET refundable — wait for block', deadline + 1);
  await client.disconnect();
  process.exit(4);
}

const signed = await call.signAsync(pair);
const h = await api.rpc.author.submitExtrinsic(signed);
console.log('SUBMITTED', signed.hash.toHex(), 'hash=', h.toString());
console.log('re-read the channel and the balance to confirm the escrow returned.');
await client.disconnect();
