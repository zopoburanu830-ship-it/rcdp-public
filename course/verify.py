"""核对论文式 (1)–(4) 的更新时间及图 2(e)、2(f) 的 CSV。仅使用可信本地数据。"""
from __future__ import annotations
import argparse
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
METHODS = ["RCDP-UCB (Ours)", "RCDB+PS", "ColSTIM+PS", "MaxInP+PS", "MaxPairUCB+PS"]


def check_update():
    import numpy as np
    sys.path.insert(0, str(HERE.parent))
    from contextual_dueling_bandit import DuelingGLMLearner
    # 人工设置 α=0.2 以隔离式 (4)，不改变正式实验的超参数。
    model = DuelingGLMLearner(1, 1, kappa=.25)
    model.weight_alpha = .2
    x = np.array([[.3], [0.]])
    ya, yb = np.array([.4]), np.array([0.])
    z, w = model.record_observed_features(x, 0, 1, ya, yb)
    expected = np.array([[1.009, .012], [.012, 1.016]])
    np.testing.assert_allclose(z, [.3, .4])
    np.testing.assert_allclose(w, .4)
    np.testing.assert_allclose(model.V, expected)
    np.testing.assert_allclose(model.V_inv @ model.V, np.eye(2), atol=1e-12)
    np.testing.assert_allclose(model.W, np.eye(2))
    np.testing.assert_allclose(model.theta_hat, np.zeros(2))
    model.current_delta_z = z
    model.update(x, 0, 1, 1, ya, yb, w)
    np.testing.assert_allclose(model.W, expected)
    theta = model.theta_hat
    grad = theta + w * (1/(1+np.exp(-z@theta))-1) * z
    if np.linalg.norm(grad) >= 1e-7:
        raise AssertionError("加权极大似然梯度未收敛")
    print(f"PASS  omega={w:.3f}  V[0,0]=1.009  W[0,0]=1.000 -> 1.009  |grad|={np.linalg.norm(grad):.2e}")


def check_csv(path, horizon=2000, runs=10):
    paths = {m: [[] for _ in range(runs)] for m in METHODS}
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            i, t, x = int(row["run"]), int(row["round"]), float(row["regret"])
            if not 0 <= i < runs:
                raise ValueError("非法重复编号")
            seq = paths[row["method"]][i]
            if t != len(seq)+1 or not math.isfinite(x) or x < (seq[-1] if seq else 0)-1e-9:
                raise ValueError(f"{path.name} 有缺失、重复或无效的累计遗憾")
            seq.append(x)
    if any(len(s) != horizon for group in paths.values() for s in group):
        raise ValueError("轨迹长度与预期不符")
    stats = {}
    for m, group in paths.items():
        x = [s[-1] for s in group]
        stats[m] = dict(mean=statistics.mean(x), sd=statistics.stdev(x), finals=x,
                        curve=[statistics.mean(s[t-1] for s in group) for t in range(1,horizon+1)])
    return stats


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--strategic", type=Path, default=HERE/"data/fig2e.csv.gz")
    cli.add_argument("--stochastic", type=Path, default=HERE/"data/fig2f.csv.gz")
    args = cli.parse_args()
    check_update()
    for key, path in (("fig2e", args.strategic), ("fig2f", args.stochastic)):
        if path.resolve() == (HERE/f"data/{key}.csv.gz").resolve():
            info = json.loads((HERE/f"data/{key}.json").read_text(encoding="utf8"))
            digest = hashlib.sha256(gzip.decompress(path.read_bytes())).hexdigest()
            if digest != info["csv_sha256"] or info["exit_code"] != 0:
                raise ValueError(f"{key}: 校验和或运行状态不符")
            print(f"PASS  {key} CSV sha256 {digest[:16]}...  original exit code 0")
    res = [check_csv(p) for p in (args.strategic, args.stochastic)]
    print("PASS  2 settings x 5 methods x 10 runs x 2,000 rounds = 200,000 rows")
    print("PASS  complete trajectories, finite and nondecreasing cumulative regret")
    print(f"{'Method':<19}{'Strategic (mean +/- SD)':>26}{'Stochastic (mean +/- SD)':>29}")
    for m in METHODS:
        pairs = [f"{x[m]['mean']:,.2f} +/- {x[m]['sd']:,.2f}" for x in res]
        print(f"{m:<19}{pairs[0]:>26}{pairs[1]:>29}")
    for label, x in zip(["Strategic", "Stochastic"], res):
        best = min(METHODS[1:], key=lambda m: x[m]["mean"])
        gain = 100*(1-x[METHODS[0]]["mean"]/x[best]["mean"])
        wins = sum(a < b for a, b in zip(x[METHODS[0]]["finals"], x[best]["finals"]))
        print(f"{label}: vs {best}, relative decrease {gain:.2f}%, lower in {wins}/10 runs")


if __name__ == "__main__":
    main()
