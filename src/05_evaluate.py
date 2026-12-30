"""評価: データセット別・ホライズン別の精度比較と、誤差が大きい時間帯の分析。"""
# 要件: 按数据集（h1/h2/m1/m2）和预测时长分别比较基线和主模型的精度，整理成表格和图。再看误差大的时段有什么特征。
#   日本語訳: データセット別（h1/h2/m1/m2）・予測ホライズン別に、ベースラインと本モデルの精度を表と図で比較してください。誤差が大きい時間帯の特徴も分析してください。
import numpy as np
import pandas as pd

from common import BLUE, DATASETS, GRAY, ORANGE, RESULTS, UNIT_COLOR, plt, save
from forecasting import HORIZONS

MODELS = {"persistence": "persistence", "linear": "線形回帰", "lgb_no_plan": "LightGBM（計画値なし）",
          "lgb_plan": "LightGBM（計画値あり）"}
COLORS = [GRAY, ORANGE, "#8FB4DB", BLUE]


def predictions(part: str = "test") -> pd.DataFrame:
    """ベースラインと LightGBM の予測を1つの表にまとめる。

    要件:
        按数据集（h1/h2/m1/m2）和预测时长分别比较基线和主模型的精度，整理成表格和图。再看误差大的时段有什么特征。
        日本語訳: データセット別（h1/h2/m1/m2）・予測ホライズン別に、ベースラインと本モデルの精度を表と図で比較してください。誤差が大きい時間帯の特徴も分析してください。
    """
    a = pd.read_csv(RESULTS / "pred_baselines.csv.gz", parse_dates=["time"])
    b = pd.read_csv(RESULTS / "pred_lightgbm.csv.gz", parse_dates=["time"])
    p = a.merge(b, on=["time", "dataset", "h", "fold", "part"], how="outer", validate="one_to_one")
    assert p[["actual", *MODELS]].notna().all().all()
    return p[p.part == part].reset_index(drop=True)


def accuracy(p: pd.DataFrame) -> pd.DataFrame:
    """MAE と RMSE。

    要件:
        按数据集（h1/h2/m1/m2）和预测时长分别比较基线和主模型的精度，整理成表格和图。再看误差大的时段有什么特征。
        日本語訳: データセット別（h1/h2/m1/m2）・予測ホライズン別に、ベースラインと本モデルの精度を表と図で比較してください。誤差が大きい時間帯の特徴も分析してください。
    """
    rows = []
    for (name, h), g in p.groupby(["dataset", "h"]):
        for m in [*MODELS, "plan_err1", "plan_err5"]:
            e = g[m] - g["actual"]
            rows.append({"dataset": name, "h": h, "model": m, "n": len(g), "mae": e.abs().mean(),
                         "rmse": np.sqrt((e**2).mean())})
    return pd.DataFrame(rows)


def error_by_condition(p: pd.DataFrame) -> pd.DataFrame:
    """予測対象の時刻・月・油温の高さごとの MAE（主モデル）。

    要件:
        按数据集（h1/h2/m1/m2）和预测时长分别比较基线和主模型的精度，整理成表格和图。再看误差大的时段有什么特征。
        日本語訳: データセット別（h1/h2/m1/m2）・予測ホライズン別に、ベースラインと本モデルの精度を表と図で比較してください。誤差が大きい時間帯の特徴も分析してください。
    """
    t = p.time + pd.to_timedelta(p.h, unit="h")
    ot = p.now + p.actual
    level = ot.groupby([p.dataset, p.h, t.dt.to_period("M")]).rank(pct=True)
    p = p.assign(hour=t.dt.hour, month=t.dt.month, level=np.ceil(level * 5).astype(int),
                 error=(p.lgb_plan - p.actual).abs(), bias=p.lgb_plan - p.actual)
    parts = [p.groupby(["dataset", "h", by])[["error", "bias"]].mean().rename_axis(["dataset", "h", "value"])
             .reset_index().assign(by=by) for by in ("hour", "month", "level")]
    return pd.concat(parts)[["dataset", "h", "by", "value", "error", "bias"]]


def plot_accuracy(acc: pd.DataFrame) -> None:
    """データセット × ホライズンの MAE・RMSE。

    要件:
        按数据集（h1/h2/m1/m2）和预测时长分别比较基线和主模型的精度，整理成表格和图。再看误差大的时段有什么特征。
        日本語訳: データセット別（h1/h2/m1/m2）・予測ホライズン別に、ベースラインと本モデルの精度を表と図で比較してください。誤差が大きい時間帯の特徴も分析してください。
    """
    fig, axes = plt.subplots(2, 4, figsize=(20, 7.2), sharex=True)
    for row, metric in zip(axes, ("mae", "rmse")):
        for ax, name in zip(row, DATASETS):
            for i, (m, label) in enumerate(MODELS.items()):
                v = acc[(acc.dataset == name) & (acc.model == m)].set_index("h")[metric]
                ax.bar(np.arange(5) + (i - 1.5) * .2, v[HORIZONS], .19, color=COLORS[i], label=label)
            ax.set(title=f"{name}  {metric.upper()}（℃）", xticks=range(5),
                   xticklabels=[f"{h}時間先" for h in HORIZONS])
            ax.grid(axis="x", visible=False)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside upper center", ncols=4)
    save(fig, "accuracy_by_dataset")


def plot_error(cond: pd.DataFrame) -> None:
    """6時間先の誤差を、時刻・月・油温の高さごとに示す。

    要件:
        按数据集（h1/h2/m1/m2）和预测时长分别比较基线和主模型的精度，整理成表格和图。再看误差大的时段有什么特征。
        日本語訳: データセット別（h1/h2/m1/m2）・予測ホライズン別に、ベースラインと本モデルの精度を表と図で比較してください。誤差が大きい時間帯の特徴も分析してください。
    """
    fig, axes = plt.subplots(1, 3, figsize=(18, 4.8))
    titles = {"hour": "予測対象の時刻", "month": "月", "level": "同じ月の中での油温の高さ（5 = 上位20%）"}
    for ax, (by, title) in zip(axes, titles.items()):
        for name in DATASETS:
            g = cond[(cond.dataset == name) & (cond.h == 6) & (cond.by == by)]
            ax.plot(g["value"], g["error"], color=UNIT_COLOR[name], lw=2.5, ls="--" if "m" in name else "-", label=name)
        ax.set(title=f"{title}別の MAE（℃）", ylim=(0, None))
    axes[0].set_xticks(range(0, 24, 3))
    axes[1].set_xticks(range(1, 13))
    axes[2].set_xticks(range(1, 6))
    axes[0].legend()
    save(fig, "error_by_condition")


def plot_plan(acc: pd.DataFrame) -> None:
    """負荷計画値を加えたときの MAE の改善率。

    要件:
        用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
        日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
    """
    t = acc.pivot(index="h", columns=["dataset", "model"], values="mae")
    fig, ax = plt.subplots(figsize=(10, 5))
    for i, name in enumerate(DATASETS):
        gain = (1 - t[(name, "lgb_plan")] / t[(name, "lgb_no_plan")]) * 100
        b = ax.bar(np.arange(5) + (i - 1.5) * .2, gain, .19, color=UNIT_COLOR[name], label=name)
        ax.bar_label(b, fmt="%.1f", fontsize=10, padding=2)
    ax.axhline(0, color=GRAY, lw=1)
    ax.set(title="負荷計画値による MAE の改善率（%）", xticks=range(5), xticklabels=[f"{h}時間先" for h in HORIZONS],
           ylim=(-3, 8))
    ax.grid(axis="x", visible=False)
    ax.legend(ncols=2, loc="upper left")
    save(fig, "plan_effect")


def main() -> None:
    """表と図を保存する。

    要件:
        按数据集（h1/h2/m1/m2）和预测时长分别比较基线和主模型的精度，整理成表格和图。再看误差大的时段有什么特征。
        日本語訳: データセット別（h1/h2/m1/m2）・予測ホライズン別に、ベースラインと本モデルの精度を表と図で比較してください。誤差が大きい時間帯の特徴も分析してください。
    """
    p = predictions()
    acc, cond = accuracy(p), error_by_condition(p)
    acc.round(4).to_csv(RESULTS / "accuracy.csv", index=False)
    cond.round(4).to_csv(RESULTS / "error_by_condition.csv", index=False)
    plot_accuracy(acc)
    plot_error(cond)
    plot_plan(acc)
    print(acc.pivot(index=["dataset", "h"], columns="model", values="mae").round(3))
    print(acc.pivot(index=["dataset", "h"], columns="model", values="rmse").round(3))


if __name__ == "__main__":
    main()
