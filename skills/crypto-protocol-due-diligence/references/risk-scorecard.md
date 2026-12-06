# Risk Scorecard Template

The 8 dimensions Boss expects in the verdict table. Each scored 1-10 with concrete anchors. Score averages to the final verdict line.

## 1. Security Audits (weight: highest)

| Score | Anchor |
|-------|--------|
| 9-10 | 2+ tier-1 audits (Sherlock + Nethermind/OpenZeppelin/Trail of Bits), 0 critical/high unresolved, $500K+ bug bounty, Nexus Mutual cover available |
| 7-8 | 1 tier-1 + 1 mid-tier (Code4rena winner / Spearbit), all-severity resolved or formally acknowledged |
| 5-6 | 1 tier-1 only, OR multiple audits but unresolved medium/high findings |
| 3-4 | Single mid-tier audit only, or self-attested "audited" with no report linked |
| 1-2 | No audits, or audits clearly faked (dates don't match code commits) |

## 2. Backers / Funding Quality

| Score | Anchor |
|-------|--------|
| 9-10 | Tier-1 lead (Paradigm/a16z/Multicoin/Delphi/Pantera) + 2+ tier-2 names, $20M+ raised, publicly disclosed valuation |
| 7-8 | Tier-1 lead OR strong tier-2 syndicate (RockawayX, Figment, CMS, NGC), $5M-$20M |
| 5-6 | Tier-2 lead, undisclosed amount, or VC-backed but amount not announced |
| 3-4 | Single smaller fund, or "backed by [unknown name]" |
| 1-2 | No disclosed investors, anon team with no VC connection |

## 3. Transparency & Docs

| Score | Anchor |
|-------|--------|
| 9-10 | Comprehensive docs (Mintlify), JSON-LD schema, public proof-of-reserves, on-chain governance visible, audit reports downloadable |
| 7-8 | Solid docs with all key sections, security overview linked, contracts page |
| 5-6 | Basic docs, audit mentioned but no report link, contracts address listed |
| 3-4 | Marketing site only, "whitepaper coming soon", no on-chain proof |
| 1-2 | No docs, just a pitch deck and a Discord |

## 4. Strategy / Mechanism Soundness

| Score | Anchor |
|-------|--------|
| 9-10 | Time-tested institutional approach (delta-neutral, market-making, lending) with multi-year track record elsewhere; explicit risk framework |
| 7-8 | Solid concept with clear risk decomposition, addresses known failure modes (basis-trade funding risk, FX hedge rollover) |
| 5-6 | Standard DeFi primitive (AMM, lending) without novel risk vectors |
| 3-4 | Novel mechanism with untested risk model |
| 1-2 | Ponzi-nomics, rebasing tokens, algorithmic peg without backing |

## 5. Smart Contract Maturity

| Score | Anchor |
|-------|--------|
| 9-10 | Contracts live >6 months, >$10M real TVL, no exploits, immutable or 48h+ timelock |
| 7-8 | Live 1-6 months, $1M-$10M TVL, 48h timelock, multi-sig with 5+ signers |
| 5-6 | Live <1 month OR <$1M TVL, standard timelock |
| 3-4 | Pre-launch (deployed but not in use), 24h timelock, multisig <5 |
| 1-2 | Not yet deployed, or deployed without timelock |

## 6. Team Disclosure

| Score | Anchor |
|-------|--------|
| 9-10 | Public founders with strong domain track record (ex-Google quant, ex-Jane Street, ex-Bloomberg, prior successful exits), GitHub contributions, active in public |
| 7-8 | Founders public, relevant background but not multiple successful exits, some GitHub presence |
| 5-6 | One founder public, rest anon, or background vague ("serial entrepreneur") |
| 3-4 | All pseudonymous, no LinkedIn, but doxxed by tier-1 VCs |
| 1-2 | Fully anonymous, no VC doxxing, no GitHub presence |

## 7. Yield Sustainability

| Score | Anchor |
|-------|--------|
| 9-10 | Headline APY = DefiLlama APY (real, no incentives), derived from real revenue sources |
| 7-8 | Headline 15-20%, real APY 8-12% with rest in points/boosts that have a credible token-airdrop roadmap |
| 5-6 | Real APY 5-8%, points exist but no clear conversion to value |
| 3-4 | Headline 30%+, real APY <3%, gap is unexplained token emissions |
| 1-2 | APY >50%, source unknown or relies on new entrants (Ponzi) |

## 8. Regulatory / Legal Posture

| Score | Anchor |
|-------|--------|
| 9-10 | Cayman/Swiss foundation, MiCA-compliant for EU, OFAC-compliant, terms of service, KYC option, registered MSB if US-facing |
| 7-8 | Offshore entity, basic ToS, jurisdictional restrictions disclosed |
| 5-6 | Some legal docs, jurisdiction ambiguous |
| 3-4 | Anonymous team, no legal entity, "not financial advice" boilerplate only |
| 1-2 | Token classified as security, SEC investigation history, or rug-pull pattern |

## Final Verdict Mapping

| Avg Score | Verdict Emoji | Recommended Position |
|-----------|---------------|----------------------|
| 8.5-10 | 🟢 | Standard size, full position OK |
| 6.5-8.4 | 🟢 (smaller) | Half size, follow-up research in 30 days |
| 5-6.4 | 🟡 | Quarter size or watch only |
| 3-4.9 | 🟠 | Wait for more evidence or skip |
| <3 | 🔴 | Do not deposit |

## Concrete Examples (Tori.finance case)

| Dimension | Score | Reason |
|-----------|-------|--------|
| Security audits | 9 | Sherlock + Nethermind, 0 critical, $1M bounty, Nexus Mutual cover |
| Backers | 8 | Delphi lead + ScaleX + QInvest |
| Transparency | 9 | Mintlify docs, Accountable PoR, JSON-LD, downloadable audits |
| Strategy | 7 | Institutional delta-neutral is sound, but live execution unproven |
| Smart contract maturity | 5 | Deployed ~6 weeks, $0 real deposits |
| Team disclosure | 5 | Mehmet B. public but rest anon |
| Yield sustainability | 7 | 6.15% real APY, 8.73% in Cores points, credible airdrop roadmap |
| Regulatory posture | 6 | Cayman entity, KYC option for minting |
| **Average** | **7.0** | 🟢 Smaller position |

This matches the headline "7.5/10" with a "smaller position" recommendation. Use this template verbatim for any future protocol — fill in the anchors based on what you find.