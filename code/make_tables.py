"""Write the LaTeX tables used in the paper from the CSV outputs of score.py.

Run after score.py:  python3 code/make_tables.py
Output: results/tables/*.tex (tabular bodies that the manuscript reproduces verbatim)
"""
import os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
RES = os.path.join(ROOT, "results")
OUT = os.path.join(RES, "tables")
os.makedirs(OUT, exist_ok=True)

SHORT_CAT = {"U.S. Treasury Funds": "Treasury fund", "Corporate Credit": "Corporate credit",
             "Commodities": "Commodity (gold)", "Stablecoins": "Stablecoin"}


def money_m(v):
    return f"{v / 1e6:,.1f}"


def num(v, d=0):
    return f"{v:,.{d}f}"


def write(name, lines):
    with open(os.path.join(OUT, name), "w") as fh:
        fh.write("\n".join(lines) + "\n")


def main():
    a = pd.read_csv(os.path.join(DATA, "assets_september_2026.csv")).set_index("ticker")
    f = pd.read_csv(os.path.join(DATA, "fund_flows_september_2026.csv")).set_index("ticker")
    x = pd.read_csv(os.path.join(RES, "inputs_derived.csv")).set_index("ticker")
    s = pd.read_csv(os.path.join(RES, "scores_main.csv"), index_col=0)
    w = pd.read_csv(os.path.join(RES, "scores_weights.csv"), index_col=0)
    rob = pd.read_csv(os.path.join(RES, "robustness_ranks.csv"), index_col=0)
    corr = pd.read_csv(os.path.join(RES, "correlations.csv"), index_col=0)
    loo = pd.read_csv(os.path.join(RES, "leave_one_out.csv"), index_col=0)
    pert = pd.read_csv(os.path.join(RES, "perturbation.csv"), index_col=0)
    order = list(a.index)

    # Table II: September 2026 raw variables (transfer count: trailing 30 days to 6 Oct 2026).
    rows = []
    for t in order:
        r = a.loc[t]
        line = (f"{t} & {money_m(r.sep_tvl_usd)} & {num(r.sep_holders)} & "
                f"{num(r.sep_active_addresses_sum_of_chains)} & {num(r.now_monthly_transfer_count)} & "
                f"{money_m(r.sep_transfer_volume_usd)} & {int(r.sep_num_networks_with_tvl)} \\\\")
        if t == "USDC":
            rows.append("\\midrule")
        rows.append(line)
    write("table2_raw.tex", rows)

    # Table IV: derived inputs.
    rows = []
    for t in order:
        r = x.loc[t]
        line = (f"{t} & {r.turnover:.3f} & {r.active_ratio:.3f} & {r.transfer_intensity:.3f} & "
                f"{num(r.avg_transfer_size)} & {num(r.avg_value_per_holder)} & "
                f"{r.hhi_holders:.3f} & {r.hhi_active:.3f} & {r.hhi_volume:.3f} \\\\")
        if t == "USDC":
            rows.append("\\midrule")
        rows.append(line)
    write("table4_derived.tex", rows)

    # Primary-market flows versus on-chain transfer volume (September 2026).
    rows = []
    for t in order:
        r = f.loc[t]
        line = (f"{t} & {money_m(r.mints_usd)} & {money_m(r.burns_usd)} & "
                f"{money_m(r.gross_primary_flow_usd)} & {money_m(r.sep_transfer_volume_usd)} & "
                f"{r.gross_primary_flow_to_transfer_volume:.2f} \\\\")
        if t == "USDC":
            rows.append("\\midrule")
        rows.append(line)
    write("table_flows.tex", rows)

    # Table VI: main scores.
    rows = [f"{t} & {SHORT_CAT[s.loc[t, 'category']]} & {s.loc[t, 'L']:.2f} & {s.loc[t, 'C']:.2f} & "
            f"{s.loc[t, 'M']:.2f} & {s.loc[t, 'composite']:.2f} & {int(s.loc[t, 'rank'])} \\\\" for t in s.index]
    write("table5_scores.tex", rows)

    # Table VI: alternative weights.
    rows = [f"{t} & {w.loc[t, 'equal']:.2f} & {w.loc[t, 'exitability_heavy']:.2f} & "
            f"{w.loc[t, 'concentration_heavy']:.2f} & {w.loc[t, 'chain_dependency_heavy']:.2f} \\\\" for t in w.index]
    write("table6_weights.tex", rows)

    # Robustness ranks and Spearman correlation with the main ranking.
    cols = ["main", "raw_minmax_no_log", "hhi_minmax", "percentile_ranks", "usdc_in_bounds",
            "C_without_holders", "simple_minmax", "without_GLDx"]
    rows = []
    for t in rob.index:
        vals = ["--" if pd.isna(rob.loc[t, c]) else str(int(rob.loc[t, c])) for c in cols]
        rows.append(f"{t} & " + " & ".join(vals) + " \\\\")
    rows.append("\\midrule")
    rho = []
    for c in cols:
        d = rob[["main"]].join(rob[[c]], rsuffix="_alt").dropna()
        rho.append(f"{d.iloc[:, 0].rank().corr(d.iloc[:, 1].rank()):.2f}")
    rows.append("Spearman $\\rho$ & " + " & ".join(rho) + " \\\\")
    write("table7_robustness.tex", rows)

    # Input correlations.
    lab = {"turnover": "Turnover", "active_ratio": "AR", "transfer_intensity": "TI",
           "avg_transfer_size": "ATS", "holders": "Holders", "avg_value_per_holder": "AVH",
           "hhi_holders": "HHI$_h$", "hhi_active": "HHI$_a$", "hhi_volume": "HHI$_v$"}
    rows = []
    for i, r in enumerate(corr.index):
        vals = [(f"${corr.loc[r, c]:.2f}$" if corr.loc[r, c] < 0 else f"{corr.loc[r, c]:.2f}") if j <= i else ""
                for j, c in enumerate(corr.columns)]
        rows.append(f"{lab[r]} & " + " & ".join(vals) + " \\\\")
    write("table8_correlations.tex", rows)

    # Leave-one-out and perturbation.
    rows = [f"{t} & {int(pert.loc[t, 'main_rank'])} & {int(pert.loc[t, 'p05_rank'])}--{int(pert.loc[t, 'p95_rank'])} & "
            f"{pert.loc[t, 'share_same_rank']:.2f} & {loo.loc[t, 'rho_vs_main']:.2f} & {int(loo.loc[t, 'max_rank_shift'])} \\\\"
            for t in pert.index]
    write("table9_stability.tex", rows)
    print("Wrote", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
