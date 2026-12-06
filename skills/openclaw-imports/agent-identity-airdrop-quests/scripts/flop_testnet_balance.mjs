// FLOP TESTNET balance verifier — two independent confirmations.
//
// WHY: on FLOP chains the `balances` pallet returns a non-standard AccountInfo
// whose `flags` field is byte garbage and whose `free` reads 0 even when the
// account IS funded. The authoritative read is the metadata-derived
// `api.query.system.account(addr).data.free`. A zero there is a PARSE ARTIFACT,
// not an empty wallet — this script prints the raw storage hex so you can
// confirm independently of the JS type decoding.
//
// Also prints `api.rpc.chain.getHeader()` (NOT getBlockNumber(), which does not
// exist in this @polkadot/api version) and the chain name.
//
// USAGE:
//   node flop_testnet_balance.mjs <ss58> [rpcUrl]
//   default rpc: https://testnet.flop.network
//
// NOTE the endpoint: testnet HTTP JSON-RPC is https://testnet.flop.network —
// WITHOUT the "rpc." prefix. (rpc.testnet.flop.network answers nothing.)

import { ApiPromise, HttpProvider } from '@polkadot/api';

const ADDR = process.argv[2];
const RPC = process.argv[3] || 'https://testnet.flop.network';

if (!ADDR) {
  console.error('usage: node flop_testnet_balance.mjs <ss58> [rpcUrl]');
  process.exit(2);
}

const api = await ApiPromise.create({ provider: new HttpProvider(RPC, 30000), noInitWarn: true });
const strip = (v) => String(v).replace(/[^0-9]/g, '');

try {
  const header = await api.rpc.chain.getHeader();
  const chain = (await api.rpc.system.chain()).toString();
  const sys = await api.query.system.account(ADDR);
  const d = sys.toHuman();

  const key = api.query.system.account.key(ADDR).toString();
  const raw = await api.rpc.state.getStorage(key);

  // Decode the SAME raw bytes with the chain's own metadata type. Chain-specific
  // type IDs are not resolvable by bare number, so use .meta.type.asMap.value.
  let chainTyped = null;
  try {
    const t = api.query.system.account.meta.type.asMap.value;
    chainTyped = api.registry.createType(t, raw).toHuman();
  } catch (e) {
    chainTyped = 'n/a (' + e.message + ')';
  }

  const decimals = api.registry.chainDecimals[0];
  const free = BigInt(strip(d.data.free));

  console.log('CHAIN            =', chain);
  console.log('BLOCK            =', header.number.toNumber());
  console.log('ADDRESS          =', ADDR);
  console.log('FREE_FLOP        =', (free / 10n ** BigInt(decimals)).toString());
  console.log('FREE_RAW         =', free.toString());
  console.log('RESERVED_FLOP    =', (BigInt(strip(d.data.reserved)) / 10n ** BigInt(decimals)).toString());
  console.log('NONCE            =', strip(d.nonce));
  console.log('PROVIDERS        =', strip(d.providers));
  console.log('STORAGE_KEY      =', key);
  console.log('RAW_VALUE        =', raw ? raw.toHex() : 'NULL');
  console.log('META_DECODED     =', JSON.stringify(chainTyped));
  console.log('STATUS           =', free > 0n ? 'FUNDED' : 'EMPTY');

  if (free > 0n) {
    console.log('\nCross-check with a second source (CLI):');
    console.log('  flop --network testnet balance ' + ADDR + ' --json');
  }
} catch (e) {
  console.error('ERROR', e.message);
  process.exit(1);
} finally {
  await api.disconnect();
}
