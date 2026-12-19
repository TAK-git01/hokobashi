#!/usr/bin/env python3
"""
名古屋市交通局の公式時刻表ページから「豊公橋 ⇄ 名古屋駅（名駅25・中村巡回）」の
平日・土日祝ダイヤを取得し、data/timetable.json を更新するスクリプト。
- Python 標準ライブラリのみで動作（追加パッケージ不要）
- 構造変更や取得失敗時は既存データを上書きせずエラーログを残して終了
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "timetable.json"

URLS = {
    "go_right_5": "https://www.kotsu.city.nagoya.jp/rp/bus/timetable_dtl.html?name=%E8%B1%8A%E5%85%AC%E6%A9%8B&keito=%E5%90%8D%E9%A7%8525&poleId=101&railwayId=1025221&selectPole=true",
    "go_right_1": "https://www.kotsu.city.nagoya.jp/rp/bus/timetable_dtl.html?name=%E8%B1%8A%E5%85%AC%E6%A9%8B&keito=%E5%90%8D%E9%A7%8525&lineindex=1&poleName=1%E7%95%AA",
    "go_left_2": "https://www.kotsu.city.nagoya.jp/rp/bus/timetable_dtl.html?name=%E8%B1%8A%E5%85%AC%E6%A9%8B&keito=%E5%90%8D%E9%A7%8525&lineindex=3&poleName=2%E7%95%AA",
    "go_left_3": "https://www.kotsu.city.nagoya.jp/rp/bus/timetable_dtl.html?name=%E8%B1%8A%E5%85%AC%E6%A9%8B&keito=%E5%90%8D%E9%A7%8525&poleId=501&railwayId=1025232&selectPole=true",
    "go_junkai_2": "https://www.kotsu.city.nagoya.jp/rp/bus/timetable_dtl.html?name=%E8%B1%8A%E5%85%AC%E6%A9%8B&keito=%E4%B8%AD%E6%9D%91%E5%B7%A1%E5%9B%9E&lineindex=3&poleName=2%E7%95%AA",
    "go_junkai_4": "https://www.kotsu.city.nagoya.jp/rp/bus/timetable_dtl.html?name=%E8%B1%8A%E5%85%AC%E6%A9%8B&keito=%E4%B8%AD%E6%9D%91%E5%B7%A1%E5%9B%9E&lineindex=2&poleName=4%E7%95%AA",
    "ret_left_1": "https://www.kotsu.city.nagoya.jp/rp/bus/timetable_dtl.html?name=%E5%90%8D%E5%8F%A4%E5%B1%8B%E9%A7%85&keito=%E5%90%8D%E9%A7%8525&poleId=13&railwayId=1025202&selectPole=true",
    "ret_right_1": "https://www.kotsu.city.nagoya.jp/rp/bus/timetable_dtl.html?name=%E5%90%8D%E5%8F%A4%E5%B1%8B%E9%A7%85&keito=%E5%90%8D%E9%A7%8525&lineindex=0",
}


class TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: List[List[List[str]]] = []
        self._in_table = False
        self._in_row = False
        self._in_cell = False
        self._cur_table: List[List[str]] = []
        self._cur_row: List[str] = []
        self._cur_cell: List[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "table":
            self._in_table = True
            self._cur_table = []
        elif tag == "tr" and self._in_table:
            self._in_row = True
            self._cur_row = []
        elif tag in ("td", "th") and self._in_row:
            self._in_cell = True
            self._cur_cell = []

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cur_cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._in_cell:
            text = re.sub(r"\s+", " ", "".join(self._cur_cell)).strip()
            self._cur_row.append(text)
            self._in_cell = False
        elif tag == "tr" and self._in_row:
            if self._cur_row:
                self._cur_table.append(self._cur_row)
            self._in_row = False
        elif tag == "table" and self._in_table:
            if self._cur_table:
                self.tables.append(self._cur_table)
            self._in_table = False


def fetch_html(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "NagoyaBusTimetableUpdater/1.0 (GitHub Actions)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read()
    return raw.decode("utf-8", errors="replace")


def parse_minutes(cell: str) -> List[Tuple[int, int]]:
    results: List[Tuple[int, int]] = []
    for token in re.findall(r"([〇○]?)(\d{1,2})", cell):
        mark, num_str = token
        is_honjin = 1 if mark else 0
        results.append((int(num_str), is_honjin))
    return results


def parse_timetable_page(html: str) -> Dict[str, List[Tuple[int, int, int]]]:
    parser = TableParser()
    parser.feed(html)

    parsed: Dict[str, List[Tuple[int, int, int]]] = {"weekday": [], "weekend": []}
    for table in parser.tables:
        if not table:
            continue
        header = " ".join(table[0])
        # Combined table: 時 | 平日 | 土曜 | 日曜・休日
        if "平日" in header and "土曜" in header:
            for row in table[1:]:
                if len(row) < 3 or not row[0].isdigit():
                    continue
                hour = int(row[0])
                for m, is_h in parse_minutes(row[1]):
                    parsed["weekday"].append((hour, m, is_h))
                for m, is_h in parse_minutes(row[2]):
                    parsed["weekend"].append((hour, m, is_h))
            if parsed["weekday"] or parsed["weekend"]:
                return parsed
    return parsed


def pair_stops(
    first_list: List[Tuple[int, int, int]],
    second_list: List[Tuple[int, int, int]],
) -> List[List[int]]:
    if len(first_list) == len(second_list) and len(first_list) > 0:
        paired: List[List[int]] = []
        for (h1, m1, is_h1), (h2, m2, _is_h2) in zip(first_list, second_list):
            offset_min = (h2 * 60 + m2) - (h1 * 60)
            paired.append([h1, m1, is_h1, offset_min])
        return paired
    return [[h, m, is_h] for (h, m, is_h) in first_list]


def main() -> int:
    fetched: Dict[str, Dict[str, List[Tuple[int, int, int]]]] = {}
    for key, url in URLS.items():
        try:
            html = fetch_html(url)
            table = parse_timetable_page(html)
            if not table["weekday"] or not table["weekend"]:
                print(f"[WARN] Empty timetable parsed for {key}; aborting overwrite.", file=sys.stderr)
                return 0
            fetched[key] = table
        except Exception as exc:
            print(f"[WARN] Failed to fetch {key}: {exc}; aborting overwrite.", file=sys.stderr)
            return 0

    now_jst = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    payload = {
        "updatedAt": now_jst.strftime("%Y-%m-%d %H:%M JST"),
        "source": "https://www.kotsu.city.nagoya.jp/",
        "data": {
            "go": {
                "meieki25_right": {
                    "weekday": pair_stops(fetched["go_right_5"]["weekday"], fetched["go_right_1"]["weekday"]),
                    "weekend": pair_stops(fetched["go_right_5"]["weekend"], fetched["go_right_1"]["weekend"]),
                },
                "meieki25_left": {
                    "weekday": pair_stops(fetched["go_left_2"]["weekday"], fetched["go_left_3"]["weekday"]),
                    "weekend": pair_stops(fetched["go_left_2"]["weekend"], fetched["go_left_3"]["weekend"]),
                },
                "nakamura_junkai": {
                    "weekday": pair_stops(fetched["go_junkai_2"]["weekday"], fetched["go_junkai_4"]["weekday"]),
                    "weekend": pair_stops(fetched["go_junkai_2"]["weekend"], fetched["go_junkai_4"]["weekend"]),
                },
            },
            "ret": {
                "meieki25_left": {
                    "weekday": [[h, m, is_h] for h, m, is_h in fetched["ret_left_1"]["weekday"]],
                    "weekend": [[h, m, is_h] for h, m, is_h in fetched["ret_left_1"]["weekend"]],
                },
                "meieki25_right": {
                    "weekday": [[h, m, is_h] for h, m, is_h in fetched["ret_right_1"]["weekday"]],
                    "weekend": [[h, m, is_h] for h, m, is_h in fetched["ret_right_1"]["weekend"]],
                },
            },
        },
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] Updated {OUT_PATH} at {payload['updatedAt']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
