"""金融庁の Excel を取得し、1 行が 1 件の表にする。

- 免許・許可・登録等を受けている業者の一覧: 掲載ページから Excel をたどる。一覧ごとに列の数と名前が違うので、
  見出しから列を決め、共通の列にそろえる
- 郵便局銀行代理業者の一覧: 上と同じ掲載ページにある、簡易郵便局ごとの Excel
- 行政処分事例集: 1 つの Excel

値は文字列のままにする。日付と数値への変換は dbt の stg で行う。個人の名前・所在地・電話番号は入れない。
簡易郵便局の一覧では、個人の行の所在地が郵便局のものなので、所在地は残す。
"""

import datetime
import html
import io
import re
import time
import unicodedata
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import urljoin

import pyarrow as pa
import pyarrow.parquet as pq
from python_calamine import CalamineWorkbook

from shared.fetch import fetch, replacing

LICENSES_PAGE = "https://www.fsa.go.jp/menkyo/menkyo.html"
ACTIONS_URL = "https://www.fsa.go.jp/status/s_jirei/s_jirei.xlsx"
USER_AGENT = "queria-dataset-fsa (+https://queria.io/)"
# 続けて取得するときの間隔（秒）
INTERVAL = 1

Row = list[str]

# 1 行が 1 つの簡易郵便局の一覧。別の表にする
POSTAL_LIST = "郵便局銀行代理業者"
# 業者の一覧に入れないもの（簡易郵便局ごとの一覧、英語だけの届出の一覧）
SKIPPED_LISTS = {POSTAL_LIST, "外国監査法人等"}
POSTAL_COLUMNS = [
    "所管", "許可番号", "許可年月日", "郵便局名", "銀行代理業者名", "法人番号",
    "郵便番号", "本店等所在地", "代表等電話番号", "法人又は個人の別", "所属銀行名",
]  # fmt: skip

# 列の名前と、一覧の見出しの対応。先に当てはまった見出しの列を使う
LICENSE_COLUMNS = {
    "所管": r"所管|管轄",
    "業態": r"業態",
    "番号": r"(登録|許可|認可|届出)番号",
    "年月日": r"(登録|許可|認可・届出|届出|免許\(登録\)|指定)(年月)?日",
    "業者名": r"(?!都道府県|所属).*(名|名称)",
    "法人番号": r"法人番号",
    "郵便番号": r"郵便番号",
    "所在地": r"(本店等?|事務所の)所在地",
    "電話番号": r"(代表等?)?電話番号",
    "個人の別": r"法人又は個人の別",
    "所属": r"所属(?!外国銀行).*",
    "備考": r"備考",
}
# 同じ業者の行が続くとき、最初の行にだけ書かれている列
CARRIED = ["所管", "業態"]

BUSINESS_TYPES = ["第一種", "第二種", "投資助言・代理業", "投資運用業"]
ASSOCIATIONS = [
    "日本証券業協会",
    "金融先物取引業協会",
    "第二種金融商品取引業協会",
    "資産運用業協会",
    "日本暗号資産等取引業協会",
    "日本STO協会",
]
# 金融商品取引業者の一覧だけにある、○ で表す列
FLAGS = [
    *BUSINESS_TYPES,
    "有価証券関連業",
    "電子募集取扱業務",
    "電子取引基盤運営業務",
    "電子記録移転有価証券表示権利等取扱業務",
    "PTS業務",
    "特別金融商品取引業者",
    *ASSOCIATIONS,
]

ACTION_COLUMNS = [
    "年度", "公表日", "解除の有無", "業態1", "業態2", "金融機関等名", "法人番号",
    "根拠法令", "処分の種類", "処分の内容", "主たる処分原因", "主たる契機",
]  # fmt: skip

# 会社・団体の名前に使われる語
ORGANIZATION = re.compile(
    "株|有限|会社|公司|法人|生命|機構|機関|銀行|金庫|組合|信託|信用|信販|証券|證券|保険|共済|損害|損保|火災|海上|投信|顧問|"
    "金融|保証|勧業|総業|産業|興業|商事|通商|物産|地所|百貨店|旅行|企画|設計|研究所|総研|福祉会|事務所|支店"
)


def text(cell: object) -> str:
    """セルを文字列にする。Excel が数値にした番号は整数、日付は ISO 8601 の形にする。"""
    if isinstance(cell, float) and cell.is_integer():
        return str(int(cell))
    if isinstance(cell, datetime.datetime | datetime.date):
        return cell.isoformat()[:10]
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(cell))).strip()


def label(cell: object) -> str:
    """見出しの文字。空白と、日本語の後ろに併記された英語を除く。"""
    found = re.sub(r"\s", "", text(cell))
    return re.sub(r"(?<=[^\x00-\x7f])[A-Z][a-z]+.*$|JCN$", "", found)


def read_sheets(content: bytes) -> list[list[Row]]:
    book = CalamineWorkbook.from_filelike(io.BytesIO(content))
    return [[[text(cell) for cell in row] for row in sheet.to_python()] for sheet in map(book.get_sheet_by_name, book.sheet_names)]


def is_person(name: str, *, may_be_kana: bool = False) -> bool:
    """法人番号の無い業者の名前が、個人の氏名とみられるか。

    会社・団体の名前に使われる語も、カタカナ・英数字も含まないものを氏名とみなす。「屋号（氏名）」と
    「氏名（屋号）」のどちらかが当てはまれば氏名とみなす。may_be_kana ならカタカナの名前も氏名とみなす。
    """
    latin = r"[0-9A-Za-z]" if may_be_kana else r"[0-9A-Za-zァ-ヺ]"
    parts = [part for part in re.split(r"[()]", name) if part.strip()]
    return any(not ORGANIZATION.search(part) and not re.search(latin, part) for part in parts)


def legal_entity_number(value: str) -> str:
    """13 桁の番号。無いとき、複数の業者がまとめて書かれているときは空にする。"""
    found = re.findall(r"(?<!\d)\d{13}(?!\d)", value)
    return found[0] if len(found) == 1 else ""


def license_lists(page: str, *, skipped: bool = False) -> Iterator[tuple[str, str, str]]:
    """掲載ページから、一覧の名前・Excel の URL・いつ時点か、を読む。skipped なら業者の一覧に入れないものだけを返す。"""
    # 日付は先読みで読む。読み進めると、200 文字の中に始まる次のリンクを飛ばしてしまう
    for href, name, after in re.findall(r'<a\b[^>]*href="([^"]+\.xlsx)"[^>]*>(.*?)</a>(?=(.{0,200}))', page, re.DOTALL):
        plain = text(html.unescape(re.sub(r"<[^>]+>", "", name)))
        as_of = re.match(r"\s*\(([^()]*?)現在", text(html.unescape(re.sub(r"<[^>]+>", "", after))))
        if (plain in SKIPPED_LISTS) == skipped:
            yield plain, urljoin(LICENSES_PAGE, href), as_of[1].replace(" ", "") if as_of else ""


def find_column(header: Row, pattern: str) -> int | None:
    return next((i for i, name in enumerate(header) if re.fullmatch(pattern, name)), None)


def licenses(sheet: list[Row]) -> Iterator[dict]:
    """一覧のシート。見出しより下で、業者名と所在地のある行を 1 件とする。"""
    is_header = re.compile(r".*(所在地|法人番号|年月日|所管)")
    start = next((i for i, row in enumerate(sheet) if sum(bool(is_header.fullmatch(label(cell))) for cell in row) >= 2), None)
    if start is None:
        raise ValueError("見出しの行が見つからない")
    header = [label(cell) for cell in sheet[start]]
    columns = {name: find_column(header, pattern) for name, pattern in LICENSE_COLUMNS.items()}
    # 在日支店の住所と本店の国名の両方がある一覧は、在日支店の住所を使う
    branch = next((i for i, name in enumerate(header) if name.startswith("在日支店")), None)
    columns["所在地"] = columns["所在地"] if branch is None else branch
    missing = [name for name in ("業者名", "所在地") if columns[name] is None]
    if missing:
        raise ValueError(f"見出しが想定と違う: {missing} が {header} に無い")
    flags = [name if name in FLAGS else label(below) for name, below in zip(header, sheet[start + 1], strict=True)]
    carried = dict.fromkeys(CARRIED, "")
    for row in sheet[start + 1 :]:
        value = {name: "" if i is None else row[i] for name, i in columns.items()}
        # 「金融庁【計418者】」のように業者の数が付く。数だけのセルもある
        value |= {name: re.sub(r"\s*[【\[].*", "", value[name]) for name in CARRIED}
        carried |= {name: value[name] for name in CARRIED if value[name]}
        if not value["業者名"] or not value["所在地"]:
            continue
        number = legal_entity_number(value["法人番号"])
        # 高速取引行為者のように名前に「(個人)」と付く一覧もある
        person = value.pop("個人の別") == "個人" or (not number and is_person(value["業者名"]))
        hidden = dict.fromkeys(("業者名", "郵便番号", "所在地", "電話番号"), "") if person else {}
        marks = {name: cell for name, cell in zip(flags, row, strict=True) if name in FLAGS and cell}
        yield value | carried | hidden | {
            "法人番号": number,
            "個人": person,
            "○の列": list(marks),
            "○の条件": "、".join(f"{name}{cell[1:]}" for name, cell in marks.items() if len(cell) > 1),
        }


def postal_bank_agents(sheet: list[Row]) -> Iterator[dict]:
    """郵便局銀行代理業者の一覧。個人の代理業者の行では、名前と電話番号を空にする。

    郵便番号と所在地は、個人の行では簡易郵便局のもの、法人の行では法人の本店のもの。
    """
    start = next((i for i, row in enumerate(sheet) if [label(cell) for cell in row] == POSTAL_COLUMNS), None)
    if start is None:
        raise ValueError("見出しの行が見つからない")
    authority = ""
    for row in sheet[start + 1 :]:
        value = dict(zip(POSTAL_COLUMNS, row, strict=True))
        authority = re.sub(r"\s*【.*", "", value["所管"]) or authority
        if not value["郵便局名"]:
            continue
        kind = value.pop("法人又は個人の別")
        if kind not in ("法人", "個人"):
            raise ValueError(f"法人か個人かを読み取れない行がある: {value['郵便局名']}")
        person = kind == "個人"
        hidden = dict.fromkeys(("銀行代理業者名", "代表等電話番号"), "") if person else {}
        yield value | hidden | {"所管": authority, "法人番号": legal_entity_number(value["法人番号"]), "個人": person}


def actions(sheet: list[Row]) -> Iterator[dict]:
    """行政処分事例集。見出しは 2 行で、最後の列の名前だけが 2 行目にある。"""
    start = next(i for i, row in enumerate(sheet) if label(row[0]) == "年度")
    header = [label(upper) or label(lower) for upper, lower in zip(sheet[start], sheet[start + 1], strict=True)]
    if header != ACTION_COLUMNS:
        raise ValueError(f"見出しが想定と違う: {header}")
    for row in sheet[start + 2 :]:
        value = dict(zip(ACTION_COLUMNS, row, strict=True))
        if not value["公表日"]:
            continue
        number = legal_entity_number(value["法人番号"])
        # 届出だけで営める業態には、個人がカタカナの名前で載っている
        person = not number and is_person(value["金融機関等名"], may_be_kana=value["業態2"] == "適格機関投資家等特例業務届出者")
        yield value | {"法人番号": number, "個人": person} | ({"金融機関等名": ""} if person else {})


def download(url: str) -> bytes:
    time.sleep(INTERVAL)
    return fetch(url, user_agent=USER_AGENT)


def fetch_licenses() -> Iterator[dict]:
    lists = list(license_lists(download(LICENSES_PAGE).decode("utf-8")))
    for name, url, as_of in lists:
        try:
            for sheet in read_sheets(download(url)):
                yield from (row | {"一覧": name, "時点": as_of, "取得元": url} for row in licenses(sheet))
        except ValueError as error:
            raise ValueError(f"{name} ({url}): {error}") from error


def fetch_postal_bank_agents() -> Iterator[dict]:
    lists = license_lists(download(LICENSES_PAGE).decode("utf-8"), skipped=True)
    _, url, as_of = next(found for found in lists if found[0] == POSTAL_LIST)
    yield from (row | {"時点": as_of, "取得元": url} for row in postal_bank_agents(read_sheets(download(url))[0]))


def fetch_actions() -> Iterator[dict]:
    yield from (row | {"取得元": ACTIONS_URL} for row in actions(read_sheets(download(ACTIONS_URL))[0]))


def fetch_all(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, read in {"licenses": fetch_licenses, "postal_bank_agents": fetch_postal_bank_agents, "actions": fetch_actions}.items():
        with replacing(folder / f"{name}.parquet") as path:
            pq.write_table(pa.Table.from_pylist(list(read())), path, compression="zstd")
