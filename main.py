"""金融庁のデータパイプライン。

1. 行政処分の事例集と、免許・許可・登録等を受けている業者の一覧の Excel を取得し、data/ に書く
2. 白書の一覧・原本・文字起こしを取り込む
3. dbt: dbt ビルド
"""

import logging
from pathlib import Path

from dbt.cli.main import dbtRunner

from pipelines import fsa, white_papers

logging.basicConfig(level=logging.INFO, format="%(message)s")


def dbt_build():
    dbt = dbtRunner()
    for command in (["deps"], ["build"], ["docs", "generate"]):
        if not dbt.invoke(command).success:
            raise SystemExit(f"dbt {' '.join(command)} failed")


def fetch():
    fsa.fetch_all(Path("data"))
    white_papers.download_white_papers()


def main():
    fetch()
    dbt_build()


if __name__ == "__main__":
    main()
