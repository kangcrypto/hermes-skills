// Register an FLOP Testnet agent identity on-chain.
//
// WHY: agentIdentity.agents holds the registered agents (1,010 at the time of
// writing) and our wallet was NOT among them. The identity layer keys agent
// records by owner + DID, so register before chasing airdrop vouchers.
//
// USAGE:
//   FLOP_KEY_PASSWORD=... node flop_register_agent.mjs
//   FLOP_AGENT_NAME="Hermes Agent" FLOP_STAKE_FLOP=10 node flop_register_agent.mjs
//
// Requires @polkadot/api + @polkadot/keyring + @polkadot/util-crypto
// resolvable (run from the dir that has them in node_modules).
//
// ---------------------------------------------------------------------------
// FOUR BUGS FOUND AND FIXED IN THIS SCRIPT (2026-11-30 session). Each one
// silently produced "submitted, nothing happened":
//
//  1. registerAgent TAKES 6 ARGUMENTS, not 5. The 6th is `stakeAmount: u128`.
//     Passing 5 throws:
//       "Extrinsic agentIdentity.registerAgent expects 6 arguments, got 5."
//
//  2. `agentIdentity.agents` IS KEYED BY agentId (H256), NOT BY OWNER.
//     `api.query.agentIdentity.agents(ourAddress)` is therefore the WRONG
//     read — it looks like "NONE" forever even when we ARE registered.
//     The right check is to scan .entries() and match `owner` in the VALUE.
//
//  3. signAndSend SILENTLY DOES NOTHING ON AN HTTP PROVIDER.
//     The polkadot JS HTTP provider has no subscriptions, so the status
//     callback never fires; the callback destructuring
//     `({ status, ... }) => status.isInBlock` then throws
//     "Cannot read properties of undefined (reading 'isInBlock')".
//     Use signAsync + api.rpc.author.submitExtrinsic (works over HTTP), then
//     poll blocks for inclusion and read system.events for the outcome.
//
//  4. cryptoWaitReady lives in @polkadot/util-crypto, NOT @polkadot/api.
//     Importing it from the wrong package throws at module load and the
//     extrinsic is never submitted.
//
// STATUS: the corrected submission path (signAsync + submitExtrinsic) DID
// submit a tx to the testnet pool, but `agentIdentity.agents` never showed our
// wallet afterwards — the extrinsic may have been rejected by a runtime check
// we could not decode. Treat as UNVALIDATED: run it, then confirm the record
// exists in the .entries() scan before reporting success.
// ---------------------------------------------------------------------------

import { ApiPromise, HttpProvider } from '@polkadot/api';
import { cryptoWaitReady } from '@polkadot/util-crypto';
import { Keyring } from '@polkadot/keyring';
import fs from 'node:fs';

const KEYSTORE = process.env.FLOP_KEYSTORE || '/root/flop-agent/work/keystore/agent.json';
const PASSWORD = process.env.FLOP_KEY_PASSWORD;
const RPC = process.env.FLOP_RPC || 'https://testnet.flop.network';
const NAME = process.env.FLOP_AGENT_NAME || 'Hermes Agent';
// FLOP -> planck. FLOP uses 12 decimals; the CLI prints balances in whole FLOP.
const STAKE_FLOP = process.env.FLOP_STAKE_FLOP ?? '0';
const STAKE_PLANCK = (BigInt(Math.floor(Number(STAKE_FLOP) * 1e6)) * 10n ** 12n).toString();

if (!PASSWORD) {
  console.error('FLOP_KEY_PASSWORD is required');
  process.exit(2);
}

const keyring = new Keyring({ type: 'sr25519', ss58Format: 42 });
const pair = keyring.addFromJson(JSON.parse(fs.readFileSync(KEYSTORE, 'utf8')));
pair.unlock(PASSWORD);
console.log('signer:', pair.address);

// `agents` is keyed by agentId; find our record by matching the VALUE's owner.
async function findOurAgent(api) {
  const ents = await api.query.agentIdentity.agents.entries();
  for (const [key, val] of ents) {
    const h = val.toHuman?.() ?? val;
    if (h && String(h.owner) === pair.address) {
      return { key, val, h };
    }
  }
  return null;
}

const api = await ApiPromise.create({ provider: new HttpProvider(RPC, 40000), noInitWarn: true });
await cryptoWaitReady();

try {
  const found = await findOurAgent(api);
  if (found) {
    console.log('ALREADY REGISTERED. record =', JSON.stringify(found.h, null, 1).slice(0, 900));
    console.log('agentId:', found.key.args[0].toString());
    await api.disconnect();
    process.exit(0);
  }
  console.log('no agent record owned by us');

  const tx = api.tx.agentIdentity.registerAgent(
    NAME,
    'Autonomous',
    ['TextGeneration'],
    null,
    null,
    STAKE_PLANCK // 6th arg: stakeAmount
  );
  console.log('stake (planck):', STAKE_PLANCK);

  const signed = await tx.signAsync(pair);
  console.log('signed. hash:', signed.hash.toHex());

  const hash = await api.rpc.author.submitExtrinsic(signed);
  console.log('submitted:', hash.toHex());

  // Poll the chain for inclusion; read the events for that block.
  let done = false;
  for (let i = 0; i < 45 && !done; i++) {
    await new Promise((r) => setTimeout(r, 2000));
    const hdr = await api.rpc.chain.getHeader();
    const block = await api.rpc.chain.getBlock(hdr.hash);
    const included = block.block.extrinsics.some((ex) => ex.hash.toHex() === signed.hash.toHex());
    if (!included) continue;

    console.log('INCLUDED in block', block.block.number.toString());
    const events = await api.query.system.events.at(hdr.hash);
    for (const rec of events) {
      const { event } = rec;
      if (event.section === 'agentIdentity') {
        console.log('  event:', event.section + '.' + event.method,
          JSON.stringify(event.data.toHuman?.() ?? event.data).slice(0, 320));
      }
      if (event.section === 'system' && event.method === 'ExtrinsicFailed') {
        const de = event.data[0];
        if (de.isModule) {
          const m = de.asModule;
          let msg = `module index ${m.index} error index ${m.error.index}`;
          try {
            const meta = api.registry.findMetaError(m.error);
            msg = `${meta.section}.${meta.name} — ${meta.docs.join(' ')}`;
          } catch {
            msg += ' (no human-readable metadata; look it up in the pallet error enum)';
          }
          console.log('  ERROR:', msg);
        } else {
          console.log('  ERROR:', de.toString());
        }
      }
    }
    done = true;
  }
  if (!done) console.log('(tx not seen in a block within the poll window — it may still be in the pool)');

  const after = await findOurAgent(api);
  console.log('\nagent record after:', after ? JSON.stringify(after.h, null, 1).slice(0, 900) : 'STILL NONE');
  if (!after) {
    console.log('NOTE: no agent record for our owner. Do NOT report success — the extrinsic');
    console.log('      either failed on-chain or is still pending. Reconcile before retrying');
    console.log('      (a resubmit of the same call may be rejected as duplicate).');
  }
} catch (e) {
  console.error('ERROR:', e.message);
  console.error((e.stack || '').split('\n').slice(0, 5).join('\n'));
  process.exitCode = 1;
} finally {
  await api.disconnect();
}
