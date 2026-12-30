"""問題設定: 時刻 t に、h 時間先 T = t + h の OT を予測する。分割・特徴量・学習をここにまとめる。"""
# 要件: 根据课题前提条件，把问题定义为"预测几小时后的 OT"。根据 README 的前提，t=T 的实测负载可以当作计划值，作为预测 t=T 油温时的特征使用。按时间顺序切分训练、验证和测试集，避免数据泄露。把这些假设整理成 assumptions.md。
#   日本語訳: 課題の前提に基づき、問題を「数時間先の OT 予測」と定義してください。README の前提により、t=T の実測負荷は計画値とみなせるので、t=T の油温予測の特徴量として使ってください。学習・検証・テストは時系列順に分割し、リークを防いでください。これらの仮定を assumptions.md にまとめてください。
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from common import LOADS, TARGET, frozen_days, rows_per_hour

HORIZONS = [1, 3, 6, 12, 24]
TEST_STARTS = pd.to_datetime(["2017-07-01", "2017-10-01", "2018-01-01", "2018-04-01"])
TEST_END = pd.Timestamp("2018-07-01")
VALID_MONTHS = 2
PARAMS = {"objective": "l1", "learning_rate": 0.05, "num_leaves": 31, "min_child_samples": 100,
          "feature_fraction": 0.7, "bagging_fraction": 0.8, "bagging_freq": 1, "lambda_l2": 5.0,
          "verbose": -1, "num_threads": 2, "seed": 0, "deterministic": True, "force_row_wise": True}


def splits(index: pd.DatetimeIndex, h: int):
    """学習 → 検証 → テストを時系列順に切る。テストは3か月ずつ4区間で、四季を1回ずつ含む。

    予測対象の時刻 T が次の区間に入る行は、学習・検証から除く。

    要件:
        根据课题前提条件，把问题定义为"预测几小时后的 OT"。根据 README 的前提，t=T 的实测负载可以当作计划值，作为预测 t=T 油温时的特征使用。按时间顺序切分训练、验证和测试集，避免数据泄露。把这些假设整理成 assumptions.md。
        日本語訳: 課題の前提に基づき、問題を「数時間先の OT 予測」と定義してください。README の前提により、t=T の実測負荷は計画値とみなせるので、t=T の油温予測の特徴量として使ってください。学習・検証・テストは時系列順に分割し、リークを防いでください。これらの仮定を assumptions.md にまとめてください。
    """
    target = index + pd.Timedelta(hours=h)
    for start, end in zip(TEST_STARTS, [*TEST_STARTS[1:], TEST_END]):
        valid_start = start - pd.DateOffset(months=VALID_MONTHS)
        yield {"train": target < valid_start, "valid": (index >= valid_start) & (target < start),
               "test": (index >= start) & (index < end)}


def usable(df: pd.DataFrame, h: int) -> np.ndarray:
    """記録が止まった日（全列が終日一定）に、予測時点か予測対象の時刻が入る行を除く。

    要件:
        根据课题前提条件，把问题定义为"预测几小时后的 OT"。根据 README 的前提，t=T 的实测负载可以当作计划值，作为预测 t=T 油温时的特征使用。按时间顺序切分训练、验证和测试集，避免数据泄露。把这些假设整理成 assumptions.md。
        日本語訳: 課題の前提に基づき、問題を「数時間先の OT 予測」と定義してください。README の前提により、t=T の実測負荷は計画値とみなせるので、t=T の油温予測の特徴量として使ってください。学習・検証・テストは時系列順に分割し、リークを防いでください。これらの仮定を assumptions.md にまとめてください。
    """
    stopped = frozen_days(df)
    target = df.index + pd.Timedelta(hours=h)
    return ~(df.index.normalize().isin(stopped) | target.normalize().isin(stopped))


def target_change(df: pd.DataFrame, h: int) -> pd.Series:
    """目的変数。現在の OT からの変化量 OT(T) − OT(t)。

    要件:
        根据课题前提条件，把问题定义为"预测几小时后的 OT"。根据 README 的前提，t=T 的实测负载可以当作计划值，作为预测 t=T 油温时的特征使用。按时间顺序切分训练、验证和测试集，避免数据泄露。把这些假设整理成 assumptions.md。
        日本語訳: 課題の前提に基づき、問題を「数時間先の OT 予測」と定義してください。README の前提により、t=T の実測負荷は計画値とみなせるので、t=T の油温予測の特徴量として使ってください。学習・検証・テストは時系列順に分割し、リークを防いでください。これらの仮定を assumptions.md にまとめてください。
    """
    return df[TARGET].shift(-h * rows_per_hour(df)) - df[TARGET]


def features(df: pd.DataFrame, h: int, use_plan: bool = True, plan: pd.DataFrame | None = None) -> pd.DataFrame:
    """特徴量: OT のラグ・移動平均、時刻・曜日・月、負荷の実績、T までの負荷計画値。

    ラグと移動平均は現在の OT との差で表す。plan を渡すと、将来の負荷をその値に差し替える。

    要件:
        用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
        日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
    """
    n = rows_per_hour(df)
    ot, x = df[TARGET], {"ot": df[TARGET]}
    for lag in (1, 2, 3, 6, 12, 24, 48, 168):
        x[f"ot_lag{lag}"] = ot.shift(lag * n) - ot
    for day in (1, 2, 7):  # T と同じ時刻の、day 日前の値
        x[f"ot_same_time_{day}d"] = ot.shift((24 * day - h) * n) - ot
    for window in (3, 6, 24, 168):
        x[f"ot_mean{window}"] = ot.rolling(window * n).mean() - ot
    t = df.index + pd.Timedelta(hours=h)
    hour = t.hour + t.minute / 60
    x |= {"hour": hour, "dayofweek": t.dayofweek, "month": t.month,
          "hour_sin": np.sin(2 * np.pi * hour / 24), "hour_cos": np.cos(2 * np.pi * hour / 24),
          "month_sin": np.sin(2 * np.pi * t.month / 12), "month_cos": np.cos(2 * np.pi * t.month / 12)}
    for c in LOADS:
        x[f"{c}_now"] = df[c]
        x[f"{c}_mean24"] = df[c].rolling(24 * n).mean()
    if use_plan:
        future = df if plan is None else plan
        for c in LOADS:
            x[f"{c}_plan"] = future[c].shift(-h * n)
            x[f"{c}_plan_mean"] = future[c].rolling(h * n).mean().shift(-h * n)
    return pd.DataFrame(x, index=df.index)


class Persistence:
    """ベースライン1: 現在の OT がそのまま続くと予測する（変化量 0）。

    要件:
        做两个基线模型，一个是用上一时刻的值预测（persistence），一个是线性回归。用 MAE 和 RMSE 评估。
        日本語訳: 前時点の値による予測（persistence）と線形回帰の 2 つをベースラインとして作り、MAE と RMSE で評価してください。
    """

    def fit(self, x, y, x_valid, y_valid):
        """学習するものはない。

        要件:
            做两个基线模型，一个是用上一时刻的值预测（persistence），一个是线性回归。用 MAE 和 RMSE 评估。
            日本語訳: 前時点の値による予測（persistence）と線形回帰の 2 つをベースラインとして作り、MAE と RMSE で評価してください。
        """
        return self

    def predict(self, x):
        """変化量 0 を返す。

        要件:
            做两个基线模型，一个是用上一时刻的值预测（persistence），一个是线性回归。用 MAE 和 RMSE 评估。
            日本語訳: 前時点の値による予測（persistence）と線形回帰の 2 つをベースラインとして作り、MAE と RMSE で評価してください。
        """
        return np.zeros(len(x))

    refit = fit


class Linear:
    """ベースライン2: 主モデルと同じ特徴量を使う線形回帰。

    要件:
        做两个基线模型，一个是用上一时刻的值预测（persistence），一个是线性回归。用 MAE 和 RMSE 评估。
        日本語訳: 前時点の値による予測（persistence）と線形回帰の 2 つをベースラインとして作り、MAE と RMSE で評価してください。
    """

    def fit(self, x, y, x_valid=None, y_valid=None):
        """標準化してから最小二乗法で学習する。

        要件:
            做两个基线模型，一个是用上一时刻的值预测（persistence），一个是线性回归。用 MAE 和 RMSE 评估。
            日本語訳: 前時点の値による予測（persistence）と線形回帰の 2 つをベースラインとして作り、MAE と RMSE で評価してください。
        """
        self.model = make_pipeline(StandardScaler(), LinearRegression()).fit(x, y)
        return self

    def predict(self, x):
        """変化量の予測値を返す。

        要件:
            做两个基线模型，一个是用上一时刻的值预测（persistence），一个是线性回归。用 MAE 和 RMSE 评估。
            日本語訳: 前時点の値による予測（persistence）と線形回帰の 2 つをベースラインとして作り、MAE と RMSE で評価してください。
        """
        return self.model.predict(x)

    refit = fit


class LightGBM:
    """主モデル。検証データで木の本数を決める。

    要件:
        用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
        日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
    """

    def __init__(self, **override):
        """override で PARAMS の一部を変更できる。

        要件:
            用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
            日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
        """
        self.params = PARAMS | override

    def fit(self, x, y, x_valid, y_valid):
        """検証誤差が改善しなくなるまで学習する。

        要件:
            用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
            日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
        """
        train = lgb.Dataset(x, y)
        self.model = lgb.train(self.params, train, 2000, [lgb.Dataset(x_valid, y_valid, reference=train)],
                               callbacks=[lgb.early_stopping(50, verbose=False)])
        self.rounds = max(self.model.best_iteration, 20)
        return self

    def refit(self, x, y):
        """決めた本数のまま、学習＋検証データで学習し直す。

        要件:
            用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
            日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
        """
        self.model = lgb.train(self.params, lgb.Dataset(x, y), self.rounds)
        return self

    def predict(self, x):
        """変化量の予測値を返す。

        要件:
            用 LightGBM 做主模型，特征包括 OT 的滞后值、移动平均、时间特征（小时、星期、月份），以及 t=T 的负载计划值。比较有负载计划值和没有负载计划值两种情况的精度差。
            日本語訳: LightGBM で本モデルを作ってください。特徴量は OT のラグ・移動平均・時間特徴（時・曜日・月）と t=T の負荷計画値です。負荷計画値あり／なしで精度差を比較してください。
        """
        return self.model.predict(x)


def walk_forward(df: pd.DataFrame, h: int, model, x: pd.DataFrame, x_changed: dict | None = None,
                 y: pd.Series | None = None) -> pd.DataFrame:
    """4つの区間それぞれで、学習 → 検証 → テストの順に予測する。

    検証データの予測は、学習データだけで作ったモデルによる。テストの予測は、学習＋検証データで学習し直したモデルによる。
    x_changed には、テスト時だけ差し替える特徴量を {名前: 特徴量} で渡す。

    要件:
        根据课题前提条件，把问题定义为"预测几小时后的 OT"。根据 README 的前提，t=T 的实测负载可以当作计划值，作为预测 t=T 油温时的特征使用。按时间顺序切分训练、验证和测试集，避免数据泄露。把这些假设整理成 assumptions.md。
        日本語訳: 課題の前提に基づき、問題を「数時間先の OT 予測」と定義してください。README の前提により、t=T の実測負荷は計画値とみなせるので、t=T の油温予測の特徴量として使ってください。学習・検証・テストは時系列順に分割し、リークを防いでください。これらの仮定を assumptions.md にまとめてください。
    """
    y = target_change(df, h) if y is None else y
    ok = usable(df, h) & x.notna().all(axis=1).to_numpy() & y.notna().to_numpy()
    parts = []
    for fold, s in enumerate(splits(df.index, h)):
        tr, va, te = (s[k] & ok for k in ("train", "valid", "test"))
        model.fit(x[tr], y[tr], x[va], y[va])
        parts.append(pd.DataFrame({"fold": fold, "part": "valid", "pred": model.predict(x[va])}, index=df.index[va]))
        if isinstance(model, Persistence):
            model.refit(None, None, None, None)
        else:
            model.refit(x[tr | va], y[tr | va])
        out = pd.DataFrame({"fold": fold, "part": "test", "pred": model.predict(x[te])}, index=df.index[te])
        for name, other in (x_changed or {}).items():
            out[name] = model.predict(other[te])
        parts.append(out)
    return pd.concat(parts)
