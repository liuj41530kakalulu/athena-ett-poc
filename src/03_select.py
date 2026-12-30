"""主モデルの設計を、検証データだけで比較して決める（6時間先、ETTh1・ETTh2）。"""
# 要件: 用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
#   日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
import pandas as pd

from common import RESULTS, load
from forecasting import LightGBM, features, target_change, walk_forward

H = 6


def main() -> None:
    """設計を1つずつ変えた検証 MAE を results/model_selection.csv に保存する。

    要件:
        用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
        日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
    """
    rows = {}
    for name in ("ETTh1", "ETTh2"):
        df = load(name)
        x, y = features(df, H), target_change(df, H)
        level = x.copy()
        level[[c for c in x if c.startswith("ot_")]] = x.filter(like="ot_").add(x["ot"], axis=0)
        cases = {
            "採用: 変化量を予測、L1損失、葉31": (x, y, {}),
            "OT の値そのものを予測": (level, y + df["OT"], {}),
            "L2損失": (x, y, {"objective": "l2"}),
            "葉15": (x, y, {"num_leaves": 15}),
            "葉63": (x, y, {"num_leaves": 63}),
            "曜日・月を除く": (x.drop(columns=["dayofweek", "month", "month_sin", "month_cos"]), y, {}),
        }
        for label, (xx, yy, override) in cases.items():
            p = walk_forward(df, H, LightGBM(**override), xx, y=yy)
            p = p[p.part == "valid"]
            rows.setdefault(label, {})[name] = (p["pred"] - yy.reindex(p.index)).abs().mean()
            print(name, label, round(rows[label][name], 3), flush=True)
    pd.DataFrame(rows).T.round(4).to_csv(RESULTS / "model_selection.csv", index_label="design")


if __name__ == "__main__":
    main()
