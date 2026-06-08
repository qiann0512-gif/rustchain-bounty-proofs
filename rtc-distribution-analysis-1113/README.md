# RTC Token Distribution Analysis (#1113)

GitHub: `qiann0512-gif`

RTC wallet / miner ID: `github-qiann0512-gif`

Snapshot UTC: `2026-06-08T00:44:18Z`

## Public API Scope

I queried the public RustChain API surface available without authentication:

- `https://rustchain.org/api/miners?limit=1000`
- `https://rustchain.org/wallet/balance?miner_id=<miner_id>` for every miner returned by the miner API
- `https://rustchain.org/epoch` for epoch and supply context

I also probed likely rich-list or all-wallet endpoints:

- `/api/stats` -> 404 on `rustchain.org`
- `/api/balances` -> 404
- `/api/wallets` -> 404
- `/api/holders` -> 404
- `/wallet/rich-list` -> 404
- `/wallet/top` -> 404

So this report is a reproducible **public active-miner balance distribution**, not a private/admin chain-wide holder list. The CSV and script are included so maintainers can rerun the snapshot if a richer public endpoint becomes available.

Artifacts:

- Script: [`analyze_rtc_distribution.py`](./analyze_rtc_distribution.py)
- Raw CSV: [`rtc_active_miner_balances.csv`](./rtc_active_miner_balances.csv)
- Summary JSON: [`rtc_distribution_summary.json`](./rtc_distribution_summary.json)
- Lorenz curve: [`rtc_lorenz_curve.svg`](./rtc_lorenz_curve.svg)
- Balance histogram: [`rtc_balance_histogram.svg`](./rtc_balance_histogram.svg)

## Summary Metrics

| Metric | Value |
| --- | ---: |
| Current epoch | 187 |
| Total supply from `/epoch` | 8,388,608 RTC |
| Enrolled miners from `/epoch` | 23 |
| Active visible wallets from `/api/miners?limit=1000` | 20 |
| Active visible non-zero wallets | 19 |
| Active visible total RTC | 1,361.516124 |
| Gini coefficient, all visible active wallets | 0.795485 |
| Founder/project filter hints | `sophia`, `scott`, `elyan`, `founder` |
| Non-founder visible wallets | 16 |
| Non-founder visible non-zero wallets | 15 |
| Non-founder visible total RTC | 480.553067 |
| Gini coefficient, non-founder visible subset | 0.826488 |

## Top 10 Visible Holders Excluding Founder-Like Miner IDs

| Rank | Miner ID | RTC | Device family | Hardware type |
| ---: | --- | ---: | --- | --- |
| 1 | `RTC5800896ed658aa511D029361b6d7388ddb29248B` | 230.127043 | Apple Silicon | Apple Silicon (Modern) |
| 2 | `RTC1c5093d221006a8c83132b808b86739cb26e809e` | 175.750972 | Windows | Unknown/Other |
| 3 | `RTC1410e82d545ce0b3ffd21ca83e2465a8f2c3a64e` | 30.735598 | Apple Silicon | Apple Silicon (Modern) |
| 4 | `RTC219810c1e939b0f1a8887a5528949da0e5c97b78` | 18.331444 | Apple Silicon | Apple Silicon (Modern) |
| 5 | `bb` | 10.000000 | Windows | Unknown/Other |
| 6 | `trawolta` | 10.000000 | Windows | Unknown/Other |
| 7 | `claw-qinlingrongdeMacBook-Pro-48097` | 1.955865 | Apple Silicon | Apple Silicon (Modern) |
| 8 | `claw-wenkangdemini-29887` | 0.846363 | Apple Silicon | Apple Silicon (Modern) |
| 9 | `hektorhq` | 0.836888 | Apple Silicon | Apple Silicon (Modern) |
| 10 | `still_worthy` | 0.751359 | x86 | x86-64 (Modern) |

## Concentration

All visible active wallets:

- Top 1 share: 38.3463%
- Top 5 share: 94.4601%
- Top 10 share: 99.6766%

Non-founder visible subset:

- Top 1 share: 47.8880%
- Top 5 share: 96.7521%
- Top 10 share: 99.7466%

Interpretation: the public active-miner balance subset is highly concentrated. This is common for very early or thin active-miner snapshots, especially when only a small active set is exposed publicly. It should not be overread as the full RTC supply distribution because the public API does not expose a chain-wide rich list.

## Balance Buckets

| Balance bucket | Wallets | RTC |
| --- | ---: | ---: |
| `0` | 1 | 0.000000 |
| `>0-1` | 9 | 4.403504 |
| `>1-10` | 3 | 21.955865 |
| `>10-100` | 3 | 139.762863 |
| `>100` | 4 | 1,195.393892 |

## Charts

Lorenz curve:

![RTC Lorenz curve](./rtc_lorenz_curve.svg)

Balance histogram:

![RTC balance histogram](./rtc_balance_histogram.svg)

## Comparison To Small-Cap Crypto Distributions

The active-visible RTC Gini (`0.7955`) and non-founder visible Gini (`0.8265`) are in the high-concentration range, but not surprising for an early network where:

- the publicly visible active set is small,
- balances are still dominated by a few early participants,
- the public API does not expose every holder,
- and mining/bounty rewards are still bootstrapping distribution.

Relative interpretation:

- Mature large-cap chains often still show high address-level concentration because exchanges, custodians, treasuries, and early wallets dominate address balances.
- Early small-cap and pre-liquidity networks commonly show even higher concentration, often near or above the `0.85-0.95` range until distribution broadens.
- RustChain's visible active-miner subset currently sits around that early-stage boundary: concentrated, but with many small non-zero active wallets and no single non-founder visible wallet above half of the visible non-founder active-miner balance.

The best operational recommendation is to keep publishing periodic snapshots and broaden the public API coverage. A public rich-list or balance export endpoint would let the community distinguish active-miner concentration from full-supply holder concentration.

## Method

Gini coefficient formula over non-negative balances sorted ascending:

```text
G = (2 * sum(i * x_i) / (n * sum(x_i))) - ((n + 1) / n)
```

where `i` is 1-indexed after sorting.

Zero-balance active miners are included in the visible active-wallet calculation because they are part of the public miner set returned by the API.

No private API keys, private wallet pages, wallet secrets, withdrawals, transfers, exchange accounts, or fund-moving actions were used.
