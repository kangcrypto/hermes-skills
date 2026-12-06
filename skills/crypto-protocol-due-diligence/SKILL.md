---
name: crypto-protocol-due-diligence
description: "Deep-research a crypto/DeFi protocol — funding, audits, on-chain status, tokenomics, team, risk. Use when user says 'deep research dong projek X', 'DYOR <protocol>', 'is <protocol> safe', 'analyze <protocol>', or wants to know if a pre-deposit/launch is worth entering. Covers stablecoin issuers, lending, perp DEX, LRTs, bridges, L1s/L2s, yield aggregators. Output: investor-grade briefing with risk scorecard and 'should I deposit' verdict."
category: research
tags: [crypto, defi, due-diligence, dyor, research, web3, tokenomics, audit, defillama]
metadata:
  hermes:
    tags: [crypto, defi, due-diligence, research, web3]
    related_skills: [duckduckgo-search, domain-intel, blogwatcher]
---

# Crypto Protocol Due Diligence

The class of task: **"Should I put money in <protocol X>?"** — or the no-money variant, "explain <protocol X> to me so I can decide later". This skill is the standard playbook Boss expects when he says *"deep research dong projek X"*.

Output target: a single Telegram-friendly briefing covering (1) what it is, (2) who's behind it, (3) how yield/security works, (4) what's been audited, (5) who's funding it, (6) on-chain reality vs marketing, (7) explicit risks + a 1–10 score, (8) how to actually participate.

This is **passive intelligence gathering** — never deposit or sign anything during the research. Report what you found; the user decides.

## When to Use

Trigger when the user asks any of:
- "deep research dong projek X" / "DYOR X" / "is X safe"
- "analyze this protocol" / "explain how X works"
- "should I deposit / farm X"
- "what's the deal with X" for any crypto project
- "compare X vs Y" (use this as the per-protocol phase)

Don't use for: live price action, single tweet analysis, "is this a scam" with no specifics (just spam-check).

## Research Playbook (in order)

Run these **in parallel where possible**. Stop and report when each tier is exhausted; don't keep grinding.

### Tier 1 — Protocol's own surface (5 min)

1. **Fetch the landing page** with curl + extract text. Look for: token tickers, APY claims, audit firm names, bug bounty max, multisig/timelock mentions, "backed by" line, "investors" section.
2. **Discover all subdomains**: `curl https://crt.sh/?q=%25.<domain>&output=json` — surfaces app/docs/blog/careers subdomains before you guess.
3. **Check `https://<domain>/llms.txt`** — this is the #1 shortcut. Mintlify-hosted docs (most modern crypto projects) publish a flat list of every docs page as markdown URLs. Saves crawling docs sitemap.
4. **Read the docs** — batch fetch every `.md` URL from llms.txt in parallel via curl. Priority order: products/*, security/audits, resources/contracts, resources/tokenomics, strategy/*, risk disclosures.
5. **GitHub org**: `https://api.github.com/orgs/<handle>/repos` — check public repos, commit recency, contributor count, scope of code.

### Tier 2 — Audits (3 min)

1. Extract audit report URLs from docs (Sherlock, Nethermind, OpenZeppelin, Trail of Bits, Certora, Code4rena, Spearbit, ChainSecurity).
2. **Download with `curl -L`** — many are GitHub-hosted PDFs (`github.com/.../raw/main/...pdf`).
3. **Convert with `pdftotext`** (install via `apt-get install -y poppler-utils`).
4. Read the **Executive Summary** section first — gives severity counts and "all findings fixed?" line.
5. Note: **bug-bounty platform != audit**. Sherlock runs both, so a "Sherlock audit" + "Sherlock bug bounty" can mean two different things.

### Tier 3 — Funding & team (3 min)

1. **Brave Search** for `"<protocol>" seed OR strategic raise Delphi OR a16z OR Paradigm` — see duckduckgo-search skill for the fallback pattern. Brave reliably surfaces CryptoRank, RootData, Messari, Crunchbase, PitchBook, Cryip, Alea Research.
2. **CryptoRank.io**: `https://cryptorank.io/ico/<slug>` — best free funding-round summary. Usually shows lead investor, total raised, valuation (sometimes placeholder, sometimes real).
3. **Founder LinkedIn**: Brave Search `"<protocol>" founder site:linkedin.com` then curl the profile page. Often the bio gives their background (quant, ex-Bloomberg, ex-Jane Street → credibility signal).
4. **GitHub org people tab**: `https://api.github.com/orgs/<handle>/members` — list of public-facing devs.

### Tier 4 — On-chain reality check (5 min)

This is where you catch green flags and red flags the marketing hides.

1. **Public RPC for token stats** (in priority order):
   - `https://ethereum-rpc.publicnode.com` (works without key, very reliable)
   - `https://1rpc.io/eth` (works without key, good fallback)
   - `https://eth.llamarpc.com` (often 521s)
   - `https://cloudflare-eth.com` (often returns `-32046 Cannot fulfill request`)
   - Avoid `https://rpc.ankr.com/eth` without API key (401 Unauthorized)

2. **For each core contract** (token, vault, timelock, staking):
   - `totalSupply()` selector `0x18160ddd`
   - `name()` `0x06fdde03`, `symbol()` `0x95d89b41`, `decimals()` `0x313ce567`
   - `owner()` `0x8da5cb5b` (OZ Ownable)
   - `getRoleAdmin(bytes32)` `0x24d7806` (OZ AccessControl)
   - `admin()` `0xf851a440` (Timelock)

3. **Ethplorer fallback** (works without API key using `freekey`):
   ```
   https://api.ethplorer.io/getTokenInfo/<addr>?apiKey=freekey
   https://api.ethplorer.io/getTokenHistory/<addr>?apiKey=freekey&type=transfer&limit=10
   ```
   Returns: name, symbol, decimals, totalSupply, holdersCount, transfersCount, owner. Good for transfer history.

4. **DefiLlama Pools** — even pre-launch protocols have TVL data if a curator vault exists:
   - Bulk: `https://yields.llama.fi/pools` (large JSON, ~5MB) → filter by `pool`, `symbol`, `project` containing protocol name.
   - Chart: `https://yields.llama.fi/chart/<pool-uuid>` → 30-day TVL + APY history.
   - DefiLlama's protocol listing (`api.llama.fi/protocols`) often misses pre-launch projects but the **pools** endpoint catches them via the curator (Upshift, Morpho, Convex, etc.).

5. **Red flags to watch**:
   - `totalSupply < 100,000` with no test-mint explanation → pre-launch, not real money yet
   - Owner is an EOA (not multisig or timelock) → centralization risk
   - 1 holder owns >90% supply → team-controlled, dump risk
   - No transfers in last N days → dead protocol or pre-launch

### Tier 5 — Social & ecosystem (3 min)

1. **Twitter/X via fxtwitter** (no auth, no rate limit for profile):
   - Profile: `curl https://api.fxtwitter.com/<handle>` → followers, following, joined date, verified, total tweets, description.
   - **Skip the /status and /timeline endpoints** — they 404 or return empty. Profile-only data is the reliable surface.
2. **Discord invite** from docs — fetch the invite page with curl, note member count if exposed.
3. **Coingecko + CoinMarketCap** — check if listed. Not-listed ≠ bad (pre-launch), but listed = real liquidity exists.
4. **DefiLlama protocol page**: `https://api.llama.fi/protocol/<slug>` — if present, gives full TVL breakdown by chain.

### Tier 6 — News & blog (2 min)

1. **Protocol's own blog** (usually `/blog` or under docs `/resources/blog`) — most recent 5 posts give current narrative.
2. **Curator blog** (if applicable): RockawayX, Gauntlet, Re7, Steakhouse, Tokka Labs all publish deep thesis docs for vaults they curate. These are **gold** — independent analysis beats marketing.
3. **Third-party research**: Alea Research (Substack), Token Terminal blog, Delphi Insights (paid), The Block Research (paid), Messari reports.
4. **Brave Search** for recent press: `site:coindesk.com OR site:theblock.co OR site:decrypt.co "<protocol>"`.

## Output Template

Produce a Telegram-friendly briefing in this structure. Boss prefers Indonesian for casual, English for technical sections, but match his language in the request.

```
## 🎯 Headline — Quick Read
- Apa: <one-liner>
- Produk: <ticker1>, <ticker2>
- Yield: <X% APY (real Y% + points Z%)>
- Status: <phase, cap, lockup>
- TVL: <$X>
- Backers: <lead + co-investors>
- Audits: <firms + severity counts>
- Verdict: 🟢/🟡/🔴 <one line>

## 🏢 Identitas & Legal
- Domain, registrar, NS, GitHub org, Twitter handle, legal entity, contact emails

## 🧬 Mekanisme Inti
- Each product: ticker, contract addr, supply, how it works, key params (fees, lockup, cooldown)

## 🔒 Security Stack
- Audit 1: <firm>, dates, severity counts (X critical / Y high / Z med / W low / V info), all-resolved?
- Audit 2: <...>
- Bug bounty: <platform>, max payout
- Insurance: <Nexus Mutual / InsurAce / None>
- Access control: <multisig N-of-M>, <timelock duration>, <role names>

## 💰 Funding & Backers
| Investor | Role | Amount | Source |
- Round date, valuation if known

## 🏛️ Distribution / Curator (if applicable)
- Vault name, LP token, cap, lockup, fees, target APY, current TVL

## 📊 On-Chain Status
| Contract | Supply | Holders | Notes |
- For each major contract, the actual state right now

## ⚠️ Risk Landscape
- 5-10 bullet risks from the protocol's own docs + curator's analysis

## 🔍 Discrepancies Found
- <e.g. docs say CCIP but audit says LayerZero> — flag for user to verify

## 🟢🟡🔴 Verdict Table
| Aspek | Score | Catatan |
- 6-8 dimensions, 1-10 each
- Overall average + 1-sentence summary

## 🚀 Cara Participate (if user is going to deposit)
- Step-by-step with URLs and warnings
```

## Pitfalls

- **Cross-check protocol's own claims vs audit reports vs on-chain reality.** Common discrepancies:
  - Docs claim CCIP, audit shows LayerZero OFT (Tori case)
  - Docs claim "fully audited", but only one auditor covered staking, not minting
  - "Real APY 8%" marketing vs DefiLlama 6% — typically the points/boost isn't counted by DefiLlama, but verify the math.
- **Pre-launch ≠ risky, but pre-launch ≠ battle-tested.** A protocol with $0 deposits and contracts deployed 6 weeks ago has no track record. Be explicit about this in the scorecard.
- **Don't trust single source for funding amounts.** Crunchbase/PitchBook often disagree with what the team announces. Use "undisclosed" if uncertain.
- **Bug-bounty max ≠ average payout.** $1M max usually means $5K-$50K for typical findings.
- **Centralization markers**: multisig <5 signers + timelock <48h + owner-is-multisig pattern is the gold standard. Anything weaker should be flagged.
- **Stablecoin peg claims** ("fully backed") are not verified by audits — only by Proof-of-Reserves attestations (Accountable, ChainProof, etc.). Name the PoR provider explicitly.
- **Don't deposit just because the report looks good.** Report → user decides → user deposits. Never auto-execute.
- **APY headline vs realized**: if DefiLlama shows 6% and marketing says 15%, the missing 9% is usually token incentives or points. Make the breakdown explicit.
- **Curl-based Twitter scraping is mostly dead.** Syndication endpoint rate-limits hard. Nitter mirrors come and go. xcancel uses Cloudflare challenge. fxtwitter for profile data only — no tweet content reliable. If you really need tweet history, use the official API with a bearer token (not free).

## Related Skills

- `duckduckgo-search` — primary web search (load first; this skill assumes its fallbacks)
- `domain-intel` — DNS/WHOIS/SSL subdomain recon (used in Tier 1)
- `blogwatcher` — for monitoring protocol blogs post-research

## Reference Files

- `references/sources-checklist.md` — exhaustive list of free data sources for crypto protocols (DefiLlama, CryptoRank, Ethplorer, RootData, etc.) with URLs and what each returns
- `references/risk-scorecard.md` — the 8-dimension scoring template with concrete examples
- `scripts/onchain_probe.py` — single-call script: pass a contract address and RPC URL, returns name/symbol/decimals/totalSupply/owner in one shot