"""Replication script for the L-C-M screening index (revision, Oct 2026).

Inputs (collected manually from the RWA.xyz platform, see data/README.md):
  data/assets_september_2026.csv      asset-level September 2026 values and the platform summary
  data/networks_september_2026.csv    per-chain holders, active addresses, transfer volume
  data/fund_flows_september_2026.csv  September mints and burns

Outputs (written to results/):
  inputs_derived.csv        the nine input variables per asset (Table IV)
  scores_main.csv           L, C, M, composite under the main specification (Table VI)
  scores_weights.csv        composite under alternative weights (Table VII)
  robustness_ranks.csv      composite rank under each robustness specification (Table VIII)
  correlations.csv          Spearman correlations among the nine inputs (Table IX)
  leave_one_out.csv         rank stability when each asset is dropped (Table X)
  perturbation.csv          rank stability under +/-20% input noise (Table X)
  summary.txt               short text summary of all checks

Run:  python3 code/score.py   (from the repository root)
"""
import os
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "results")
os.makedirs(OUT, exist_ok=True)

BENCHMARK = "USDC"
SEED = 20261006

# Direction of each input: +1 = a higher value raises the screening score, -1 = protective.
DIRECTION = {
    "turnover": -1, "active_ratio": -1, "transfer_intensity": -1, "avg_transfer_size": +1,
    "holders": -1, "avg_value_per_holder": +1, "hhi_holders": +1,
    "hhi_active": +1, "hhi_volume": +1,
}
L_VARS = ["turnover", "active_ratio", "transfer_intensity", "avg_transfer_size"]
C_VARS = ["holders", "avg_value_per_holder", "hhi_holders"]
M_VARS = ["hhi_active", "hhi_volume"]
HHI_VARS = ["hhi_holders", "hhi_active", "hhi_volume"]
# Heavy-tailed level variables that are log-scaled before min-max in the main spec.
LOG_VARS = ["turnover", "transfer_intensity", "avg_transfer_size", "holders", "avg_value_per_holder"]


def hhi(shares):
    s = pd.Series(shares, dtype=float).fillna(0)
    s = s[s > 0]
    if s.sum() == 0:
        return np.nan
    w = s / s.sum()
    return float((w ** 2).sum())


def build_inputs(source="september"):
    """Derive the nine inputs.

    source="september": September 2026 values (main specification). Total value and holders
        are the early-September snapshots, active addresses and transfer volume are calendar
        September totals across networks. The platform publishes the transfer count only as a
        trailing 30-day figure, so the count is taken from the asset summary (30 days to
        6 October 2026).
    source="summary": every L and C input from the asset summary of 6 October 2026
        (trailing 30 days); reported as a robustness check.
    """
    a = pd.read_csv(os.path.join(DATA, "assets_september_2026.csv")).set_index("ticker")
    n = pd.read_csv(os.path.join(DATA, "networks_september_2026.csv"))
    f = pd.read_csv(os.path.join(DATA, "fund_flows_september_2026.csv")).set_index("ticker")

    x = pd.DataFrame(index=a.index)
    x["category"] = a["rwa_xyz_asset_class"]
    cnt = a["now_monthly_transfer_count"]
    if source == "september":
        value = a["sep_tvl_usd"]
        vol = a["sep_transfer_volume_usd"]
        hold = a["sep_holders"]
        act = a["sep_active_addresses_sum_of_chains"]
    elif source == "summary":
        value = a["now_total_value_usd"]
        vol = a["now_monthly_transfer_volume_usd"]
        hold = a["now_holders"]
        act = a["now_active_addresses_30d"]
    else:
        raise ValueError(source)
    x["asset_value"] = value
    x["turnover"] = vol / value
    x["active_ratio"] = act / hold
    x["transfer_intensity"] = cnt / hold
    x["avg_transfer_size"] = vol / cnt
    x["holders"] = hold.astype(float)
    x["avg_value_per_holder"] = value / hold
    # Chain concentration uses the September per-network breakdown.
    g = n.groupby("ticker")
    x["hhi_holders"] = g["holders"].apply(hhi)
    x["hhi_active"] = g["active_addresses_sep2026"].apply(hhi)
    x["hhi_volume"] = g["transfer_volume_sep2026_usd"].apply(hhi)
    x["n_chains_tvl"] = a["sep_num_networks_with_tvl"]
    # Primary-market flow relative to on-chain transfer volume (R1.4), September.
    x["primary_flow_share"] = f["gross_primary_flow_usd"] / a["sep_transfer_volume_usd"]
    return x


def norm(col, direction, ref=None):
    """Min-max to a 0-100 screening scale (higher = more limited exitability, concentration or chain dependency). ref = values that define the bounds."""
    ref = col if ref is None else ref
    lo, hi = ref.min(), ref.max()
    if hi == lo:
        return pd.Series(50.0, index=col.index)
    z = (col - lo) / (hi - lo)
    z = z.clip(0, 1)
    return 100 * (z if direction > 0 else 1 - z)


def score(x, sample, log=True, hhi_fixed=True, bounds_sample=None, method="minmax", c_vars=None):
    """Return L, C, M, composite for `sample` (list of tickers).

    log         log10-transform heavy-tailed level variables before scaling
    hhi_fixed   HHIs scaled on their natural 0-1 range (x100) rather than min-max
    bounds_sample  tickers that define min-max bounds (default: the sample itself)
    method      "minmax" or "percentile"
    """
    bounds_sample = sample if bounds_sample is None else bounds_sample
    xs = x.loc[sample]
    xb = x.loc[bounds_sample]
    r = pd.DataFrame(index=sample)
    for v, d in DIRECTION.items():
        col, ref = xs[v].astype(float), xb[v].astype(float)
        if hhi_fixed and v in HHI_VARS:
            r[v] = 100 * (col if d > 0 else 1 - col)
            continue
        if log and v in LOG_VARS:
            col, ref = np.log10(col), np.log10(ref)
        if method == "percentile":
            pct = col.rank(pct=True, method="average")
            pct = (pct - pct.min()) / (pct.max() - pct.min())
            r[v] = 100 * (pct if d > 0 else 1 - pct)
        else:
            r[v] = norm(col, d, ref)
    out = pd.DataFrame(index=sample)
    out["L"] = r[L_VARS].mean(axis=1)
    out["C"] = r[c_vars or C_VARS].mean(axis=1)
    out["M"] = r[M_VARS].mean(axis=1)
    out["composite"] = out[["L", "C", "M"]].mean(axis=1)
    return out, r


def ranks(s):
    return s.rank(ascending=False, method="min").astype(int)


def spearman(a, b):
    """Spearman correlation on the assets present in both rankings."""
    d = pd.concat([pd.Series(a), pd.Series(b)], axis=1).dropna()
    return float(d.iloc[:, 0].rank().corr(d.iloc[:, 1].rank()))


def main():
    x = build_inputs()
    rwas = [t for t in x.index if t != BENCHMARK]
    x.round(6).to_csv(os.path.join(OUT, "inputs_derived.csv"))

    # Main specification: USDC outside bounds, log-scaled levels, HHIs on fixed 0-1 range.
    main_s, comp = score(x, rwas)
    main_s = main_s.sort_values("composite", ascending=False)
    tbl = main_s.join(x[["category"]]).round(2)
    tbl["rank"] = ranks(main_s["composite"])
    tbl.to_csv(os.path.join(OUT, "scores_main.csv"))
    comp.round(2).to_csv(os.path.join(OUT, "component_scores_main.csv"))

    # Alternative weights (Table VI).
    w = {"equal": (1/3, 1/3, 1/3), "exitability_heavy": (.5, .25, .25),
         "concentration_heavy": (.25, .5, .25), "chain_dependency_heavy": (.25, .25, .5)}
    tw = pd.DataFrame({k: main_s["L"]*a + main_s["C"]*b + main_s["M"]*c for k, (a, b, c) in w.items()})
    tw.round(2).to_csv(os.path.join(OUT, "scores_weights.csv"))

    # Robustness specifications.
    specs = {
        "main": score(x, rwas)[0],
        "raw_minmax_no_log": score(x, rwas, log=False)[0],
        "hhi_minmax": score(x, rwas, hhi_fixed=False)[0],
        "percentile_ranks": score(x, rwas, method="percentile")[0],
        "usdc_in_bounds": score(x, rwas, bounds_sample=list(x.index))[0],
        "C_without_holders": score(x, rwas, c_vars=["avg_value_per_holder", "hhi_holders"])[0],
        "simple_minmax": score(x, rwas, log=False, hhi_fixed=False, bounds_sample=list(x.index))[0],
    }
    rob = pd.DataFrame({k: ranks(v["composite"]) for k, v in specs.items()})
    no_gldx = [t for t in rwas if t != "GLDx"]
    rob["without_GLDx"] = ranks(score(x, no_gldx)[0]["composite"]).reindex(rob.index)
    for k, (a, b, c) in w.items():
        if k != "equal":
            rob[f"weights_{k}"] = ranks(main_s["L"]*a + main_s["C"]*b + main_s["M"]*c)
    rob = rob.loc[main_s.index]
    rob.to_csv(os.path.join(OUT, "robustness_ranks.csv"))
    rho = {k: spearman(rob["main"], rob[k]) for k in rob.columns}

    # Inputs from the asset summary of 6 October 2026 (trailing 30 days) instead of September values.
    xs_sum = build_inputs(source="summary")
    summ = score(xs_sum, rwas)[0]
    summ_cmp = pd.DataFrame({"composite_september": main_s["composite"],
                             "composite_summary": summ["composite"].reindex(main_s.index),
                             "rank_september": ranks(main_s["composite"]),
                             "rank_summary": ranks(summ["composite"]).reindex(main_s.index)})
    summ_cmp.round(2).to_csv(os.path.join(OUT, "summary_inputs_check.csv"))
    rho_summary = spearman(main_s["composite"], summ["composite"])

    # Correlations among the seven L and C inputs plus the two M HHIs (R1.7).
    corr = x.loc[rwas, L_VARS + C_VARS + M_VARS].astype(float).corr(method="spearman")
    corr.round(2).to_csv(os.path.join(OUT, "correlations.csv"))

    # Leave-one-out (R1.8).
    loo = {}
    for t in rwas:
        sub = [s for s in rwas if s != t]
        s = score(x, sub)[0]["composite"]
        loo[t] = {"rho_vs_main": spearman(ranks(main_s.loc[sub, "composite"]), ranks(s)),
                  "max_rank_shift": int((ranks(main_s.loc[sub, "composite"]) - ranks(s)).abs().max())}
    loo = pd.DataFrame(loo).T
    loo.to_csv(os.path.join(OUT, "leave_one_out.csv"))

    # Input perturbation, +/-20% multiplicative noise on every raw input (R2.4).
    rng = np.random.default_rng(SEED)
    raw = ["turnover", "active_ratio", "transfer_intensity", "avg_transfer_size", "holders",
           "avg_value_per_holder"]
    base_rank = ranks(main_s["composite"])
    rank_draws, rhos = [], []
    for _ in range(1000):
        xp = x.copy()
        for v in raw:
            xp.loc[rwas, v] = x.loc[rwas, v] * rng.uniform(0.8, 1.2, len(rwas))
        r = ranks(score(xp, rwas)[0]["composite"])
        rank_draws.append(r)
        rhos.append(spearman(base_rank, r.loc[base_rank.index]))
    rd = pd.DataFrame(rank_draws)[base_rank.index]
    pert = pd.DataFrame({
        "main_rank": base_rank,
        "median_rank": rd.median().astype(int),
        "p05_rank": rd.quantile(.05).astype(int),
        "p95_rank": rd.quantile(.95).astype(int),
        "share_same_rank": (rd == base_rank).mean().round(3),
    }).loc[main_s.index]
    pert.to_csv(os.path.join(OUT, "perturbation.csv"))

    with open(os.path.join(OUT, "summary.txt"), "w") as fh:
        fh.write("MAIN SCORES (USDC outside bounds; log-scaled levels; HHIs on fixed 0-1 scale)\n")
        fh.write(tbl.to_string() + "\n\n")
        fh.write("SPEARMAN RANK CORRELATION OF EACH SPEC WITH MAIN\n")
        fh.write("\n".join(f"  {k:32s} {v:.3f}" for k, v in rho.items()) + "\n\n")
        fh.write("ROBUSTNESS RANKS\n" + rob.to_string() + "\n\n")
        fh.write(f"ASSET-SUMMARY INPUTS (30 days to 6 Oct 2026): Spearman with main = {rho_summary:.3f}, "
                 f"max composite change = {(summ_cmp.composite_summary - summ_cmp.composite_september).abs().max():.2f}\n"
                 + summ_cmp.round(2).to_string() + "\n\n")
        fh.write("LEAVE-ONE-OUT\n" + loo.to_string() + "\n\n")
        fh.write(f"PERTURBATION (1000 draws, +/-20%): median Spearman = {np.median(rhos):.3f}, "
                 f"5th pct = {np.percentile(rhos, 5):.3f}\n" + pert.to_string() + "\n\n")
        fh.write("INPUT CORRELATIONS (Spearman)\n" + corr.round(2).to_string() + "\n\n")
        fh.write("DERIVED INPUTS\n" + x.round(4).to_string() + "\n")
    print(open(os.path.join(OUT, "summary.txt")).read())


if __name__ == "__main__":
    main()
