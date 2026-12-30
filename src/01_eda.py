"""EDA: 4データセットの分布・欠損・相関・季節性・日周期を確認する。"""
# 要件: 对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
#   日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
import matplotlib.dates as matplotlib_dates
import numpy as np
import pandas as pd

from common import (BLUE, DATASETS, GRAY, LOADS, ORANGE, RED, RESULTS, TARGET, UNIT_COLOR, frozen_days, load, plt,
                    rows_per_hour, save)

COLUMNS = [*LOADS, TARGET]


def quality(data: dict) -> pd.DataFrame:
    """行数、時刻の抜け、欠損、終日固定の日、同じ値が続いた最長時間を集計する。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    rows = []
    for name, df in data.items():
        for c in COLUMNS:
            run = df[c].groupby((df[c] != df[c].shift()).cumsum()).transform("size")
            longest = run.idxmax()
            rows.append({"dataset": name, "column": c, "rows": len(df), "missing": int(df[c].isna().sum()),
                         "irregular_steps": int((df.index.to_series().diff().dropna().nunique() - 1)),
                         "frozen_days": len(frozen_days(df)), "longest_constant_hours": run.max() / rows_per_hour(df),
                         "longest_constant_from": str(longest), "longest_constant_value": df.loc[longest, c],
                         "min": df[c].min(), "mean": df[c].mean(), "median": df[c].median(), "max": df[c].max(),
                         "std": df[c].std()})
    return pd.DataFrame(rows).round(3)


def plot_distribution(data: dict) -> None:
    """各列のヒストグラム。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    fig, axes = plt.subplots(4, 7, figsize=(20, 10))
    for row, (name, df) in zip(axes, data.items()):
        for ax, c in zip(row, COLUMNS):
            ax.hist(df[c], bins=50, color=RED if c == TARGET else BLUE)
            ax.set_title(f"{name}  {c}", fontsize=12)
            ax.set_yticks([])
    save(fig, "eda_distribution")


def plot_correlation(data: dict) -> pd.DataFrame:
    """OT と各負荷の相関。元の値と、7日移動平均を引いた値の両方で計算する。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    out = {}
    for name, df in data.items():
        short = df - df.rolling(168 * rows_per_hour(df), center=True).mean()
        out[(name, "raw")] = df[LOADS].corrwith(df[TARGET])
        out[(name, "detrended")] = short[LOADS].corrwith(short[TARGET])
    table = pd.DataFrame(out).T
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.6), sharey=True)
    for ax, kind, title in zip(axes, ("raw", "detrended"), ("元の値", "7日移動平均との差（短期の動き）")):
        for i, name in enumerate(("ETTh1", "ETTh2")):
            v = table.loc[(name, kind)]
            bars = ax.bar(np.arange(6) + (i - .5) * .38, v, .36, color=UNIT_COLOR[name], label=name)
            ax.bar_label(bars, fmt="%.2f", fontsize=10, padding=2)
        ax.set(title=title, ylim=(-1, 1), xticks=range(6), xticklabels=LOADS)
        ax.axhline(0, color=GRAY, lw=1)
    axes[0].set_ylabel("OT との相関係数")
    axes[0].legend(loc="upper right")
    save(fig, "eda_correlation")
    return table.round(3)


def plot_seasonality(data: dict) -> None:
    """月平均の推移、時刻別・曜日別の平均。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.6), width_ratios=(1.5, 1, 1))
    for name in ("ETTh1", "ETTh2"):
        ot = data[name][TARGET]
        month = ot.resample("MS").mean()
        axes[0].plot(month.index, month, color=UNIT_COLOR[name], lw=2.5, marker="o", ms=4, label=name)
        axes[1].plot(ot.groupby(ot.index.hour).mean(), color=UNIT_COLOR[name], lw=2.5)
        axes[2].plot(ot.groupby(ot.index.dayofweek).mean(), color=UNIT_COLOR[name], lw=2.5, marker="o", ms=4)
    axes[0].set(title="月平均の OT（℃）", ylim=(0, None))
    axes[1].set(title="時刻別の平均（℃）", xticks=range(0, 24, 6), xlabel="時刻", ylim=(0, None))
    axes[2].set(title="曜日別の平均（℃）", xticks=range(7), xticklabels=list("月火水木金土日"), ylim=(0, None))
    axes[0].legend()
    save(fig, "eda_seasonality")


def plot_quality(data: dict) -> None:
    """ETTh2 の MUFL が動かない期間と、値が終日固定された日の例。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.4), width_ratios=(1.4, 1))
    span = data["ETTh2"]["2017-04-10":"2017-06-10"]
    axes[0].plot(span["MUFL"], color=RED, lw=2, label="MUFL の記録値")
    axes[0].plot(span["HUFL"] - span["LUFL"], color=GRAY, lw=1.2, label="HUFL − LUFL")
    axes[0].set_title("ETTh2: MUFL が動かない期間")
    axes[0].legend(loc="lower right")
    axes[0].xaxis.set_major_locator(matplotlib_dates.DayLocator(interval=14))
    axes[0].xaxis.set_major_formatter(matplotlib_dates.DateFormatter("%m/%d"))
    day = data["ETTh2"].loc["2017-07-29":"2017-08-02", TARGET]
    axes[1].axvspan(pd.Timestamp("2017-07-31"), pd.Timestamp("2017-08-01"), color="#F6DAD6")
    axes[1].plot(day, color=ORANGE, lw=2)
    axes[1].set_title("ETTh2: 7月31日の OT（網かけ）は一定（℃）")
    axes[1].xaxis.set_major_locator(matplotlib_dates.DayLocator())
    axes[1].xaxis.set_major_formatter(matplotlib_dates.DateFormatter("%m/%d"))
    save(fig, "eda_quality")


def main() -> None:
    """表を results/ に、図を figures/ に保存する。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    data = {name: load(name) for name in DATASETS}
    quality(data).to_csv(RESULTS / "eda_quality.csv", index=False)
    plot_correlation(data).to_csv(RESULTS / "eda_correlation.csv", index_label=["dataset", "kind"])
    monthly = pd.DataFrame({n: data[n][TARGET].resample("MS").mean() for n in ("ETTh1", "ETTh2")}).round(2)
    monthly.to_csv(RESULTS / "eda_monthly_ot.csv")
    plot_distribution(data)
    plot_seasonality(data)
    plot_quality(data)
    same = [bool((data[f"ETTh{i}"] == data[f"ETTm{i}"].reindex(data[f"ETTh{i}"].index)).all().all()) for i in (1, 2)]
    print("正時の15分値は1時間値と一致:", same)
    print("終日固定の日:", [str(d.date()) for d in frozen_days(data["ETTh1"])])
    print("高圧 - (中圧 + 低圧) の中央値:", [round((d.HUFL - d.MUFL - d.LUFL).abs().median(), 2) for d in data.values()])


if __name__ == "__main__":
    main()
