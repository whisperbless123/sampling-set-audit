"""Measure single-instance closed-form selection/eigensolve times alongside logged CEM/DQN runtimes."""

from __future__ import annotations

import os

for _var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[_var] = "1"

import json
import socket
import sys
import time
from collections import defaultdict
from pathlib import Path

import networkx as nx
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import evalcore
from src.graphs import generate_graph
from src.methods.b3a import select as b3a_select
from src.methods.b3b import select as b3b_select
from src.methods.b3c import select as b3c_select
from src.signals import laplacian_eigh

OUT_JSON = ROOT / "runs" / "single_instance_timing.json"


def main() -> None:
    n, k, r, mu = 100, 10, 10, 0.01

    # Warm-up on seed 0
    g0 = generate_graph("G1", n, 0)
    ev0, bas0 = laplacian_eigh(g0)
    l0 = nx.laplacian_matrix(g0, nodelist=range(n)).toarray().astype(float)
    s20 = float(np.mean(1.0 / (ev0 + 1e-2)) / 100.0)
    sel0 = b3a_select(bas0, r, k)
    _ = b3b_select(l0, mu, k)
    _ = b3c_select(l0, mu, s20, k)
    _ = evalcore.score_test_set(
        sel0, {"graph_sel": g0, "signal_family": "S1", "mu": mu, "snr_db": 20.0}, [10_000_000 + i for i in range(20)]
    )

    t_eigh: list[float] = []
    t_b3a_sel: list[float] = []
    t_b3b_sel: list[float] = []
    t_b3c_sel: list[float] = []
    t_b3a_test_live: list[float] = []
    t_b3b_test_live: list[float] = []
    t_b3c_test_live: list[float] = []

    for seed in range(10):
        graph = generate_graph("G1", n, seed)
        t0 = time.perf_counter()
        eigenvalues, basis = laplacian_eigh(graph)
        t_eigh.append(time.perf_counter() - t0)

        laplacian = nx.laplacian_matrix(graph, nodelist=range(n)).toarray().astype(float)
        sigma2 = float(np.mean(1.0 / (eigenvalues + 1e-2)) / 100.0)

        t0 = time.perf_counter()
        sel_a = b3a_select(basis, r, k)
        t_b3a_sel.append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        sel_b = b3b_select(laplacian, mu, k)
        t_b3b_sel.append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        sel_c = b3c_select(laplacian, mu, sigma2, k)
        t_b3c_sel.append(time.perf_counter() - t0)

        ctx = {"graph_sel": graph, "signal_family": "S1", "mu": mu, "snr_db": 20.0}
        seeds = [10_000_000 + seed * 10_000 + i for i in range(200)]

        t0 = time.perf_counter()
        _ = evalcore.score_test_set(sel_a, ctx, seeds)
        t_b3a_test_live.append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        _ = evalcore.score_test_set(sel_b, ctx, seeds)
        t_b3b_test_live.append(time.perf_counter() - t0)

        t0 = time.perf_counter()
        _ = evalcore.score_test_set(sel_c, ctx, seeds)
        t_b3c_test_live.append(time.perf_counter() - t0)

    # Read logged 200-signal test scoring times from runs/d0_G1_S1_k10_N100.jsonl
    logged_test: dict[str, list[float]] = defaultdict(list)
    with (ROOT / "runs" / "d0_G1_S1_k10_N100.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            logged_test[row["method"]].append(float(row["elapsed_seconds"]))

    cem_rows = [
        json.loads(line)
        for line in (ROOT / "runs" / "sealed" / "cem_d0_G1_S1_k10_N100.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    dqn_rows = [
        json.loads(line)
        for line in (ROOT / "runs" / "sealed" / "dqn_d0_G1_S1_k10_N100.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    dqn_train = [
        row["timing_components"]["forward_seconds"]
        + row["timing_components"]["backward_seconds"]
        + row["timing_components"]["replay_sample_seconds"]
        + row["timing_components"]["replay_write_seconds"]
        + row["timing_components"]["target_sync_seconds"]
        for row in dqn_rows
    ]

    eigh_med = float(np.median(t_eigh))
    b3a_sel_med = float(np.median(t_b3a_sel))
    b3b_sel_med = float(np.median(t_b3b_sel))
    b3c_sel_med = float(np.median(t_b3c_sel))
    b3a_live_test_med = float(np.median(t_b3a_test_live))
    b3b_live_test_med = float(np.median(t_b3b_test_live))
    b3c_live_test_med = float(np.median(t_b3c_test_live))
    b3a_live_e2e = [e + s + t for e, s, t in zip(t_eigh, t_b3a_sel, t_b3a_test_live)]
    b3b_live_e2e = [s + t for s, t in zip(t_b3b_sel, t_b3b_test_live)]
    b3c_live_e2e = [e + s + t for e, s, t in zip(t_eigh, t_b3c_sel, t_b3c_test_live)]
    b3a_test_logged = float(np.median(logged_test["B3a"]))
    b3b_test_logged = float(np.median(logged_test["B3b"]))
    b3c_test_logged = float(np.median(logged_test["B3c"]))

    payload = {
        "cell": "G1_S1",
        "n": n,
        "k": k,
        "n_graphs_live": 10,
        "threads": {"OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"},
        "hostname": socket.gethostname(),
        "laplacian_eigh_median_seconds": eigh_med,
        "laplacian_eigh_median_ms": eigh_med * 1000.0,
        "methods": {
            "B3a": {
                "uses_shared_laplacian_eigh": True,
                "selection_only_median_seconds": b3a_sel_med,
                "eigh_plus_selection_median_seconds": eigh_med + b3a_sel_med,
                "live_test_200_median_seconds": b3a_live_test_med,
                "live_test_200_median_ms": b3a_live_test_med * 1000.0,
                "end_to_end_median_seconds": float(np.median(b3a_live_e2e)),
                "logged_test_200_median_seconds": b3a_test_logged,
            },
            "B3b": {
                "uses_shared_laplacian_eigh": False,
                "note": "Runs internal eigvalsh inside greedy candidate loop; no shared laplacian_eigh added.",
                "selection_only_median_seconds": b3b_sel_med,
                "live_test_200_median_seconds": b3b_live_test_med,
                "live_test_200_median_ms": b3b_live_test_med * 1000.0,
                "end_to_end_median_seconds": float(np.median(b3b_live_e2e)),
                "logged_test_200_median_seconds": b3b_test_logged,
            },
            "B3c": {
                "uses_shared_laplacian_eigh": True,
                "selection_only_median_seconds": b3c_sel_med,
                "eigh_plus_selection_median_seconds": eigh_med + b3c_sel_med,
                "live_test_200_median_seconds": b3c_live_test_med,
                "live_test_200_median_ms": b3c_live_test_med * 1000.0,
                "end_to_end_median_seconds": float(np.median(b3c_live_e2e)),
                "logged_test_200_median_seconds": b3c_test_logged,
            },
            "CEM": {
                "budget_evals": 2000,
                "runs": len(cem_rows),
                "source": "logged D0 runs/sealed/cem_d0_G1_S1_k10_N100.jsonl (includes test scoring)",
                "end_to_end_median_seconds": float(np.median([r["elapsed_seconds"] for r in cem_rows])),
            },
            "DQN": {
                "budget_evals": 2000,
                "runs": len(dqn_rows),
                "source": "logged D0 runs/sealed/dqn_d0_G1_S1_k10_N100.jsonl (wall_seconds excludes initial laplacian_eigh)",
                "cpu_training_component_median_seconds": float(np.median(dqn_train)),
                "end_to_end_median_seconds": float(np.median([r["wall_seconds"] for r in dqn_rows])),
            },
        },
    }
    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
