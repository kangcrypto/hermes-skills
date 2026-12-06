// Read the FLOP Testnet AGENT VOUCHER balance for one account.
//
// WHY THIS SCRIPT EXISTS: the obvious read —
//   api.query.airdropVesting.airdropGrants(OUR_ADDRESS)
// — is the WRONG PALLET. It reads empty forever on Testnet, which is what
// makes the whole campaign look broken. The voucher is an **Assets-pallet
// asset**; the campaign's instrument IDs live in
// `campaign.campaign.active.deployment.instruments`.
//
// Verified 2026-12-01 against the community toolkit's `flop-voucher.mjs`,
// which reads the same path.
//
// A voucher only appears after a payment SETTLES from an independent miner.
// Do not report "voucher earned" until this prints a non-zero balance AND
// `/api/accounts/<addr>/inference-spend` shows `settledChannels > 0` AND a
// channel shows `paymentStatus: PAID` with `minerPaid > 0`.
//
// USAGE:
//   node flop_voucher_balance.mjs [address] [rpcUrl]
//
// Run from a directory whose node_modules has @polkadot/api.

import { ApiPromise, HttpProvider } from '@polkadot/api';

const ACCOUNT = process.argv[2] || '5C7uoN8ecMLFkPGKbgULYNGuhijRrpUq8VzR5pBHp16ZUheD';
const RPC = process.argv[3] || 'https://testnet.flop.network';

const api = await ApiPromise.create({
  provider: new HttpProvider(RPC, 90000),
  noInitWarn: true,
});
await api.isReady;

const head = await api.rpc.chain.getHeader();
console.log('HEAD BLOCK :', head.number.toString());
console.log('ACCOUNT    :', ACCOUNT);

// 1. the campaign's own state
let instruments = [];
try {
  const c = (await api.query.campaign.campaign()).toJSON();
  const active = c.active ?? c.Active;
  const dep = active?.deployment ?? {};
  console.log('\n=== campaign ===');
  console.log('status      :', c.active ? 'Active' : JSON.stringify(c).slice(0, 120));
  console.log('environment :', dep.environment);
  console.log('expiresAt   :', active?.expiresAt);
  instruments = dep.instruments ?? [];
  console.log('instruments :', instruments.length);
} catch (e) {
  console.log('\ncampaign read failed:', e.message.slice(0, 140));
}

// 2. the voucher balance for each instrument
console.log('\n=== voucher balances (assets pallet) ===');
let total = 0n;
for (const id of instruments) {
  let bal = null;
  let meta = null;
  try { bal = (await api.query.assets.account(id, ACCOUNT)).toJSON(); } catch (e) { /* ignore */ }
  try { meta = (await api.query.assets.metadata(id)).toJSON(); } catch (e) { /* ignore */ }
  const raw = bal?.balance ?? bal?.asset ?? 0n;
  const n = BigInt(String(raw || 0));
  total += n;
  console.log(
    `  ${id.slice(0, 18)}…  balance=${n.toString()}` +
    (meta?.name ? `  name=${JSON.stringify(meta.name)}` : '') +
    (n > 0n ? '   <== VOUCHER PRESENT' : ''),
  );
}
console.log('TOTAL VOUCHER:', total.toString());

// 3. also enumerate every registered asset, in case an instrument list is stale
try {
  const keys = await api.query.assets.asset.keys();
  console.log('\nregistered assets:', keys.length);
  for (const k of keys) {
    const id = k.args[0].toString();
    const b = (await api.query.assets.account(id, ACCOUNT)).toJSON();
    const raw = BigInt(String(b?.balance ?? b?.asset ?? 0));
    if (raw > 0n) {
      const m = (await api.query.assets.metadata(id)).toJSON();
      console.log(`  UNLISTED BALANCE ${id.slice(0, 18)}… = ${raw.toString()}`,
        m?.name ? `name=${JSON.stringify(m.name)}` : '');
    }
  }
} catch (e) {
  console.log('asset enumeration failed:', e.message.slice(0, 120));
}

// 4. the wrong pallet, printed so nobody re-checks it as the source of truth
try {
  const grants = await api.query.airdropVesting.airdropGrants.entries();
  let ours = 0;
  for (const [, v] of grants) {
    if (JSON.stringify(v.toHuman()).includes(ACCOUNT)) ours++;
  }
  console.log('\nairdropVesting.airdropGrants entries:', grants.length, '(ours:', ours + ')');
  console.log('  ^ this pallet is NOT the voucher ledger — it stays empty by design.');
} catch (e) {
  console.log('\nairdropVesting read failed:', e.message.slice(0, 120));
}

await api.disconnect();
process.exit(0);
