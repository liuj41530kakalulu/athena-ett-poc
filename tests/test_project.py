"""データ漏れの防止と、提出前の確認項目（要件コメント・秘密情報・README.pdf）のテスト。"""
# 要件: 最后检查以下几点：所有修改过的地方都有要件注释；没有密码或 API key；README.pdf 没有被提交；从头运行一遍能复现结果。
#   日本語訳: 最後に以下を確認してください。変更箇所すべてに要件コメントがあること、パスワード・API キーが含まれていないこと、README.pdf がコミットされていないこと、最初から実行して結果を再現できること。
import ast
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from common import LOADS
from forecasting import features, splits, usable

SOURCES = [*ROOT.glob("*.py"), *ROOT.glob("src/*.py"), *ROOT.glob("tests/*.py")]


@pytest.fixture
def df():
    """乱数で作った600時間分のデータ。

    要件:
        最后检查以下几点：所有修改过的地方都有要件注释；没有密码或 API key；README.pdf 没有被提交；从头运行一遍能复现结果。
        日本語訳: 最後に以下を確認してください。変更箇所すべてに要件コメントがあること、パスワード・API キーが含まれていないこと、README.pdf がコミットされていないこと、最初から実行して結果を再現できること。
    """
    index = pd.date_range("2020-01-01", periods=600, freq="h")
    return pd.DataFrame(np.random.default_rng(0).normal(10, 2, (600, 7)), index, [*LOADS, "OT"])


@pytest.mark.parametrize("h", [1, 6, 24])
def test_features_do_not_use_the_future(df, h):
    """将来の油温、T より先の負荷、（計画値なしの場合は）将来の負荷を書き換えても、特徴量は変わらない。

    要件:
        根据课题前提条件，把问题定义为"预测几小时后的 OT"。根据 README 的前提，t=T 的实测负载可以当作计划值，作为预测 t=T 油温时的特征使用。按时间顺序切分训练、验证和测试集，避免数据泄露。把这些假设整理成 assumptions.md。
        日本語訳: 課題の前提に基づき、問題を「数時間先の OT 予測」と定義してください。README の前提により、t=T の実測負荷は計画値とみなせるので、t=T の油温予測の特徴量として使ってください。学習・検証・テストは時系列順に分割し、リークを防いでください。これらの仮定を assumptions.md にまとめてください。
    """
    t = 400
    for use_plan, first_load in ((True, t + h + 1), (False, t + 1)):
        changed = df.copy()
        changed.iloc[t + 1:, changed.columns.get_loc("OT")] = 999
        changed.iloc[first_load:, :6] = 999
        pd.testing.assert_series_equal(features(df, h, use_plan).iloc[t], features(changed, h, use_plan).iloc[t])


@pytest.mark.parametrize("h", [1, 24])
def test_splits_are_in_time_order(h):
    """学習・検証の予測対象時刻は、それぞれ検証・テストの開始より前にある。

    要件:
        根据课题前提条件，把问题定义为"预测几小时后的 OT"。根据 README 的前提，t=T 的实测负载可以当作计划值，作为预测 t=T 油温时的特征使用。按时间顺序切分训练、验证和测试集，避免数据泄露。把这些假设整理成 assumptions.md。
        日本語訳: 課題の前提に基づき、問題を「数時間先の OT 予測」と定義してください。README の前提により、t=T の実測負荷は計画値とみなせるので、t=T の油温予測の特徴量として使ってください。学習・検証・テストは時系列順に分割し、リークを防いでください。これらの仮定を assumptions.md にまとめてください。
    """
    index = pd.date_range("2016-07-01", "2018-06-26", freq="h")
    for s in splits(index, h):
        later = pd.Timedelta(hours=h)
        assert (index[s["train"]] + later).max() < index[s["valid"]].min()
        assert (index[s["valid"]] + later).max() < index[s["test"]].min()


def test_stopped_day_is_excluded(df):
    """全列が終日一定の日に、予測時点か予測対象の時刻が入る行を除く。

    要件:
        根据课题前提条件，把问题定义为"预测几小时后的 OT"。根据 README 的前提，t=T 的实测负载可以当作计划值，作为预测 t=T 油温时的特征使用。按时间顺序切分训练、验证和测试集，避免数据泄露。把这些假设整理成 assumptions.md。
        日本語訳: 課題の前提に基づき、問題を「数時間先の OT 予測」と定義してください。README の前提により、t=T の実測負荷は計画値とみなせるので、t=T の油温予測の特徴量として使ってください。学習・検証・テストは時系列順に分割し、リークを防いでください。これらの仮定を assumptions.md にまとめてください。
    """
    df.loc["2020-01-05"] = df.loc["2020-01-05 00:00"].to_numpy()
    kept = df.index[usable(df, 6)]
    assert pd.Timestamp("2020-01-04 17:00") in kept
    assert not ((kept >= "2020-01-04 18:00") & (kept < "2020-01-06")).any()


def test_every_function_has_requirement_comment():
    """すべてのファイル・関数・クラスに、原文と日本語訳の2行からなる要件コメントがある。

    要件:
        最后检查以下几点：所有修改过的地方都有要件注释；没有密码或 API key；README.pdf 没有被提交；从头运行一遍能复现结果。
        日本語訳: 最後に以下を確認してください。変更箇所すべてに要件コメントがあること、パスワード・API キーが含まれていないこと、README.pdf がコミットされていないこと、最初から実行して結果を再現できること。
    """
    for path in SOURCES:
        source = path.read_text(encoding="utf-8")
        assert re.search(r"^# 要件: .+\n#   日本語訳: .+$", source, re.M), path
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                assert re.search(r"\n要件:\n    .+\n    日本語訳: .+$", ast.get_docstring(node) or ""), (path, node.name)


def test_nothing_confidential_is_committed():
    """パスワードや API キーがなく、README.pdf が .gitignore に入っている。

    要件:
        最后检查以下几点：所有修改过的地方都有要件注释；没有密码或 API key；README.pdf 没有被提交；从头运行一遍能复现结果。
        日本語訳: 最後に以下を確認してください。変更箇所すべてに要件コメントがあること、パスワード・API キーが含まれていないこと、README.pdf がコミットされていないこと、最初から実行して結果を再現できること。
    """
    secret = re.compile(r"(AKIA[0-9A-Z]{16}|gh[pousr]_\w{20,}|sk-[\w-]{20,}|(password|api_key|secret)\s*=\s*['\"]\w+)", re.I)
    for path in [*SOURCES, *ROOT.glob("*.md"), *ROOT.glob("*.txt")]:
        assert not secret.search(path.read_text(encoding="utf-8")), path
    assert "README.pdf" in (ROOT / ".gitignore").read_text(encoding="utf-8").split()
    assert not (ROOT / "README.pdf").exists()
