"""全スクリプトで共有するパス、データ読み込み、作図の設定。"""
# 要件: 对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
#   日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
DATA, FIGURES, RESULTS, SLIDES = (ROOT / d for d in ("data", "figures", "results", "slides"))
for folder in (DATA, FIGURES, RESULTS, SLIDES):
    folder.mkdir(exist_ok=True)

DATASETS = ["ETTh1", "ETTh2", "ETTm1", "ETTm2"]
LOADS = ["HUFL", "HULL", "MUFL", "MULL", "LUFL", "LULL"]
TARGET = "OT"

BLUE, ORANGE, GRAY, RED, INK = "#1F5FA8", "#E08A1E", "#9AA3AB", "#C0392B", "#22303C"
UNIT_COLOR = {"ETTh1": BLUE, "ETTm1": "#7FA8D6", "ETTh2": ORANGE, "ETTm2": "#F0C083"}
installed = {f.name for f in font_manager.fontManager.ttflist}
fonts = [f for f in ("Noto Sans CJK JP", "Meiryo", "Yu Gothic", "Hiragino Sans") if f in installed]
plt.rcParams.update({
    "font.family": fonts[:1] or ["sans-serif"],
    "font.size": 13, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": "#E3E7EA", "axes.axisbelow": True, "axes.edgecolor": GRAY, "axes.titlelocation": "left",
    "axes.titlesize": 14, "axes.titleweight": "bold", "legend.frameon": False, "figure.constrained_layout.use": True,
    "axes.unicode_minus": False, "savefig.dpi": 150,
})


def load(name: str) -> pd.DataFrame:
    """CSV を読み込み、時刻を index にする。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    return pd.read_csv(DATA / f"{name}.csv", parse_dates=["date"], index_col="date")


def rows_per_hour(df: pd.DataFrame) -> int:
    """1時間あたりの行数（1時間値は1、15分値は4）。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    return int(pd.Timedelta(hours=1) / (df.index[1] - df.index[0]))


def frozen_days(df: pd.DataFrame) -> pd.DatetimeIndex:
    """全列が終日まったく変化しない日を返す。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    unique = df.groupby(df.index.normalize()).nunique()
    return unique.index[(unique == 1).all(axis=1)]


def save(fig, name: str) -> None:
    """図を figures/ に保存する。

    要件:
        对 data/ 里的 4 个 ETT 数据集做 EDA：确认各列的含义、分布、缺失值，OT 和各负载列的相关性，以及季节性和日周期。把结果做成图存到 figures/ 文件夹，并列出可以从中得到的启示。
        日本語訳: data/ 内の 4 つの ETT データセットで EDA を行ってください。各列の意味・分布・欠損値、OT と各負荷列の相関、季節性と日周期を確認し、図を figures/ に保存して、得られる示唆を箇条書きにしてください。
    """
    fig.savefig(FIGURES / f"{name}.png")
    plt.close(fig)
