"""ベースライン: persistence と線形回帰を、4データセット × 5ホライズンで評価する。"""
# 要件: 做两个基线模型，一个是用上一时刻的值预测（persistence），一个是线性回归。用 MAE 和 RMSE 评估。
#   日本語訳: 前時点の値による予測（persistence）と線形回帰の 2 つをベースラインとして作り、MAE と RMSE で評価してください。
import pandas as pd

from common import DATASETS, RESULTS, load
from forecasting import HORIZONS, Linear, Persistence, features, target_change, walk_forward


def main() -> None:
    """予測を results/pred_baselines.csv.gz に保存し、テストの MAE・RMSE を表示する。

    要件:
        做两个基线模型，一个是用上一时刻的值预测（persistence），一个是线性回归。用 MAE 和 RMSE 评估。
        日本語訳: 前時点の値による予測（persistence）と線形回帰の 2 つをベースラインとして作り、MAE と RMSE で評価してください。
    """
    out = []
    for name in DATASETS:
        df = load(name)
        for h in HORIZONS:
            x = features(df, h)
            change = target_change(df, h)
            p = walk_forward(df, h, Persistence(), x).rename(columns={"pred": "persistence"})
            p["linear"] = walk_forward(df, h, Linear(), x)["pred"].to_numpy()
            p.insert(0, "h", h)
            p.insert(0, "dataset", name)
            p["now"], p["actual"] = df["OT"].reindex(p.index), change.reindex(p.index)
            out.append(p)
            err = p.loc[p.part == "test", ["persistence", "linear"]].sub(p.loc[p.part == "test", "actual"], axis=0)
            print(name, h, "MAE", err.abs().mean().round(3).to_dict(), "RMSE",
                  (err**2).mean().pow(.5).round(3).to_dict(), flush=True)
    pd.concat(out).round(4).to_csv(RESULTS / "pred_baselines.csv.gz", index_label="time")


if __name__ == "__main__":
    main()
