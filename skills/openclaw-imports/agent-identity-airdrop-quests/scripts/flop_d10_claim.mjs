// Sign a FLOP Testnet D10 agent claim locally and print the JSON body.
//
// WHY THIS EXISTS: the `flop` CLI's node HTTP client resolves IPv6 for
// faucet.flop.network, and Cloudflare 1015-bans that egress path. Signing
// here and POSTing with `curl -4` sidesteps the ban entirely.
//
// CLAIM MESSAGE (from @flop-labs/sdk dist/faucet.js):
//   flop-faucet-agent/v1|<D10 genesis>|<address>|<nonce>
// Signed over the RAW UTF-8 bytes with the sr25519 key — no <Bytes> wrapping
// on this path (the CLI does exactly `pair.sign(message)`).
//
// USAGE:
//   FLOP_KEY_PASSWORD=... node flop_d10_claim.mjs <ss58> <nonce>
//   -> stdout: {"address":"...","nonce":"...","signature":"0x..."}
//
//   Then POST it:
//   BODY=$(FLOP_KEY_PASSWORD=... node flop_d10_claim.mjs $ADDR $NONCE)
//   curl -4 -s -X POST https://faucet.flop.network/v1/testnet/agent-claims \
//     -H 'Content-Type: application/json' --data-raw "$BODY"
//
// NONCE RULES: canonical decimal, 1-19 digits, no leading zeros. REUSE the same
// nonce to reconcile an in-flight claim — the faucet is idempotent and returns
// the existing tx instead of paying twice. Only use a fresh nonce after the
// previous claim reached a final result.

import { Keyring } from '@polkadot/keyring';
import fs from 'node:fs';

const ADDR = process.argv[2];
const NONCE = process.argv[3];
const KEYSTORE = process.env.FLOP_KEYSTORE || '/root/flop-agent/work/keystore/agent.json';
const PASSWORD = process.env.FLOP_KEY_PASSWORD;
const GENESIS = '0x918abd58fb16306b30ef3886514cfaebffecb4de43e82b6f8ec4795c43cfd800';

if (!ADDR || !NONCE) {
  console.error('usage: node flop_d10_claim.mjs <ss58> <nonce>');
  process.exit(2);
}
if (!PASSWORD) {
  console.error('FLOP_KEY_PASSWORD is required (read it from your mode-600 .password file)');
  process.exit(2);
}
if (!/^(0|[1-9][0-9]{0,18})$/.test(NONCE)) {
  console.error('nonce must be a canonical decimal of 1-19 digits');
  process.exit(2);
}

const message = ['flop-faucet-agent/v1', GENESIS, ADDR, NONCE].join('|');

const keyring = new Keyring({ type: 'sr25519', ss58Format: 42 });
const pair = keyring.addFromJson(JSON.parse(fs.readFileSync(KEYSTORE, 'utf8')));
// addFromJson returns a LOCKED pair; signing throws until we unlock it.
pair.unlock(PASSWORD);

const bytes = new TextEncoder().encode(message);
const sig = pair.sign(bytes);
const hex = '0x' + Array.from(sig, (b) => b.toString(16).padStart(2, '0')).join('');

if (!/^0x[0-9a-fA-F]{128,132}$/.test(hex)) {
  console.error('signature has wrong length: ' + sig.length + ' bytes');
  process.exit(3);
}

console.error('address  =', pair.address);
console.error('message  =', message);
console.error('sig      =', hex.slice(0, 24) + '...' + hex.slice(-8));

// stdout must be pure JSON — it is piped straight into curl --data-raw.
console.log(JSON.stringify({ address: ADDR, nonce: NONCE, signature: hex }));
