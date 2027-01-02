import datetime

import pytest

from pipelines import fsa

HEADER = ["所管", "登録番号", "登録年月日", "貸金業者名", "法人番号", "郵便番号", "本店等所在地", "代表等電話番号"]
NUMBER = "6000012010023"


def business(authority: str, name: str, number: str) -> list[str]:
    return [authority, "第1号", "2007-09-30", name, number, "1008967", "東京都千代田区霞が関3-2-1", "03-0000-0000"]


def test_text():
    assert [fsa.text(cell) for cell in (6000012010023.0, datetime.date(2026, 11, 30), "金融庁\n（本庁）")] == [NUMBER, "2026-11-30", "金融庁 (本庁)"]


def test_label_drops_english():
    assert [fsa.label(cell) for cell in ("登録番号\nRegistration number", "法人番号\nJCN", "日本STO協会", "PTS業務")] == ["登録番号", "法人番号", "日本STO協会", "PTS業務"]


@pytest.mark.parametrize(
    ("name", "expected"),
    [("金融 太郎", True), ("金融太郎(タロウ投資)", True), ("タロウ(庁野太郎)", True), ("霞が関信用組合", False), ("カスミガセキ", False), ("Kasumi LLC", False)],
)
def test_is_person(name, expected):
    assert fsa.is_person(name.replace("金融", "庁野")) is expected


def test_license_lists():
    page = '<li><a href="/menkyo/a.xlsx">銀行</a>（令和８年10月13日現在）</li><li><a href="/menkyo/b.xlsx">外国監査法人等</a></li><li><a href="c.pdf">銀行</a></li>'
    assert list(fsa.license_lists(page)) == [("銀行", "https://www.fsa.go.jp/menkyo/a.xlsx", "令和8年10月13日")]


def test_license_lists_keep_links_close_together():
    page = '<li><a href="/a.xlsx">銀行</a>（令和８年10月13日現在）</li><li><a href="/b.xlsx">信用金庫</a>（令和８年11月24日現在）</li>'
    assert [(name, as_of) for name, _, as_of in fsa.license_lists(page)] == [("銀行", "令和8年10月13日"), ("信用金庫", "令和8年11月24日")]


def test_licenses_carry_authority_and_hide_individuals():
    sheet = [["貸金業者", *[""] * 7], HEADER, business("関東財務局【計2者】", "株式会社A", NUMBER), business("", "庁野太郎", "-"), business("【業者数:2】", "B組合", "")]
    rows = list(fsa.licenses(sheet))
    assert [(row["所管"], row["業者名"], row["法人番号"], row["所在地"] != "") for row in rows] == [
        ("関東財務局", "株式会社A", NUMBER, True), ("関東財務局", "", "", False), ("関東財務局", "B組合", "", True),
    ]  # fmt: skip


def test_postal_bank_agents_hide_individuals():
    rows = [
        ["北海道財務局【計2者】", "-", "2007-10-01", "A", "庁野太郎", "-", "059-0000", "北海道A町1", "0146-00-0000", "個人", "株式会社ゆうちょ銀行"],
        ["", "-", "-", "B 他1局", "B町", NUMBER, "088-0000", "北海道B町1", "0153-00-0000", "法人", "株式会社ゆうちょ銀行"],
        ["(注)1. 説明", *[""] * 10],
    ]
    found = list(fsa.postal_bank_agents([["一覧", *[""] * 10], fsa.POSTAL_COLUMNS, *rows]))
    assert [(row["所管"], row["郵便局名"], row["銀行代理業者名"], row["代表等電話番号"], row["本店等所在地"], row["法人番号"]) for row in found] == [
        ("北海道財務局", "A", "", "", "北海道A町1", ""), ("北海道財務局", "B 他1局", "B町", "0153-00-0000", "北海道B町1", NUMBER),
    ]  # fmt: skip


def test_postal_bank_agents_without_kind_stop():
    row = ["北海道財務局", "-", "-", "A", "庁野太郎", "-", "059-0000", "北海道A町1", "0146-00-0000", "", "株式会社ゆうちょ銀行"]
    with pytest.raises(ValueError, match="法人か個人か"):
        list(fsa.postal_bank_agents([fsa.POSTAL_COLUMNS, row]))


def test_licenses_without_header_stop():
    with pytest.raises(ValueError, match="見出し"):
        list(fsa.licenses([["名簿", "番号"], ["A", "1"]]))


def test_actions():
    header = [[*fsa.ACTION_COLUMNS[:-1], ""], [*[""] * 11, "主たる契機"]]
    row = ["令和8年度", "2026-04-01", "未", "その他", "貸金業者", "株式会社A", NUMBER, "貸金業法", "業務停止命令", "業務停止", "法令違反", "取立"]
    assert [value["主たる契機"] for value in fsa.actions([*header, row, ["(注1)", *[""] * 11]])] == ["取立"]
    with pytest.raises(ValueError, match="見出し"):
        list(fsa.actions([header[0][::-1], header[0], header[1][::-1]]))
