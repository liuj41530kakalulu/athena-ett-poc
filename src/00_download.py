"""ETT の4ファイルを公式リポジトリから data/ に取得する。"""
# 要件: 写仓库的 README.md，用日语，内容包括概要、目录结构、运行方法、requirements.txt，以及 AI 使用说明。AI 使用说明写：使用了 Claude（模型：Claude Opus），选择理由是代码能力强；用中文下指令，要件注释里中文原文和日语译文并列。
#   日本語訳: リポジトリの README.md を日本語で作成してください。概要・ディレクトリ構成・実行方法・requirements.txt、AI 利用について記載します。AI 利用については「Claude（モデル: Claude Opus）を使用。選定理由はコーディング能力が高いため。指示は中国語で行い、要件コメントには原文と日本語訳を併記」と書いてください。
from urllib.request import urlretrieve

from common import DATA, DATASETS

URL = "https://raw.githubusercontent.com/zhouhaoyi/ETDataset/main/ETT-small/{}.csv"

if __name__ == "__main__":
    for name in DATASETS:
        path = DATA / f"{name}.csv"
        if not path.exists():
            urlretrieve(URL.format(name), path)
        print(path.name, path.stat().st_size, "bytes")
