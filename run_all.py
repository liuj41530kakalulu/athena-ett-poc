"""src/ のスクリプトを番号順にすべて実行する（2コアで約5分）。"""
# 要件: 最后检查以下几点：所有修改过的地方都有要件注释；没有密码或 API key；README.pdf 没有被提交；从头运行一遍能复现结果。
#   日本語訳: 最後に以下を確認してください。変更箇所すべてに要件コメントがあること、パスワード・API キーが含まれていないこと、README.pdf がコミットされていないこと、最初から実行して結果を再現できること。
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    for script in sorted((Path(__file__).parent / "src").glob("0*.py")):
        print("==", script.name, flush=True)
        subprocess.run([sys.executable, str(script)], check=True)
