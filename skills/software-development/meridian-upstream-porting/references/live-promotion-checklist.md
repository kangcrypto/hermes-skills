# Live Promotion Checklist — Sandbox → Prod

Use this BEFORE promoting any tested sandbox feature to production. Bot uses
real SOL funds in `DRY_RUN=false` mode, so a careless promotion can lose money.

## Pre-promotion verification (15 minutes)

### 1. All tests pass with clean state
```bash
cd /root/meridian-port
cp state.json /tmp/state-bak.json
cp pool-memory.json /tmp/poolmem-bak.json
[ -f signal-weights.json ] && cp signal-weights.json /tmp/sw-bak.json
[ -f decision-log.json ] && cp decision-log.json /tmp/dl-bak.json

# Reset to clean state
echo '{}' > state.json
echo '{}' > pool-memory.json
rm -f signal-weights.json decision-log.json

# Run ALL tests
for t in test/test-*.mjs; do
  echo "=== $t ==="
  DRY_RUN=true node "$t" 2>&1 | tail -3
done

# Restore
cp /tmp/state-bak.json state.json
cp /tmp/poolmem-bak.json pool-memory.json
[ -f /tmp/sw-bak.json ] && cp /tmp/sw-bak.json signal-weights.json
[ -f /tmp/dl-bak.json ] && cp /tmp/dl-bak.json decision-log.json
```

**Acceptance:** all tests show `Passed: N` and `Failed: 0`. Aggregate count
should match `How to rerun` block in SKILL.md.

### 2. Boot smoke test in sandbox
```bash
cd /root/meridian-port
DRY_RUN=true timeout 8 node index.js 2>&1 | head -20
# Expect: [STARTUP] Mode: DRY RUN, [CRON] Cycles started, clean SIGTERM
```

### 3. Show Boss the diff
```bash
cd /root
diff -u /root/meridian/state.js /root/meridian-port/state.js | head -40
diff -u /root/meridian/index.js /root/meridian-port/index.js | head -50
diff -u /root/meridian/config.js /root/meridian-port/config.js | head -60
# (for each new file in sandbox that doesn't exist in prod)
ls -la /root/meridian-port/signal-weights.js /root/meridian/signal-weights.js
```
Present the diff to Boss. Wait for "go ahead" — DO NOT proceed without
explicit OK, even if Boss said "auto-approve" earlier (that's for in-task
approve prompts, not for full prod promotion with real funds).

### 4. Verify wallet balance is real
```bash
cd /root/meridian
node --input-type=module -e "
import 'dotenv/config';
import { getWalletBalances } from './tools/wallet.js';
const bal = await getWalletBalances();
console.log(JSON.stringify(bal, null, 2));
"
# Expect: sol > 0.05 (gas reserve), sol_usd > 0
# If sol: 0, fix Helius key first (see SKILL.md Pitfall: Helius API Empty Response)
```

### 5. Cross-check on-chain balance independently
```bash
node --input-type=module -e "
import 'dotenv/config';
import { Connection, LAMPORTS_PER_SOL, PublicKey } from '@solana/web3.js';
import bs58 from 'bs58';
import fs from 'fs';
const env = fs.readFileSync('./.env','utf8');
const key = env.match(/WALLET_PRIVATE_KEY=(.+)/)[1].trim();
const kp = (await import('@solana/web3.js')).Keypair.fromSecretKey(bs58.decode(key));
const conn = new Connection(process.env.RPC_URL, 'confirmed');
const lamports = await conn.getBalance(kp.publicKey);
console.log('On-chain SOL:', lamports / LAMPORTS_PER_SOL);
console.log('Pubkey:', kp.publicKey.toBase58());
"
```

## Promotion (1 minute)

### 6. Copy only .js files (NEVER state/config files)
```bash
cd /root
SRC=/root/meridian-port
DST=/root/meridian

# Standard files for porting sessions
for f in state.js index.js signal-weights.js decision-log.js; do
  cp $SRC/$f $DST/$f && echo "✓ $f"
done

# Tools subdirectory
[ -f $SRC/tools/chart-indicators.js ] && cp $SRC/tools/chart-indicators.js $DST/tools/ && echo "✓ tools/chart-indicators.js"

# Wallet fallback (if it was patched)
[ -f $SRC/tools/wallet.js ] && diff -q $SRC/tools/wallet.js $DST/tools/wallet.js && echo "(wallet.js unchanged)" || (cp $SRC/tools/wallet.js $DST/tools/wallet.js && echo "✓ tools/wallet.js")
```

### 7. Manually merge config.js (NOT cp!)
Edit `/root/meridian/config.js` directly. Find the spot AFTER the `schedule:`
block but BEFORE `// ─── LLM Settings ───`, and inject the new darwin/indicators/api
blocks from sandbox. Use the SKILL.md config-fields-ported section as reference.

Verify with:
```bash
node --check /root/meridian/config.js && \
  grep -E "^  (darwin|indicators|api):" /root/meridian/config.js
```

### 8. Check prod pm2 status
```bash
pm2 list | grep meridian
# If already running, we will pm2 restart
# If not running, we will pm2 start
```

### 9. Start (or restart) PM2
```bash
cd /root/meridian
pm2 restart meridian 2>&1 | tail -5
# OR if first time:
pm2 start index.js --name meridian --time 2>&1 | tail -5
```

### 10. Verify it's actually live and trading
```bash
sleep 30
pm2 logs meridian --lines 40 --nostream | tail -30
# Expect:
#   [STARTUP] Mode: LIVE
#   [INIT] Wallet: <pubkey>
#   [POSITIONS] Found N position account(s)
#   [get_wallet_balance] ✓ <amount> SOL
#   [AGENT] Step 1/20 (or similar — LLM cycle started)
```

## Post-promotion safety

- Telegram will notify Boss on deploy/close/error. Confirm by sending a
  test message to the bot.
- Daily 8 AM WIB briefing auto-sends.
- Boss can stop anytime: `pm2 stop meridian`
- If a deploy looks bad, can manually close:
  `pm2 trigger meridian close <position_address>`

## When to ask Boss for explicit OK (NOT auto-approved)

Even with "auto-approve" standing instruction, escalate these:
- First-time prod promotion with real funds
- Restart of prod bot that has open positions
- Changes to deployAmountSol, positionSizePct, gasReserve
- Changes to cooldown thresholds or trailing TP
- Hot-reload of user-config.json that affects deploys
- Any `rm` of state files
- Any operation that could lock the wallet or burn gas

## Pitfalls during promotion

1. **Do NOT `cp` config.js wholesale** — prod has Boss's tuned user-config values
   baked into it. Only inject the new darwin/indicators/api blocks.
2. **Do NOT copy state.json / user-config.json** — these are prod runtime data.
3. **Verify on-chain balance BEFORE pm2 start** — if Helius key is bad, the bot
   will see `sol: 0` and refuse to deploy. Better to fix that first.
4. **Do NOT pm2 delete** — that's permanent. Use pm2 stop or pm2 restart.
5. **Do NOT enable indicators in prod unless Boss explicitly OKs the API cost** —
   `indicators.enabled = true` will call GMGN Meridian API on every screening
   cycle. Costs money, may rate-limit.

## Reference

- Live promotion example: 2026-06-09 — Boss funded wallet with 1.2 SOL, all
  Actions A–J promoted, bot started, currently online pid 1847094.
- See SKILL.md sections: "Status (2026-06-09)", "Sync sandbox to production",
  "Safety rules", and the "Pitfall: Helius API Empty Response" pitfall.
