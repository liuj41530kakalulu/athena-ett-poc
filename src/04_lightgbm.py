"""主モデル: LightGBM を、負荷計画値あり／なしの両方で学習・予測する（約10分）。"""
# 要件: 用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
#   日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
import numpy as np
import pandas as pd

from common import DATASETS, LOADS, RESULTS, load
from forecasting import HORIZONS, LightGBM, features, walk_forward


def changed_plans(df: pd.DataFrame, h: int) -> dict:
    """計画値が ±1%・±5% ずれた場合と、負荷を 20% 増やす計画に変えた場合の特徴量。

    要件:
        用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
        日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
    """
    rng, out = np.random.default_rng(0), {}
    for name, factor in (("plan_err1", 0.01), ("plan_err5", 0.05)):
        plan = df.copy()
        plan[LOADS] *= 1 + rng.uniform(-factor, factor, (len(df), len(LOADS)))
        out[name] = features(df, h, plan=plan)
    more = df.copy()
    more[LOADS] *= 1.2
    out["plan_up20"] = features(df, h, plan=more)
    return out


def main() -> None:
    """予測を results/pred_lightgbm.csv.gz に、特徴量の重要度を results/importance.csv に保存する。

    要件:
        用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
        日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
    """
    out, importance = [], {}
    for name in DATASETS:
        df = load(name)
        for h in HORIZONS:
            model = LightGBM()
            x = features(df, h)
            p = walk_forward(df, h, model, x, changed_plans(df, h)).rename(columns={"pred": "lgb_plan"})
            gain = pd.Series(model.model.feature_importance("gain"), x.columns)
            importance[f"{name}_{h}h"] = gain / gain.sum()
            p["lgb_no_plan"] = walk_forward(df, h, LightGBM(), features(df, h, use_plan=False)).pred.to_numpy()
            p.insert(0, "h", h)
            p.insert(0, "dataset", name)
            out.append(p)
            print(name, h, "本数", model.rounds, flush=True)
    pd.concat(out).round(4).to_csv(RESULTS / "pred_lightgbm.csv.gz", index_label="time")
    pd.DataFrame(importance).round(4).to_csv(RESULTS / "importance.csv", index_label="feature")


if __name__ == "__main__":
    main()
