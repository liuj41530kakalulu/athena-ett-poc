# 変圧器の油温予測 PoC

## 概要

公開データセット ETT を使い、変圧器の油温（OT）を 1〜24 時間先まで予測します。予測が負荷配分の判断にどの程度役立つかを検証しました。

**報告スライド: [slides/ETT_PoC_report.pdf](slides/ETT_PoC_report.pdf)**

### 結果（6 時間先、テスト期間 2017 年 7 月〜2018 年 6 月）

| MAE（℃） | persistence | 線形回帰 | LightGBM（計画値なし） | LightGBM（計画値あり） |
|---|---|---|---|---|
| ETTh1 | 1.32 | 1.12 | 1.04 | 1.02 |
| ETTh2 | 4.39 | 2.11 | 1.82 | 1.79 |
| ETTm1 | 1.32 | 1.17 | 1.03 | 1.01 |
| ETTm2 | 4.39 | 2.09 | 1.80 | 1.80 |

- LightGBM の MAE は、4 データ × 5 ホライズンの 20 条件すべてで、2 つのベースラインより小さくなりました。
- 新たに管理値を超えるケースの 96%（ETTh1）と 83%（ETTh2）を、6 時間前に警報できました。ただし、警報のうち実際に超えた割合は 30% と 42% です。管理値は仮の値です。
- 負荷計画値による MAE の改善は −1.1〜5.6% と小さく、負荷を増やしたときの影響はまだ予測できません。

## ディレクトリ構成

```
src/common.py          パス、データ読み込み、作図の設定
src/forecasting.py     分割、特徴量、モデル
src/00_download.py     データの取得
src/01_eda.py          EDA
src/02_baselines.py    ベースライン（persistence、線形回帰）
src/03_select.py       検証データによる設計の比較
src/04_lightgbm.py     主モデル（負荷計画値あり／なし）
src/05_evaluate.py     精度の比較、誤差の分析
src/06_value.py        余裕と警報の評価
src/07_limits.py       限界の確認
src/08_slides.py       報告スライドの作成
tests/                 データ漏れの防止、提出前の確認項目のテスト
data/                  ETT の CSV（リポジトリには含めない）
figures/               図
results/               予測値と評価結果
slides/                報告スライド（PDF）
assumptions.md         問題設定と仮定
EDA.md                 EDA の結果と示唆
AI_USAGE.md            AI への指示（原文と日本語訳）
```

## 実行方法

Python 3.13 で確認しています。スライドの PDF 変換には LibreOffice が必要です。

```bash
pip install -r requirements.txt
python run_all.py    # データの取得からスライドの作成まで（2 コアで約 5 分）
pytest               # テスト
```

1 つずつ実行する場合は、`src/` のスクリプトを番号順に実行してください。

## requirements.txt

| パッケージ | 用途 |
|---|---|
| pandas、numpy | データ処理 |
| scikit-learn | 線形回帰 |
| lightgbm | 主モデル |
| matplotlib | 図 |
| python-pptx、pillow | スライド |
| pytest | テスト |

## データの出典

Zhou et al., "Informer: Beyond Efficient Transformer for Long Sequence Time-Series Forecasting", AAAI 2021. <https://github.com/zhouhaoyi/ETDataset>

外部の学習データは使っていません。

## AI 利用について

- Claude（モデル: Claude Opus 5.6）を使用しました。
- 選定理由は、コーディング能力が高いためです。
- 指示は中国語で行い、要件コメントには中国語の原文と日本語訳を併記しています。
- 手順ごとの指示は [AI_USAGE.md](AI_USAGE.md) にまとめています。
