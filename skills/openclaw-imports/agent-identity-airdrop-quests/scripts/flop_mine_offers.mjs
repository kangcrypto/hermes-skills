#!/usr/bin/env node
/**
 * Mine live, miner-signed session offers out of the FLOP Testnet explorer feed.
 *
 * WHY THIS EXISTS
 * FLOP publishes NO public session-offer index on Testnet
 *   (GET <explorer>/api/session-offers -> 404 for every parameter combo),
 * but every successful `computeChannel.openChannelWithProfiledOffer`
 * extrinsic that lands on chain carries the COMPLETE signed offer plus the
 * miner's 64-byte signature, and the explorer's /api/transactions feed
 * decodes extrinsic params. So other agents' successful opens are a working
 * offer oracle.
 *
 * Usage:
 *   node flop_mine_offers.mjs \
 *      [--explorer https://testnet.flopscan.io] \
 *      [--rpc https://testnet.flop.network] \
 *      [--max-pages 60] [--json offers.json] [--include-used]
 *
 * Flags:
 *   --include-used   also print offers whose nonce is already spent
 *                    (default: hide them, since usedOfferNonces blocks replay)
 *
 * Output: one JSON record per live offer + a summary block.
 */
import fs from 'node:fs';

const argv = process.argv.slice(2);
const arg = (name, dflt) => {
  const i = argv.indexOf(name);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : dflt;
};
const has = (name) => argv.includes(name);

const EXPLORER = arg('--explorer', 'https://testnet.flopscan.io').replace(/\/$/, '');
const RPC = arg('--rpc', 'https://testnet.flop.network');
const MAX_PAGES = parseInt(arg('--max-pages', '60'), 10);
const OUT = arg('--json', null);
const INCLUDE_USED = has('--include-used');
const PAGE_LIMIT = 100;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function getJson(url, tries = 3) {
  for (let i = 0; i < tries; i++) {
    try {
      const res = await fetch(url, { signal: AbortSignal.timeout(30_000) });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (e) {
      if (i === tries - 1) throw e;
      await sleep(1500 * (i + 1));
    }
  }
}

/** Pull every decoded extrinsic page and keep the successful offer opens. */
async function harvest() {
  const found = [];
  let scanned = 0;
  for (let page = 0; page < MAX_PAGES; page++) {
    const offset = page * PAGE_LIMIT;
    let rows;
    try {
      const body = await getJson(`${EXPLORER}/api/transactions?limit=${PAGE_LIMIT}&offset=${offset}`);
      rows = Array.isArray(body?.data) ? body.data : [];
    } catch (e) {
      console.error(`  ! page ${page} (offset ${offset}) failed: ${String(e.message).slice(0, 80)}`);
      await sleep(2000);
      continue;
    }
    if (rows.length === 0) break;
    scanned += rows.length;
    for (const r of rows) {
      if (r.method !== 'openChannelWithProfiledOffer' || r.success !== true) continue;
      const [offer, minerSignature] = r.params ?? [];
      if (!offer || typeof offer !== 'object' || !minerSignature) continue;
      found.push({
        block: r.blockNumber,
        openedBy: r.sender,
        miner: offer.miner,
        modelHash: offer.modelHash,
        precision: offer.precision,
        enclaveKey: offer.enclaveKey,
        minEscrow: offer.minEscrow,
        sla: offer.sla,
        capacityHint: offer.capacityHint,
        expiry: offer.expiry,
        nonce: offer.nonce,
        feeProfile: offer.feeProfile,
        forward: offer.forward ?? null,
        minerSignature,
        measuredRoot: r.params[2],
        decodePolicyHash: r.params[3],
        escrowUsed: r.params[5],
        settlementClass: r.params[7],
        feeProfileArg: r.params[8] ?? null,
      });
    }
    if (page % 5 === 0) console.error(`  scanned ${scanned} txs, ${found.length} offers so far`);
  }
  return { found, scanned };
}

/** Mark offers whose (miner, nonce) is already consumed on chain. */
async function markUsed(offers) {
  let api;
  try {
    const { ApiPromise, HttpProvider } = await import('@polkadot/api');
    const { decodeAddress } = await import('@polkadot/util-crypto');
    api = await ApiPromise.create({ provider: new HttpProvider(RPC, 30_000), noInitWarn: true });
    await api.isReady;
    const head = (await api.rpc.chain.getHeader()).number.toNumber();
    for (const o of offers) {
      try {
        const used = await api.query.computeChannel.usedOfferNonces(decodeAddress(o.miner), BigInt(o.nonce));
        o.nonceUsed = used.isSome;
        o.expired = BigInt(o.expiry) <= BigInt(head);
        o.head = head;
      } catch (e) {
        o.nonceUsed = null;
      }
    }
  } catch (e) {
    console.error(`  ! chain check skipped: ${String(e.message).slice(0, 80)}`);
  } finally {
    try { await api?.disconnect(); } catch {}
  }
  return offers;
}

const { found, scanned } = await harvest();
console.error(`scanned ${scanned} transactions, ${found.length} signed offers found`);

const checked = await markUsed(found);
const live = checked.filter((o) => o.nonceUsed !== true && o.expired !== true);
const usable = INCLUDE_USED ? checked : live;

console.log(JSON.stringify({ scanned, totalOffers: checked.length, liveOffers: live.length, offers: usable }, null, 2));
if (OUT) {
  fs.writeFileSync(OUT, JSON.stringify({ scanned, totalOffers: checked.length, liveOffers: live.length, offers: usable }, null, 2));
  console.error(`wrote ${OUT}`);
}
