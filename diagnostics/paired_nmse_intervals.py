"""Compute signed paired NMSE differences and 95% across-graph t-intervals from released runs."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import t

ROOT = Path(__file__).resolve().parents[1]
K2_PATH = ROOT / "runs" / "k2_aggregate.json"
K4B_PATH = ROOT / "runs" / "k4b_verdict_table.json"
OUT_JSON = ROOT / "runs" / "paired_nmse_intervals.json"


def _paired_stats(ax: np.ndarray, ay: np.ndarray, t_crit: float) -> dict[str, float]:
    d = ax - ay
    n = int(d.size)
    mean_d = float(np.mean(d))
    sd_d = float(np.std(d, ddof=1))
    se_d = sd_d / math.sqrt(n)
    half = t_crit * se_d
    sd_x = float(np.std(ax, ddof=1))
    sd_y = float(np.std(ay, ddof=1))
    return {
        "n_graphs": n,
        "mean_d_X_minus_Y": mean_d,
        "sd_d_ddof1": sd_d,
        "se_d": se_d,
        "ci95_low": mean_d - half,
        "ci95_high": mean_d + half,
        "min_d": float(np.min(d)),
        "max_d": float(np.max(d)),
        "sd_X_plus_SD_Y_ddof1": sd_x + sd_y,
        "triangle_inequality_holds": bool(sd_d <= sd_x + sd_y + 1e-15),
    }


def main() -> None:
    k2 = json.loads(K2_PATH.read_text(encoding="utf-8"))
    k4b = json.loads(K4B_PATH.read_text(encoding="utf-8"))

    cells = {entry["cell"]: entry["methods"] for entry in k2["cells"]}
    t_crit = float(t.ppf(0.975, df=9))

    rows: list[dict[str, object]] = []
    triangle_violations = 0
    for pair in k4b["pairs"]:
        x_name = pair["X"]
        y_name = pair["Y"]
        pair_id = pair["pair_id"]
        for cell_entry in pair["predicates"][0]["cells"]:
            cell_id = cell_entry["cell"]
            ax = np.asarray(cells[cell_id][x_name]["per_graph_nmse"], dtype=float)
            ay = np.asarray(cells[cell_id][y_name]["per_graph_nmse"], dtype=float)
            stats = _paired_stats(ax, ay, t_crit)
            if not stats["triangle_inequality_holds"]:
                triangle_violations += 1
            rows.append(
                {
                    "pair_id": pair_id,
                    "X": x_name,
                    "Y": y_name,
                    "cell": cell_id,
                    "side": cell_entry["side"],
                    **stats,
                }
            )

    by_key = {(r["pair_id"], r["cell"]): r for r in rows}
    s1_cells = ["G1_S1", "G2_S1", "G3_S1"]
    s23_cells = ["G1_S2", "G2_S2", "G3_S2", "G1_S3", "G2_S3", "G3_S3"]

    rand_b3a_s1 = [by_key[("Random__B3a", c)] for c in s1_cells]
    # K4-b orders pairs as B3a__CEM and B3c__CEM, so CEM - B3* negates X - Y.
    b3a_cem_s1 = [by_key[("B3a__CEM", c)] for c in s1_cells]
    cem_minus_b3a_vals = [-float(r["mean_d_X_minus_Y"]) for r in b3a_cem_s1]
    b3c_cem_s1 = [by_key[("B3c__CEM", c)] for c in s1_cells]
    cem_minus_b3c_vals = [-float(r["mean_d_X_minus_Y"]) for r in b3c_cem_s1]

    s23_rows = [r for r in rows if r["cell"] in s23_cells]
    max_s23_row = max(s23_rows, key=lambda r: abs(float(r["mean_d_X_minus_Y"])))
    deg_b3c_g3_s2 = by_key[("Degree__B3c", "G3_S2")]
    rand_cem_s23 = [by_key[("Random__CEM", c)] for c in s23_cells]

    # Branch 2 (15% edge rewiring) per-cell separations under both ddof_0 and ddof_1
    rho15_persisting: list[dict[str, object]] = []
    rho15_persisting_ddof1: list[dict[str, object]] = []
    for pair in k4b["pairs"]:
        b2_cells = pair["predicates"][1]["cells"]
        passed_d0 = [
            c["cell"]
            for c in b2_cells
            if c["wording"]["versions"]["ddof_0"]["obviously_better"]
        ]
        if passed_d0:
            g3_ratio_d0 = float(
                pair["predicates"][1]["a13_boundary"]["versions"]["ddof_0"]["p_margin_min"]
            )
            rho15_persisting.append(
                {
                    "pair_id": pair["pair_id"],
                    "passed_cells": passed_d0,
                    "g3_s1_rho15_margin_ratio_ddof0": g3_ratio_d0,
                }
            )
        passed_d1 = [
            c["cell"]
            for c in b2_cells
            if c["wording"]["versions"]["ddof_1"]["obviously_better"]
        ]
        if passed_d1:
            g3_ratio_d1 = float(
                pair["predicates"][1]["a13_boundary"]["versions"]["ddof_1"]["p_margin_min"]
            )
            rho15_persisting_ddof1.append(
                {
                    "pair_id": pair["pair_id"],
                    "passed_cells": passed_d1,
                    "g3_s1_rho15_margin_ratio_ddof1": g3_ratio_d1,
                }
            )

    rand_cem_min_ci = min(float(r["ci95_low"]) for r in rand_cem_s23)
    rand_cem_max_ci = max(float(r["ci95_high"]) for r in rand_cem_s23)
    ddof0_g12_pairs = [
        p for p in rho15_persisting if p["passed_cells"] == ["G1_S1_rho15", "G2_S1_rho15"]
    ]
    ddof1_g12_pairs = [
        p for p in rho15_persisting_ddof1 if p["passed_cells"] == ["G1_S1_rho15", "G2_S1_rho15"]
    ]

    payload = {
        "source_k2": "runs/k2_aggregate.json",
        "source_k4b": "runs/k4b_verdict_table.json",
        "t_critical_df9_95": t_crit,
        "row_count": len(rows),
        "triangle_inequality_violations": triangle_violations,
        "summary": {
            "random_minus_b3a_s1_min_mean": min(float(r["mean_d_X_minus_Y"]) for r in rand_b3a_s1),
            "random_minus_b3a_s1_max_mean": max(float(r["mean_d_X_minus_Y"]) for r in rand_b3a_s1),
            "random_minus_b3a_s1_min_ci95_low": min(float(r["ci95_low"]) for r in rand_b3a_s1),
            "cem_minus_b3a_s1_min_mean": min(cem_minus_b3a_vals),
            "cem_minus_b3a_s1_max_mean": max(cem_minus_b3a_vals),
            "cem_minus_b3c_s1_min_mean": min(cem_minus_b3c_vals),
            "cem_minus_b3c_s1_max_mean": max(cem_minus_b3c_vals),
            "s23_max_abs_mean_d": abs(float(max_s23_row["mean_d_X_minus_Y"])),
            "s23_max_abs_pair": max_s23_row["pair_id"],
            "s23_max_abs_cell": max_s23_row["cell"],
            "degree_minus_b3c_g3_s2_mean": float(deg_b3c_g3_s2["mean_d_X_minus_Y"]),
            "degree_minus_b3c_g3_s2_ci95_low": float(deg_b3c_g3_s2["ci95_low"]),
            "degree_minus_b3c_g3_s2_ci95_high": float(deg_b3c_g3_s2["ci95_high"]),
            "random_minus_cem_s23_min_ci95_low": rand_cem_min_ci,
            "random_minus_cem_s23_max_ci95_high": rand_cem_max_ci,
            "random_minus_cem_s23_max_abs_ci95_bound": max(abs(rand_cem_min_ci), abs(rand_cem_max_ci)),
            "rho15_persisting_pair_count": len(ddof0_g12_pairs),
            "rho15_persisting_pairs": rho15_persisting,
            "rho15_persisting_ddof1_g1_g2_pair_count": len(ddof1_g12_pairs),
            "rho15_persisting_ddof1_pairs": rho15_persisting_ddof1,
        },
        "rows": rows,
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")

    supp_path = ROOT / "supp" / "effect_sizes_z.md"
    if supp_path.exists():
        text = supp_path.read_text(encoding="utf-8")
        marker = "\n## 5. "
        if marker in text:
            text = text.split(marker, 1)[0]
        table_lines = [
            "",
            "## 5. 有符号配对 NMSE 差与跨图 95% t 区间 (n = 10, D0, k/N = 10%)",
            "",
            "- 来源：`runs/paired_nmse_intervals.json`（由 `diagnostics/paired_nmse_intervals.py` 从 `runs/k2_aggregate.json` 与 `runs/k4b_verdict_table.json` 计算）。",
            f"- 三角不等式核验：保留既有 3σ 门槛（`ddof0`/`ddof1`），全部 {len(rows)} 个方法对 × cell 均满足 `s_d <= SD_X + SD_Y`（违例 = {triangle_violations}；双侧 95% t 区间 `df = 9`，`t_{{0.975,9}} = {t_crit:.6f}`）。",
            f"- 结构漂移 `rho = 15%`：`G1_S1` 与 `G2_S1` 上共有 {len(ddof0_g12_pairs)} 对在 `ddof0` 下保持分离（`ddof1` 下为 {len(ddof1_g12_pairs)} 对，其中 `Random__B3a` 与 `Random__B3c` 仅在 `G1_S1` 通过），`G3_S1` 全对均未达阈值（前 4 对 `ddof0` 裕度比 `[0.916, 0.995]`，全 9 对范围 `[0.225, 0.995]`，`ddof1` 最大 `0.944`）。",
            "",
            "| Pair (X__Y) | Cell | Side | mean_d (X−Y) | s_d (ddof1) | 95% CI Low | 95% CI High | min_d | max_d |",
            "|---|---|---|---:|---:|---:|---:|---:|---:|",
        ]
        for r in rows:
            table_lines.append(
                f"| `{r['pair_id']}` | `{r['cell']}` | `{r['side']}` | {r['mean_d_X_minus_Y']:+.6f} | {r['sd_d_ddof1']:.6f} | {r['ci95_low']:+.6f} | {r['ci95_high']:+.6f} | {r['min_d']:+.6f} | {r['max_d']:+.6f} |"
            )
        supp_path.write_text(
            text.rstrip() + "\n" + "\n".join(table_lines) + "\n",
            encoding="utf-8",
            newline="\n",
        )


if __name__ == "__main__":
    main()
