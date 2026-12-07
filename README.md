# Replication package: L–C–M screening index for tokenized real-world assets

This repository contains the data and code needed to reproduce every number and table in

> *Beyond TVL: An Explainable Screening Index for Tokenized Real-World Assets* (revised version, October 2026).

The index screens tokenized real-world assets (RWAs) on three dimensions built from public on-chain data:

- **Limited exitability (L):** higher values mean more limited observable exitability on-chain. Inputs: on-chain transfer turnover, active ratio, transfer intensity and average transfer size.
- **Concentration score (C):** holder count, average value per holder and the cross-chain concentration of holders.
- **Chain-dependency score (M):** the cross-chain concentration of active addresses and of transfer volume.

The composite is the mean of L, C and M, on a 0–100 scale where a higher value indicates, relative to the other assets in the sample, lower observed on-chain activity, higher concentration or higher chain dependency. The scores are relative positions in a pilot sample of nine RWAs. They describe observable on-chain characteristics and are not assessments of credit quality, solvency or issuer conduct.

The index is designed as a simple, reproducible preliminary screen: anyone can collect the same public fields from RWA.xyz for any listed asset, run the code below and obtain the scores without proprietary data.

## Data source

All data come from **RWA.xyz** (https://app.rwa.xyz), a public analytics platform for tokenized assets. Values were recorded manually from each asset's public page between 2 and 6 October 2026. They cover:

- **Monthly activity:** September 2026 active addresses, transfer volume and fund flows, broken down by network.
- **Levels:** TVL and holders by network, as of 2–5 September 2026.
- **Asset summary:** Key Facts / Market Data panel as of 6 October 2026. The 30-day fields there are trailing windows. The main scores use only its transfer count, which the platform publishes in no other form; the other summary fields are used in one robustness check.

[`data/README.md`](data/README.md) documents every file, column, convention, check and known data issue. RWA.xyz figures change continuously, so these CSV files are the archived snapshot used in the paper.

**Sample:** BUIDL, BENJI, OUSG, USTB, USDY (U.S. Treasury funds); HLSCOPE, STAC (corporate credit); GLDx, XAUT (gold). USDC is included as a benchmark only and is excluded from the normalization bounds. The inclusion rule is TVL on at least two networks.

## Repository layout

```
data/
  README.md                        data note: source, dates, conventions, checks, known issues
  assets_september_2026.csv        one row per asset (descriptive fields, September values, 6 Oct summary)
  networks_september_2026.csv      one row per asset x network (TVL, holders, active addresses, transfer volume)
  fund_flows_september_2026.csv    September 2026 mints and burns per asset
  nav_reference_points.csv         reference NAV points (not used in any score)
code/
  score.py                         computes inputs, scores and all robustness checks
  make_tables.py                   writes the LaTeX tables used in the paper
results/                           created by the code (committed for reference)
requirements.txt
```

## How to reproduce

You need Python 3.9 or later.

```bash
git clone <this-repository-url>
cd rwa-lcm-replication
python3 -m venv .venv && source .venv/bin/activate   # optional
pip install -r requirements.txt
python3 code/score.py        # computes scores and robustness checks, writes results/*.csv and results/summary.txt
python3 code/make_tables.py  # writes results/tables/*.tex
```

Both scripts finish in a few seconds. The perturbation test uses a fixed random seed (20261006), so every run gives identical output.

## Outputs and where they appear in the paper

| File | Contents | Paper |
|---|---|---|
| `results/inputs_derived.csv` | the nine input variables per asset, plus primary-flow share | Tables IV and V |
| `results/scores_main.csv` | L, C, M, composite and rank under the main specification | Table VI |
| `results/component_scores_main.csv` | the 0–100 score of every input | Section 6 |
| `results/scores_weights.csv` | composite under alternative weights | Table VII |
| `results/robustness_ranks.csv` | composite rank under each alternative specification | Table VIII |
| `results/correlations.csv` | Spearman correlations among the inputs | Table IX |
| `results/leave_one_out.csv` | rank stability when each asset is dropped | Table X |
| `results/perturbation.csv` | rank stability under ±20% random noise on all inputs (1,000 draws) | Table X |
| `results/summary_inputs_check.csv` | composite and rank when L and C use the 6 October asset summary | Section 6.3 |
| `results/summary.txt` | one-page text summary of all of the above | – |
| `results/tables/*.tex` | LaTeX table bodies reproduced in the manuscript | Tables II and IV–X |

## How the scores are calculated

This section follows Sections 4 and 5 of the paper step by step. All calculations are in `code/score.py`. The ticker BENJI is used as a worked example throughout; its values can be checked against `results/inputs_derived.csv` and `results/component_scores_main.csv`.

### Step 1. Input variables

Six inputs use the September 2026 values in `data/assets_september_2026.csv` (`sep_*` columns). Value and holders are the start-of-September snapshots, and active addresses and transfer volume are September totals across networks, so they match the per-network file used for the HHIs. The platform publishes the transfer count only as a trailing 30-day figure, so TI and ATS use the count from the asset summary of 6 October 2026 (`now_monthly_transfer_count`).

| Variable (paper) | Formula | Data columns | Enters |
|---|---|---|---|
| Turnover (on-chain transfer turnover) | September transfer volume ÷ value | `sep_transfer_volume_usd`, `sep_tvl_usd` | L |
| AR (active ratio) | September active addresses (sum across networks) ÷ holders | `sep_active_addresses_sum_of_chains`, `sep_holders` | L |
| TI (transfer intensity) | 30-day transfer count ÷ holders | `now_monthly_transfer_count`, `sep_holders` | L |
| ATS (average transfer size, US$) | September transfer volume ÷ 30-day transfer count | `sep_transfer_volume_usd`, `now_monthly_transfer_count` | L |
| Holders | holder count | `sep_holders` | C |
| AVH (average value per holder, US$) | value ÷ holders | `sep_tvl_usd`, `sep_holders` | C |

The three concentration inputs come from the September 2026 breakdown by network in `data/networks_september_2026.csv`, with one row per asset and network:

| Variable (paper) | Per-network column | Enters |
|---|---|---|
| HHI_h (holders across networks) | `holders` | C |
| HHI_a (active addresses across networks) | `active_addresses_sep2026` | M |
| HHI_v (transfer volume across networks) | `transfer_volume_sep2026_usd` | M |

For each asset, each network's share of the cross-network total is computed and the squared shares are summed:

```
s_k = x_k / (x_1 + x_2 + ... + x_n)        x_k = value on network k
HHI = s_1² + s_2² + ... + s_n²
```

The HHI equals 1 when all activity is on one network and 1/n when it is spread evenly over n networks. Networks with a zero or blank value are left out before the shares are computed, so a blank and a zero give the same HHI (see `data/README.md` for what blank cells mean).

*BENJI:* holders are 1,099 on Stellar out of 1,124 across its 8 networks, so HHI_h = 0.956. Active addresses are 72 of 78 on Stellar, so HHI_a = 0.853. All September transfer volume is on Stellar, so HHI_v = 1.000.

The primary-flow share, (September mints + burns) ÷ September transfer volume, is reported in Table V alongside the index. It does not enter any score.

### Step 2. Log transform

Turnover, TI, ATS, Holders and AVH span several orders of magnitude, so they are transformed with log10 before scaling. AR and the three HHIs are not transformed.

### Step 3. Scaling to 0–100

Each input is mapped to a 0–100 scale oriented in the direction of its dimension, so that a higher value always indicates more limited exitability, more concentration or more chain dependency:

```
score-increasing input (ATS, AVH):                     Norm(x) = 100 · (x − min) / (max − min)
score-decreasing input (Turnover, AR, TI, Holders):    Norm(x) = 100 · (max − x) / (max − min)
HHI_h, HHI_a, HHI_v:                                   Norm(HHI) = 100 · HHI
```

- `min` and `max` are taken over the nine RWAs, after the log transform where it applies. USDC is a benchmark only and does not set the bounds.
- The HHIs already lie between 0 and 1, so they are scaled on that fixed range. Their scores therefore do not depend on which other assets are in the sample.
- Lower turnover, AR, TI and holder count raise the score. A larger average transfer size raises L, because activity that consists of a few large transfers offers fewer potential counterparties. A larger average value per holder raises C, because the holdings sit with fewer, larger holders.

*BENJI:* it has the lowest turnover, AR and TI among the nine RWAs, so each of these scores 100. Its ATS of US$10,970 lies between GLDx (US$39, the minimum) and STAC (US$18.8 million, the maximum); on the log scale this gives 43.08.

### Step 4. Dimension scores and composite

Each dimension is the equal-weighted mean of its scaled inputs, and the composite is the equal-weighted mean of the three dimensions:

```
L = [Norm(Turnover) + Norm(AR) + Norm(TI) + Norm(ATS)] / 4
C = [Norm(Holders) + Norm(AVH) + Norm(HHI_h)] / 3
M = [Norm(HHI_a) + Norm(HHI_v)] / 2
Composite = (L + C + M) / 3
```

Equal weights follow the OECD (2008) handbook on composite indicators, since there is no external outcome against which weights could be estimated. Table VII reports three alternative weightings of (L, C, M): exitability-heavy (0.5, 0.25, 0.25), concentration-heavy (0.25, 0.5, 0.25) and chain-dependency-heavy (0.25, 0.25, 0.5).

*BENJI:*

```
L = (100 + 100 + 100 + 43.08) / 4         = 85.77
C = (45.98 + 58.22 + 95.61) / 3           = 66.60
M = (85.31 + 100.00) / 2                  = 92.65
Composite = (L + C + M) / 3               = 81.68   (rank 1 of 9; computed from unrounded values)
```

### Step 5. Robustness checks

`score.py` recomputes the ranking under each of the following and reports the Spearman correlation with the main ranking (Tables VIII and X):

- no log transform
- min–max scaling of the HHIs
- percentile ranks in place of min–max scaling
- USDC inside the normalization bounds
- C without the holder count
- simple min–max (USDC in the bounds, no log transform, min–max HHIs)
- sample without GLDx
- the three alternative weightings above
- asset-summary inputs: every L and C input taken from the asset summary of 6 October 2026 (trailing 30 days), written to `results/summary_inputs_check.csv`
- leave-one-out: each asset dropped in turn
- perturbation: every input of every asset multiplied by independent random noise of ±20%, 1,000 draws with seed 20261006

### Reading the scores

The scores are relative positions within the pilot sample of nine RWAs. Adding or removing assets can move the min–max bounds of the non-HHI inputs. The scores describe observable on-chain characteristics and are not assessments of credit quality, solvency or issuer conduct. For fund tokens, low on-chain activity can reflect subscriptions and redemptions processed by the issuer at NAV, which the index does not observe.

## Citation

If you use this package, please cite the paper (full reference to be added on publication).

## License

Code: MIT. Data: derived from RWA.xyz public pages; please also credit RWA.xyz as the source.
