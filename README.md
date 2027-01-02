# 金融庁（行政処分・登録業者）

金融庁が公表する行政処分の事例と、免許・許可・登録等を受けている業者の一覧を収録した Queria のデータセット（`queria/fsa`）です。毎週取り直します。

| テーブル | 内容 |
| --- | --- |
| `administrative_actions.cases` | 金融機関や金融の業者への行政処分の事例（2002 年 4 月から） |
| `licenses.businesses` | 銀行・保険会社・貸金業者・資金移動業者など、50 あまりの一覧に載っている業者 |
| `licenses.postal_bank_agents` | ゆうちょ銀行の代理業を営む簡易郵便局 |
| `licenses.financial_instruments_businesses` | 金融商品取引業者が登録している業務の種別と、加入している協会 |

```sql
-- 今も登録のある金融商品取引業者が、過去に受けた行政処分
SELECT b.name, c.announced_date, c.action_type, c.main_cause, c.is_lifted
FROM fsa.licenses.financial_instruments_businesses AS b
JOIN fsa.administrative_actions.cases AS c USING (legal_entity_number)
ORDER BY c.announced_date DESC
LIMIT 20
```

- 業者の一覧は、公表されている最新のものだけです。いつの時点かは `as_of` 列にあります
- 個人とみられる行の名前・所在地・電話番号は載せていません。`licenses.postal_bank_agents` の個人の行では、公表されている所在地が簡易郵便局のものなので、所在地は残し、名前と電話番号を載せていません
- `licenses.postal_bank_agents` の法人の行にあるのは、郵便局ではなく法人の本店の所在地です

## 白書（white_papers）

2021 年（令和3年版）からの金融庁の1年の PDF を収録しています。

| テーブル | 内容 |
| --- | --- |
| `white_papers.documents` | 1 行が 1 つの PDF の URL。白書の名前・年版・題名・原本 |
| `white_papers.pages` | 1 行が 1 ページの文字起こし |

- PDF の原本をアセットとして保存しています（`asset_sha256`）。図表には金融庁以外の著作物が含まれることがあります
- 文字の入っていないページは、国立国会図書館の [NDLOCR-Lite](https://github.com/ndl-lab/ndlocr-lite)（CC BY 4.0）で読んでいます（`transcription` が `ocr`）
- 府省のサイトに PDF が載っている年版だけを収録しています。国立国会図書館のアーカイブに移った年版は含みません
- 取り込みは dataset-shared の `white_papers.py` で行います。1 秒に 1 回の頻度で、新しい年版から取得します

## 出典と利用条件

[行政処分事例集](https://www.fsa.go.jp/status/s_jirei/kouhyou.html)、[免許・許可・登録等を受けている業者一覧](https://www.fsa.go.jp/menkyo/menkyo.html)（金融庁）を加工して作成しています。金融庁のウェブサイトの[利用規約](https://www.fsa.go.jp/rules/index.html)は公共データ利用規約（第 1.0 版）です。使うときは出典と加工したことを書いてください。

## ライセンス

このリポジトリのコードのライセンスは [MIT](LICENSE.md) です。データには適用されません。データの利用条件は、出典の説明を確認してください。
