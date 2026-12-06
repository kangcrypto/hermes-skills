#!/usr/bin/env node
// Find a live FLOP Testnet miner + its endpoint, and price it against the
// wallet's free balance.
//
// WHY THIS EXISTS
//   FLOP's own Testnet explorer has no `/api/session-offers` route (404), and
//   the mailbox indexer is write-only. The community indexer
//   `flop.tensormesh.app` serves the same route AND includes the `endpoint`
//   field that FLOP never exposes. A live miner picker also exists at
//   `live.138-201-203-184.sslip.io/pick`.
//
// USAGE
//   node flop_find_miner.mjs                          # list every offer
//   node flop_find_miner.mjs --model qwen/qwen3-14b   # filter by model slug
//   node flop_find_miner.mjs --affordable             # only offers we can fund
//
// Environment (optional):
//   FLOP_RPC          default https://testnet.flop.network
//
// Stdlib only — no npm install needed.

const INDEXERS = [
  'https://flop.tensormesh.app',
  'https://explorer.devnet.flop.network',
];
const PICKERS = ['https://live.138-201-203-184.sslip.io/pick'];

const argv = process.argv.slice(2);
const modelIdx = argv.indexOf('--model');
const wantModel = modelIdx >= 0 ? String(argv[modelIdx + 1] || '').trim() : '';
const wantAffordable = argv.includes('--affordable');

const DECIMALS = 12; // FLOP: 1 FLOP = 1e12 planck
const flop = (raw) => (Number(raw) / 10 ** DECIMALS).toFixed(6);

async function getJson(url, timeoutMs = 20000) {
  const ac = new AbortController();
  const t = setTimeout(() => ac.abort(), timeoutMs);
  try {
    const res = await fetch(url, { signal: ac.signal, redirect: 'manual' });
    const text = await res.text();
    if (!res.ok) return { ok: false, status: res.status, body: text.slice(0, 200) };
    try { return { ok: true, status: res.status, json: JSON.parse(text) }; }
    catch { return { ok: true, status: res.status, text: text.slice(0, 200) }; }
  } catch (e) {
    return { ok: false, status: 0, body: String(e.message).slice(0, 120) };
  } finally { clearTimeout(t); }
}

async function main() {
  const rows = [];
  for (const base of INDEXERS) {
    const r = await getJson(`${base}/api/session-offers?limit=100`);
    if (!r.ok) { console.log(`# ${base} -> HTTP ${r.status} ${r.body ?? ''}`); continue; }
    const data = r.json?.data;
    if (!Array.isArray(data)) { console.log(`# ${base} -> no data[] array`); continue; }
    console.log(`# ${base} -> ${data.length} offer(s)`);
    for (const row of data) {
      const o = row.offer || {};
      rows.push({
        source: base,
        miner: o.miner,
        endpoint: row.endpoint ?? row.venue ?? null,
        modelSlug: row.model_slug ?? null,
        modelHash: o.modelHash,
        minEscrow: o.minEscrow,
        maxTurns: o.maxTurns,
        maxDuration: o.maxDuration,
        expiry: o.expiry,
        feeProfile: o.feeProfile,
        hasSig: typeof row.minerSignature === 'string' && row.minerSignature.length > 10,
      });
    }
  }

  if (!rows.length) {
    console.log('\nNo offers from any indexer. Falling back to the miner picker:');
    for (const p of PICKERS) {
      for (const m of ['qwen/qwen3-1.7b', 'qwen/qwen3-4b', 'qwen/qwen3-8b', 'qwen/qwen3-14b']) {
        const r = await getJson(`${p}?model=${encodeURIComponent(m)}&flop=3.5`);
        if (r.ok && r.json?.miner) {
          console.log(`  ${m}: miner=${r.json.miner} endpoint=${r.json.endpoint} min_escrow=${r.json.min_escrow_flop}`);
        }
      }
    }
    return;
  }

  let shown = rows;
  if (wantModel) shown = shown.filter((r) => (r.modelSlug || '').includes(wantModel));
  if (wantAffordable) {
    console.log('# --affordable: compare minEscrow below with your free balance');
    console.log('#   (`flop balance <addr>` prints it; 1 FLOP = 1e12 planck)');
  }

  console.log('\n=== offers ===');
  for (const r of shown) {
    console.log(`model        : ${r.modelSlug || '(unknown)'}  ${(r.modelHash || '').slice(0, 18)}`);
    console.log(`miner        : ${r.miner}`);
    console.log(`endpoint     : ${r.endpoint || '(none exposed)'}`);
    console.log(`minEscrow    : ${r.minEscrow}  (${flop(String(r.minEscrow ?? 0))} FLOP)`);
    console.log(`maxTurns     : ${r.maxTurns}   maxDuration: ${r.maxDuration}`);
    console.log(`expiry block : ${r.expiry}   feeProfile: ${r.feeProfile}   signed: ${r.hasSig}`);
    console.log(`source       : ${r.source}`);
    console.log('');
  }

  console.log('=== liveness check (401 on /session/info means ALIVE) ===');
  for (const r of shown.slice(0, 6)) {
    if (!r.endpoint) continue;
    const info = await getJson(`${r.endpoint.replace(/\/$/, '')}/session/info`, 12000);
    const body = info.json ? JSON.stringify(info.json).slice(0, 90) : (info.body || '').slice(0, 90);
    console.log(`  ${r.endpoint} -> HTTP ${info.status}  ${body}`);
  }

  console.log('\nNext: flop --network testnet --rpc-timeout 60000 --keystore <ks> --password-env <ENV> session run --via force --miner <miner> --endpoint <endpoint> --model <slug> --prompt "..." --max-flop <minEscrow> --max-duration 1200 --max-tokens 32');
}

main().catch((e) => { console.error(e); process.exit(1); });
