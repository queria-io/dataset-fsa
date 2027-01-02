# ビルドと更新

```bash
git clone https://github.com/queria-io/dataset-shared.git shared  # 更新は git -C shared pull
uv sync
uv run python -m pytest -q tests
scripts/build.sh   # fdl checkout → python main.py → fdl commit
```

`pipelines/fsa.py` が金融庁の Excel を取得し、`data/` に書きます。業者の一覧は掲載ページのリンクからたどり、見出しから列を決めます。見出しを読み取れない一覧があると、取得の段階で止まります。日付と数値への変換は dbt の `stg` で行います。

個人の名前・所在地・電話番号は、取得の段階（`is_person`）で空にします。簡易郵便局の一覧（`postal_bank_agents`）は「法人又は個人の別」の列で見分け、個人の名前と電話番号を空にします。
