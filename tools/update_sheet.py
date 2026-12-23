#!/usr/bin/env python3
"""Google スプレッドシートの公開CSVから seminars.js と visitors.js を作る。

使い方: python3 tools/update_sheet.py <public タブのCSV> [<visitors タブのCSV>]   （URL でもファイルでもよい。visitors は省略可）
問題が1つでもあれば何も書き換えずに止まる（サイトには直前の内容が残る）。
"""
import csv, io, json, re, sys, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEM = ["date", "start", "end", "speaker", "affiliation", "title", "place", "host", "note", "slides", "abstract"]
VIS = ["arrival", "departure", "name", "affiliation", "host", "url", "note"]
FIRST = "2027-01-01"   # これより前は seminars-past.js（固定）
PRIVATE = re.compile(r"zoom\.(us|com)/|passcode|パスコード|meet\.google\.com/|teams\.(microsoft|live)\.com/", re.I)


def read(src):
    if re.match(r"https://", src):
        with urllib.request.urlopen(src, timeout=60) as r:
            return r.read().decode("utf-8-sig")
    return Path(src).read_text(encoding="utf-8-sig")


def table(text, cols, tab, errors):
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or [c.strip() for c in rows[0]] != cols:
        sys.exit(f"{tab}: 見出しが想定と違います（公開するタブを確認）: {rows[0] if rows else '空'}")
    out = []
    for n, r in enumerate(rows[1:], 2):
        d = {c: v.strip() for c, v in zip(cols, r)}
        if not any(d.values()):
            continue
        for c, v in d.items():
            if PRIVATE.search(v):
                errors.append(f"{tab} {n}行目 {c}: オンライン会議の情報らしい記述があります")   # 値は表示しない
        out.append((n, d))
    return out


def iso(v, where, errors):
    m = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", v)
    try:
        return date(*map(int, m.groups())).isoformat()
    except (AttributeError, ValueError):
        errors.append(f"{where}: 日付を読めません: {v!r}")


def hhmm(v, where, errors):
    if not v:
        return ""
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?::\d{2})?", v)
    if not m or int(m[1]) > 23 or int(m[2]) > 59:
        errors.append(f"{where}: 時刻を読めません: {v!r}")
        return ""
    return f"{int(m[1]):02d}:{m[2]}"


def main():
    errors, sem, vis = [], [], []
    for n, d in table(read(sys.argv[1]), SEM, "public", errors):
        w = f"public {n}行目"
        d["date"] = iso(d["date"], w, errors)
        a, b = hhmm(d.pop("start"), w, errors), hhmm(d.pop("end"), w, errors)
        d["time"] = f"{a}–{b}" if a and b else (f"{a}–" if a else "")
        if d["date"] and d["date"] < FIRST:
            errors.append(f"{w}: {FIRST} より前の回は seminars-past.js にあります（重複するため表には書かない）")
        if not d["speaker"]:
            errors.append(f"{w}: speaker が空です")
        sem.append({k: v for k, v in d.items() if v})
    with_vis = len(sys.argv) > 2 and sys.argv[2] != ""   # 省略時は visitors.js に触らない
    for n, d in table(read(sys.argv[2]), VIS, "visitors", errors) if with_vis else []:
        w = f"visitors {n}行目"
        d["arrival"] = iso(d["arrival"], w, errors)
        if d["departure"]:
            d["departure"] = iso(d["departure"], w, errors)
            if d["arrival"] and d["departure"] and d["departure"] < d["arrival"]:
                errors.append(f"{w}: departure が arrival より前です")
        if not d["name"]:
            errors.append(f"{w}: name が空です")
        vis.append({k: v for k, v in d.items() if v})
    if errors:
        sys.exit("更新を止めました。\n" + "\n".join(errors))
    sem.sort(key=lambda s: (s["date"], s.get("time", "")), reverse=True)
    vis.sort(key=lambda s: s["arrival"], reverse=True)
    for f, var, x in (("seminars.js", "SEMINARS", sem), ("visitors.js", "VISITORS", vis)):
        if var == "VISITORS" and not with_vis:
            continue
        (ROOT / f).write_text("/* 自動生成。直接編集せず、Google スプレッドシートを編集してください。 */\n"
                              f"window.{var} = {json.dumps(x, ensure_ascii=False, indent=1)};\n", encoding="utf-8")
    print(f"seminars {len(sem)}, visitors {len(vis)}")


if __name__ == "__main__":
    main()
