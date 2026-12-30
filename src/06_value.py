"""業務価値: 油温の事前予測で、余裕と警報がどう変わるかを実際の精度から計算する。"""
# 要件: 从电力公司负荷分配决策的角度，说明提前预测油温能带来什么价值，例如能提前多少小时察觉过热风险。只能根据实际得到的精度说，不要夸大。
#   日本語訳: 電力会社の負荷配分の意思決定の観点から、油温を事前に予測できる価値を説明してください（例：過熱リスクを何時間前に察知できるか）。実際に得られた精度に基づき、誇張しないでください。
from importlib import import_module

import numpy as np
import pandas as pd

from common import BLUE, GRAY, ORANGE, RESULTS, load, plt, save
from forecasting import HORIZONS

predictions = import_module("05_evaluate").predictions
MODELS = {"persistence": "persistence", "linear": "線形回帰", "lgb_plan": "LightGBM"}
COLORS = [GRAY, ORANGE, BLUE]
SAFETY = 0.95


def add_upper(test: pd.DataFrame, valid: pd.DataFrame) -> pd.DataFrame:
    """各区間の検証誤差の95%点を予測に足し、上限予測にする。テストの誤差は使わない。

    要件:
        从电力公司负荷分配决策的角度，说明提前预测油温能带来什么价值，例如能提前多少小时察觉过热风险。只能根据实际得到的精度说，不要夸大。
        日本語訳: 電力会社の負荷配分の意思決定の観点から、油温を事前に予測できる価値を説明してください（例：過熱リスクを何時間前に察知できるか）。実際に得られた精度に基づき、誇張しないでください。
    """
    key = ["dataset", "h", "fold"]
    for m in MODELS:
        margin = (valid.actual - valid[m]).groupby([valid[k] for k in key]).quantile(SAFETY).rename("margin")
        test[f"{m}_upper"] = test.now + test[m] + test[key].join(margin, on=key)["margin"]
    return test


def limits() -> pd.DataFrame:
    """仮の管理値: 予測対象時刻の24時間前から過去30日間の OT の95%点。実際の許容温度が不明なため。

    要件:
        从电力公司负荷分配决策的角度，说明提前预测油温能带来什么价值，例如能提前多少小时察觉过热风险。只能根据实际得到的精度说，不要夸大。
        日本語訳: 電力会社の負荷配分の意思決定の観点から、油温を事前に予測できる価値を説明してください（例：過熱リスクを何時間前に察知できるか）。実際に得られた精度に基づき、誇張しないでください。
    """
    ot = {name: load(name)["OT"] for name in ("ETTh1", "ETTh2")}
    return pd.concat({k: v.shift(24).rolling(24 * 30).quantile(0.95) for k, v in ot.items()}, names=["dataset", "target"])


def onsets(over: pd.Series) -> pd.Series:
    """直前12時間に超過がなく、新たに管理値を超えた時刻。

    要件:
        从电力公司负荷分配决策的角度，说明提前预测油温能带来什么价值，例如能提前多少小时察觉过热风险。只能根据实际得到的精度说，不要夸大。
        日本語訳: 電力会社の負荷配分の意思決定の観点から、油温を事前に予測できる価値を説明してください（例：過熱リスクを何時間前に察知できるか）。実際に得られた精度に基づき、誇張しないでください。
    """
    return over & (over.astype(float).shift(1).rolling(12).max() == 0)


def evaluate(p: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """余裕（上限予測 − 実績）の平均、上限に収まった割合、警報の成績。

    「予測の上限が管理値を超えたら警報」とする。発生検知率は、新たな超過のうち h 時間前に警報を出せた割合。

    要件:
        从电力公司负荷分配决策的角度，说明提前预测油温能带来什么价值，例如能提前多少小时察觉过热风险。只能根据实际得到的精度说，不要夸大。
        日本語訳: 電力会社の負荷配分の意思決定の観点から、油温を事前に予測できる価値を説明してください（例：過熱リスクを何時間前に察知できるか）。実際に得られた精度に基づき、誇張しないでください。
    """
    margin, alarm = [], []
    for (name, h), g in p.groupby(["dataset", "h"]):
        actual = g.now + g.actual
        over = actual > g.limit
        full = load(name)["OT"]
        start = onsets(full > limits()[name]).reindex(g.target).to_numpy()
        hot = actual >= actual.groupby(g.target.dt.to_period("M")).transform("quantile", 0.9)
        for m in MODELS:
            upper = g[f"{m}_upper"]
            margin.append({"dataset": name, "h": h, "model": m, "headroom": (upper - actual).mean(),
                           "coverage": (upper >= actual).mean(), "coverage_hot": (upper >= actual)[hot].mean(),
                           "worst_excess": (actual - upper).max()})
            on = upper > g.limit
            alarm.append({"dataset": name, "h": h, "model": m, "hours_over": int(over.sum()),
                          "recall": (on & over).sum() / over.sum(), "precision": (on & over).sum() / on.sum(),
                          "false_hours": int((on & ~over).sum()), "onsets": int(start.sum()),
                          "onset_recall": on[start].mean()})
    return pd.DataFrame(margin), pd.DataFrame(alarm)


def bars(ax, table: pd.DataFrame, name: str, column: str, percent: bool) -> None:
    """3つのモデルを、ホライズンごとの棒グラフで比べる。

    要件:
        从电力公司负荷分配决策的角度，说明提前预测油温能带来什么价值，例如能提前多少小时察觉过热风险。只能根据实际得到的精度说，不要夸大。
        日本語訳: 電力会社の負荷配分の意思決定の観点から、油温を事前に予測できる価値を説明してください（例：過熱リスクを何時間前に察知できるか）。実際に得られた精度に基づき、誇張しないでください。
    """
    for i, (m, label) in enumerate(MODELS.items()):
        v = table[(table.dataset == name) & (table.model == m)].set_index("h")[column][HORIZONS] * (100 if percent else 1)
        b = ax.bar(np.arange(5) + (i - 1) * .3, v, .29, color=COLORS[i], label=label)
        ax.bar_label(b, fmt="%.0f" if percent else "%.1f", fontsize=11, padding=2)
    ax.grid(axis="x", visible=False)
    if percent:
        ax.set(ylim=(0, 112), yticks=range(0, 101, 25))


def plot(margin: pd.DataFrame, alarm: pd.DataFrame) -> None:
    """余裕と、何時間前に超過を察知できるか。

    要件:
        从电力公司负荷分配决策的角度，说明提前预测油温能带来什么价值，例如能提前多少小时察觉过热风险。只能根据实际得到的精度说，不要夸大。
        日本語訳: 電力会社の負荷配分の意思決定の観点から、油温を事前に予測できる価値を説明してください（例：過熱リスクを何時間前に察知できるか）。実際に得られた精度に基づき、誇張しないでください。
    """
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), sharey=True)
    for ax, name in zip(axes, ("ETTh1", "ETTh2")):
        bars(ax, margin, name, "headroom", False)
        ax.set(title=f"{name}: 必要な余裕の平均（℃）", xticks=range(5), xticklabels=[f"{h}時間先" for h in HORIZONS])
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=3)
    save(fig, "value_headroom")

    fig, axes = plt.subplots(2, 2, figsize=(13, 8), sharex=True)
    for row, column, title in zip(axes, ("onset_recall", "precision"), ("発生検知率（%）", "適中率（%）")):
        for ax, name in zip(row, ("ETTh1", "ETTh2")):
            bars(ax, alarm, name, column, True)
            ax.set(title=f"{name}: {title}", xticks=range(5), xticklabels=[f"{h}時間前" for h in HORIZONS])
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=3)
    save(fig, "value_alarm")


def main() -> None:
    """表と図を保存する。

    要件:
        从电力公司负荷分配决策的角度，说明提前预测油温能带来什么价值，例如能提前多少小时察觉过热风险。只能根据实际得到的精度说，不要夸大。
        日本語訳: 電力会社の負荷配分の意思決定の観点から、油温を事前に予測できる価値を説明してください（例：過熱リスクを何時間前に察知できるか）。実際に得られた精度に基づき、誇張しないでください。
    """
    test, valid = (p[p.dataset.str.startswith("ETTh")].copy() for p in (predictions("test"), predictions("valid")))
    test = add_upper(test, valid)
    test["target"] = test.time + pd.to_timedelta(test.h, unit="h")
    test = test.join(limits().rename("limit"), on=["dataset", "target"])
    assert test.limit.notna().all()
    margin, alarm = evaluate(test)
    margin.round(4).to_csv(RESULTS / "value_headroom.csv", index=False)
    alarm.round(4).to_csv(RESULTS / "value_alarm.csv", index=False)
    plot(margin, alarm)
    print(margin.round(3).to_string(), alarm.round(3).to_string(), sep="\n")


if __name__ == "__main__":
    main()
