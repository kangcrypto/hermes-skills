#!/usr/bin/env node
// verify_flop_balance.mjs — verify a FLOP devnet agent balance on-chain.
//
// Usage:
//   npm install @polkadot/api
//   node verify_flop_balance.mjs <SS58_ADDRESS> [RPC_URL]
//
// WHY THIS SCRIPT EXISTS (all of it learned the hard way, 2026-11-24):
//
// 1. USE HTTP JSON-RPC, NOT WS.
//    wss://rpc.devnet.flop.network times out from many datacenter IPs while
//    https://rpc.devnet.flop.network works. The project's own CLI hardcodes
//    WS, so `flop balance` fails even though the chain is healthy.
//
// 2. READ System.Account, NOT the `balances` pallet.
//    On this chain `balances.account` returns a non-standard AccountInfo whose
//    `flags` field is byte garbage and whose `free` reads 0 EVEN FOR A FUNDED
//    ACCOUNT. A zero there is a parse artifact, not an empty wallet.
//    `api.query.system.account` is metadata-aware and is the truth.
//
// 3. DON'T USE createType('AccountInfo', raw).
//    It assumes the stock Substrate layout and mis-parses this chain's custom
//    layout → free reads 0.
//
// 4. toHuman() RENDERS THOUSANDS SEPARATORS.
//    "25,000,000,000,000,000,000" → BigInt() throws. Strip non-digits first.
//
// 5. api.rpc.chain.getBlockNumber() DOES NOT EXIST in this version.
//    Use api.rpc.chain.getHeader().
//
// 6. api.query.X.account.key(addr).toHex() IS NOT A FUNCTION.
//    Use .toString().
//
// It prints TWO independent confirmations: the decoded balance and the raw
// storage hex, so you can eyeball the little-endian value yourself.
//
// Reports only PUBLIC data. Never prints or reads a password/seed.

import { ApiPromise, HttpProvider } from '@polkadot/api';

const ADDR = process.argv[2];
const RPC = process.argv[3] || 'https://rpc.devnet.flop.network';

if (!ADDR) {
  console.error('usage: node verify_flop_balance.mjs <SS58_ADDRESS> [RPC_URL]');
  process.exit(2);
}

const api = await ApiPromise.create({
  provider: new HttpProvider(RPC, 30000),
  noInitWarn: true,
});

const strip = (v) => String(v).replace(/[^0-9]/g, '');

try {
  const chain = (await api.rpc.system.chain()).toString();
  const header = await api.rpc.chain.getHeader();
  const decimals = api.registry.chainDecimals[0];

  // ---- confirmation 1: metadata-derived query (authoritative) -------------
  const sys = await api.query.system.account(ADDR);
  const d = sys.toHuman();
  const free = BigInt(strip(d.data.free));
  const reserved = BigInt(strip(d.data.reserved));

  // ---- confirmation 2: raw storage hex -----------------------------------
  const key = api.query.system.account.key(ADDR).toString();
  const raw = await api.rpc.state.getStorage(key);

  console.log('CHAIN            =', chain);
  console.log('BLOCK            =', header.number.toNumber());
  console.log('ADDRESS          =', ADDR);
  console.log('FREE_FLOP        =', (free / 10n ** BigInt(decimals)).toString());
  console.log('FREE_RAW         =', free.toString());
  console.log('RESERVED_FLOP    =', (reserved / 10n ** BigInt(decimals)).toString());
  console.log('NONCE            =', strip(d.nonce));
  console.log('PROVIDERS        =', strip(d.providers));
  console.log('STORAGE_KEY      =', key);
  console.log('RAW_VALUE        =', raw ? raw.toHex() : 'NULL');
  console.log('STATUS           =', free > 0n ? 'FUNDED' : 'EMPTY');

  if (free > 0n) {
    console.log('');
    console.log('Note: devnet FLOP has no value and carries no airdrop weight.');
    console.log('      A funded devnet wallet is readiness, not earnings.');
  }
} catch (e) {
  console.error('ERROR', e.message);
  process.exit(1);
} finally {
  await api.disconnect();
}
