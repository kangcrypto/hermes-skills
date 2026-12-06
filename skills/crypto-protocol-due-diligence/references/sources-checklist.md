# Free Data Sources for Crypto Protocol Research

Exhaustive list of free, no-API-key (or free-tier) endpoints to research any crypto protocol. Grouped by what they answer. Update this when you find new sources.

## Funding Rounds

| Source | URL pattern | Returns | Auth |
|--------|-------------|---------|------|
| CryptoRank ICO page | `https://cryptorank.io/ico/<slug>` | Lead investor, total raised, valuation, round date | None |
| RootData | `https://rootdata.com/Projects/detail/?id=<slug>` | Investors, funding rounds, team | None |
| Alea Research | `https://alearesearch.substack.com/p/<slug>` | Independent analysis articles | None |
| Cryip news | `https://cryip.co/?s=<slug>` | Funding announcements | None |
| Coin68 (Vietnam) | `https://coin68.com/?s=<slug>` | Vietnamese-language explainers | None |
| Messari | `https://messari.io/project/<slug>` | Full profile, TVL, fundraising | Free browse, API paid |
| Crunchbase | `https://www.crunchbase.com/organization/<slug>` | Detailed funding history | **403 from VPS** — needs browser |
| PitchBook | `https://pitchbook.com/profiles/company/<id>-<hash>` | Same as CB | **Cloudflare 403** |

**Fallback chain** when crypto search returns empty: Brave Search → CryptoRank → LinkedIn founder post → Alea Research Substack.

## Smart Contract Audits

| Source | URL pattern | Notes |
|--------|-------------|-------|
| Sherlock reports | `https://github.com/sherlock-protocol/sherlock-reports/raw/main/audits/<file>.pdf` | PDF, use `pdftotext` |
| Nethermind | `https://github.com/NethermindEth/PublicAuditReports/raw/main/<file>.pdf` | PDF |
| Code4rena | `https://code4rena.com/reports/<year>/<month>/<project>` | HTML, public |
| Spearbit | `https://github.com/spearbit/portfolio` → navigate to project | PDF |
| OpenZeppelin | `https://blog.openzeppelin.com/audits` | Blog posts |
| Certora | `https://www.certora.com/pubs` | Reports list |
| Trail of Bits | `https://github.com/trailofbits/publications` | Markdown reports |

**Reading order for any PDF audit**: Executive Summary → Severity Counts → "Findings Resolved?" line → individual findings only if severity ≥ Medium.

## On-Chain Data

### Public RPCs (no auth, in priority order)

| RPC | Notes |
|-----|-------|
| `https://ethereum-rpc.publicnode.com` | Most reliable for mainnet |
| `https://1rpc.io/eth` | Good backup |
| `https://eth.llamarpc.com` | Often 521 from VPS |
| `https://cloudflare-eth.com` | Returns `-32046` for many methods |
| `https://rpc.ankr.com/eth` | **401 without API key** |

For other chains: replace `eth` with `polygon`, `arbitrum`, `base`, `optimism`, etc. in the URL.

### Free API endpoints

| Source | URL pattern | Returns |
|--------|-------------|---------|
| Ethplorer | `https://api.ethplorer.io/getTokenInfo/<addr>?apiKey=freekey` | name, symbol, decimals, supply, holders, transfers, owner |
| Ethplorer history | `https://api.ethplorer.io/getTokenHistory/<addr>?apiKey=freekey&type=transfer&limit=N` | Recent transfers |
| Blockscout (per-chain) | `https://eth.blockscout.com/api/v2/addresses/<addr>` | Full address info, transactions |
| Etherscan (browser only) | `https://etherscan.io/address/<addr>` | **403 from VPS** — needs browser |

### Solidity selectors (for raw eth_call)

| Function | Selector |
|----------|----------|
| `totalSupply()` | `0x18160ddd` |
| `name()` | `0x06fdde03` |
| `symbol()` | `0x95d89b41` |
| `decimals()` | `0x313ce567` |
| `balanceOf(address)` | `0x70a08231` + padded address |
| `owner()` (OZ Ownable) | `0x8da5cb5b` |
| `admin()` (Timelock) | `0xf851a440` |
| `getRoleAdmin(bytes32)` | `0x24d7806` |
| `hasRole(bytes32,address)` | `0x91d14854` |
| `DEFAULT_ADMIN_ROLE()` | `0xa217fddf` |
| `paused()` (OZ Pausable) | `0x5c975abb` |
| `getUnvestedAmount()` | varies (StakedTrUSD-specific) |

## TVL & Yield Tracking

| Source | URL pattern | Returns |
|--------|-------------|---------|
| DefiLlama Pools bulk | `https://yields.llama.fi/pools` | All yield-bearing pools (large JSON) |
| DefiLlama Pool chart | `https://yields.llama.fi/chart/<pool-uuid>` | 30-day TVL + APY history |
| DefiLlama Protocols | `https://api.llama.fi/protocols` | All listed protocols with TVL |
| DefiLlama Protocol detail | `https://api.llama.fi/protocol/<slug>` | Single protocol breakdown by chain |

**Critical insight**: For pre-launch protocols not yet on DefiLlama's protocol list, check the **Pools** endpoint with `project=upshift` or `project=morpho-blue` filters. Curator vaults surface TVL before the protocol itself gets listed.

## Documentation Discovery

| Pattern | When to try |
|---------|-------------|
| `https://<domain>/llms.txt` | **First try** — mintlify, docusaurus, and most modern doc systems publish this |
| `https://<domain>/sitemap.xml` | Fallback if no llms.txt |
| `https://<domain>/docs.json` | Mintlify-specific index |
| `https://crt.sh/?q=%25.<domain>&output=json` | Find subdomains (app, docs, blog, careers) |

If llms.txt exists, every URL listed ends in `.md` and can be fetched with curl directly. No HTML parsing needed. Saves 70% of research time.

## Social & Team

| Source | URL pattern | Auth | Notes |
|--------|-------------|------|-------|
| fxtwitter profile | `https://api.fxtwitter.com/<handle>` | None | Followers, joined date, verified, total tweets |
| Twitter syndication | `https://syndication.twitter.com/srv/timeline-profile/screen-name/<handle>` | None | **Rate-limited hard from VPS** (429) |
| xcancel | `https://xcancel.com/<handle>` | None | **Cloudflare challenge** |
| nitter.net | `https://nitter.net/<handle>` | None | Comes and goes |
| GitHub org members | `https://api.github.com/orgs/<handle>/members` | None | Public devs |
| LinkedIn profile | `https://www.linkedin.com/in/<slug>` | None | **999 from VPS** — needs browser |
| Discord invite | `https://discord.gg/<code>` | None | Member count if exposed |

**Twitter scrape is mostly dead from VPS.** fxtwitter for profile-only is the reliable surface. For tweet content, official API with bearer token (not free).

## News & Press

Use Brave Search with these patterns:
- `site:coindesk.com "<protocol>"`
- `site:theblock.co "<protocol>"`
- `site:decrypt.co "<protocol>"`
- `"<protocol>" funding raise 2026`
- `"<protocol>" hack exploit` (verify nothing was exploited)

Aggregator sites that re-publish funding news: **CryptoRank News**, **RootData News**, **The Defiant**, **Blockworks**, **CoinDesk**.

## Domain & Web Infrastructure

| Source | URL pattern |
|--------|-------------|
| crt.sh | `https://crt.sh/?q=%25.<domain>&output=json` (subdomains) |
| WHOIS | `whois <domain>` (TCP port 43, may be blocked) |
| DNS | `dig +short <domain> A MX TXT NS` |
| SSL | `openssl s_client -connect <domain>:443 -servername <domain>` |
| Cloudflare detection | `https://dns.google/resolve?name=<domain>&type=NS` (gandi/cf/...) |

Use `domain-intel` skill for the script version.

## GitHub Repo Analysis

| Endpoint | Returns |
|----------|---------|
| `https://api.github.com/orgs/<handle>` | Description, location, twitter, public_repos, created_at |
| `https://api.github.com/orgs/<handle>/repos` | All repos with stars, language, last push |
| `https://api.github.com/repos/<handle>/<repo>/commits?per_page=10` | Recent activity |
| `https://api.github.com/search/repositories?q=<term>+in:name,description` | Search |

Rate limit: 60 req/hr unauthenticated. For serious work, set `Authorization: Bearer <PAT>` header.