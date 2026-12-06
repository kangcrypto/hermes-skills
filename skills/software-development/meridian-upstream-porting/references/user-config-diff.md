# user-config.json Diff: Our Bot vs Upstream (as of 2026-06-09)

Source comparison: `/root/meridian/user-config.json` (46 keys, ours) vs `/root/research/meridian-upstream/user-config.example.json` (90 keys, upstream).

## Key Counts
- ours: 46 keys
- upstream: 90 keys
- shared: 37 keys
- matched (same value): 18
- diff val: 19
- only ours: 9
- missing (upstream only): 53

## Live-Tuned Values (Your Edge)
These differ from upstream defaults — your live tuning from 3+ months of running the bot:

| Key | Ours | Upstream Default | Impact |
|---|---|---|---|
| `minFeeActiveTvlRatio` | `0.005` | `0.05` | **10x more aggressive** screening |
| `stopLossPct` | `-10` | `-50` | **5x tighter** stop loss (less pain per loss) |
| `maxPositions` | `2` | `3` | One fewer concurrent position |
| `deployAmountSol` | `0.3` | `0.5` | Smaller per-position size |
| `gasReserve` | `0.05` | `0.2` | Tighter SOL reserve |
| `minSolToOpen` | `0.15` | `0.55` | Allow opening dgn wallet lebih kecil |
| `maxTvl` | `5_000_000` | `150_000` | Allow pool TVL 33x lebih besar |
| `maxMcap` | `1.5B` | `10M` | Allow mcap 150x lebih besar |
| `minClaimAmount` | `10` | `5` | Claim lebih jarang |
| `temperature` | `0.3` | `0.373` | Slightly more deterministic LLM |
| `telegramChatId` | `686215682` | `''` | Already set (boss) |

## Type Mismatches (STRING in ours, NUMBER in upstream)
- `maxBinStep: "125"`
- `maxMcap: "1500000000"`
- `maxTvl: "5000000"`
- `minBinStep: "80"`
- `minFeeActiveTvlRatio: "0.005"`
- `minVolume: "500"`
- `managementIntervalMin: "10"`

JS coercion mostly works, but use `Number(value)` explicitly to avoid edge cases. Or fix the JSON.

## Only in Ours (Legacy/Custom — Don't Remove Yet)
```
_lastAgentTune, _lastEvolved, _positionsAtEvolution  (internal tracking, harmless)
binsBelow              (legacy alias for defaultBinsBelow)
minFee30m, minVolume30m (our 30m-specific gate, distinct from upstream's TF scaling)
priceChangeThresholdPct: -30  (our dip-from-ATH filter, unique to our bot)
rpcFallbackUrl         (our secondary RPC)
takeProfitFeePct       (our alias for takeProfitPct)
```

`priceChangeThresholdPct: -30` is **our unique edge** — upstream doesn't filter by ATH dip.

## Only in Upstream (53 keys missing from our user-config.json)
Config code in our config.js already provides safe defaults for ALL of these. To activate, just add to user-config.json:

### Screening extras
- `excludeHighSupplyConcentration: true`
- `minQuoteOrganic: 60`
- `avoidPvpSymbols: true`
- `blockPvpSymbols: false`
- `maxBotHoldersPct: 30`
- `maxTop10Pct: 60`
- `allowedLaunchpads: []`
- `minTokenAgeHours: null`
- `maxTokenAgeHours: null`
- `category: "trending"`
- `screeningSource: "meteora"`
- `useDiscordSignals: false`
- `discordSignalMode: "merge"`

### Cooldowns
- `oorCooldownTriggerCount: 3`
- `oorCooldownHours: 12`
- `repeatDeployCooldownEnabled: true`
- `repeatDeployCooldownTriggerCount: 3`
- `repeatDeployCooldownHours: 12`
- `repeatDeployCooldownScope: "token"`
- `repeatDeployCooldownMinFeeEarnedPct: 0`
- `minAgeBeforeYieldCheck: 60`

### Trailing TP
- `trailingTakeProfit: true`
- `trailingTriggerPct: 3`
- `trailingDropPct: 1.5`
- `pnlSanityMaxDiffPct: 5`

### Misc
- `solMode: false`
- `takeProfitPct: 5`
- `stopLossPct: -50`
- `minFeePerTvl24h: 7`
- `outOfRangeBinsToClose: 10`
- `autoSwapAfterClaim: false`
- `defaultBinsBelow: 69`
- `minBinsBelow: 35`
- `maxBinsBelow: 69`
- `maxTokens: 4096`
- `emergencyPriceDropPct: -50`

### Darwinian (not yet ported)
- `darwinEnabled: true`
- `darwinWindowDays: 60`
- `darwinRecalcEvery: 5`
- `darwinBoost: 1.05`
- `darwinDecay: 0.95`
- `darwinFloor: 0.3`
- `darwinCeiling: 2.5`
- `darwinMinSamples: 10`

### HiveMind (not yet ported, share with caution)
- `agentId: ""`
- `publicApiKey: ""`
- `agentMeridianApiUrl: "https://api.agentmeridian.xyz/api"`
- `lpAgentRelayEnabled: false`
- `hiveMindPullMode: "auto"`
- `llmApiKey: ""`
- `llmBaseUrl: ""`
- `llmModel: "<model>"`

### Chart indicators (not yet ported)
- `chartIndicators: { enabled: false, ...supertrend+RSI+BB config... }`

## Recommended user-config.json Patch (Low Risk)
The safest single update to activate more features:
```json
{
  "trailingTakeProfit": true,
  "trailingTriggerPct": 3,
  "trailingDropPct": 1.5,
  "oorCooldownTriggerCount": 3,
  "oorCooldownHours": 12,
  "minAgeBeforeYieldCheck": 60,
  "excludeHighSupplyConcentration": true,
  "minQuoteOrganic": 60,
  "maxBotHoldersPct": 30,
  "maxTop10Pct": 60,
  "outOfRangeBinsToClose": 10,
  "minFeePerTvl24h": 7,
  "screeningSource": "meteora",
  "category": "trending"
}
```
