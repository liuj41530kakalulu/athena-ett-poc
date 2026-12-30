"""限界の確認: 負荷計画を変えたときの応答と、油温の水準のずれを数値で示す。"""
# 要件: 整理这次方法的局限，比如数据期间、只覆盖一台变压器、外部气温缺失等，并提出今后的改进方案。
#   日本語訳: 今回の手法の限界（データ期間、変圧器 1 台のみ、外気温の欠如など）と、今後の改善案を整理してください。
from importlib import import_module

import pandas as pd

from common import RESULTS, load

predictions = import_module("05_evaluate").predictions


def main() -> None:
    """負荷を20%増やす計画に変えたときの予測の変化と、同じ月の年ごとの差を保存する。

    要件:
        整理这次方法的局限，比如数据期间、只覆盖一台变压器、外部气温缺失等，并提出今后的改进方案。
        日本語訳: 今回の手法の限界（データ期間、変圧器 1 台のみ、外気温の欠如など）と、今後の改善案を整理してください。
    """
    p = predictions()
    p["change"] = p.plan_up20 - p.lgb_plan
    response = p.groupby(["dataset", "h"])["change"].agg(mean="mean", share_down=lambda s: (s < 0).mean())
    response.round(4).to_csv(RESULTS / "limit_load_response.csv")
    rows = []
    for name in ("ETTh1", "ETTh2"):
        df = load(name)
        month = df.resample("MS").mean()
        for m in (1, 7):
            v = month[month.index.month == m]
            rows.append({"dataset": name, "month": m, "OT_first": v.OT.iloc[0], "OT_second": v.OT.iloc[1],
                         "HUFL_first": v.HUFL.iloc[0], "HUFL_second": v.HUFL.iloc[1]})
    drift = pd.DataFrame(rows).round(2)
    drift.to_csv(RESULTS / "limit_level_shift.csv", index=False)
    print(response.round(3), drift, sep="\n")


if __name__ == "__main__":
    main()
