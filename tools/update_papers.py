#!/usr/bin/env python3
"""
arXiv から研究者（members.js）の新着論文を探して papers.js に追記するスクリプト。
GitHub Actions から実行する想定（手元で python3 tools/update_papers.py としても動きます）。

・astro-ph.EP / SR / IM に最近 LOOKBACK_DAYS 日間に投稿された論文を、まとめて取ってきます
  （クロスリストも含む。問い合わせは数回だけで、arXiv への負荷が小さい）。
・その中から、著者に members.js の「Name:」の人が入っている論文を選びます。
・papers.js にすでにある論文（arXiv ID が同じもの）は追加しません。
・tools/papers-exclude.txt に書いた arXiv ID は追加しません（同姓同名の別人の論文など）。
・papers.js の既存の内容は書き換えず、新しい論文を先頭に足すだけです。
"""
import json, os, re, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEMBERS = ROOT / "members.js"
FORMER = ROOT / "former-members.js"   # 以前のメンバー（検索はしないが、著者欄では表記をそろえる）
PAPERS = ROOT / "papers.js"
EXCLUDE = ROOT / "tools" / "papers-exclude.txt"

CATEGORIES = ["astro-ph.EP", "astro-ph.SR", "astro-ph.IM"]  # この分野（クロスリスト含む）から探す
LOOKBACK_DAYS = 14          # 何日前の投稿までさかのぼって探すか（毎日実行。何日か失敗しても拾えるように余裕をもたせる）
PAGE_SIZE = 1000            # 1回の問い合わせで取る件数（14日分はふつう1回で取りきれる）
SKIP_MEMBERS = set()        # 同姓同名が多く、自動では別人ばかり拾う人（手で追加してください）
ONLY_CATEGORIES = {         # この人は主分野がこれの論文だけを拾う（同姓同名対策）
    "Yinhao Wu": {"astro-ph.EP", "astro-ph.SR"},
}
API = "https://export.arxiv.org/api/query"
ADS_API = "https://api.adsabs.harvard.edu/v1/search/query"   # SciX も同じ API
NS = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def plain(s):
    """アクセント記号を外して小文字にする（Guimarães → guimaraes）"""
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower().replace("-", " ")


def member_names():
    out = []
    for line in MEMBERS.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*Name\s*[:：]\s*(.+)$", line)
        if m and m.group(1).strip():
            out.append(m.group(1).strip())
    return out


def former_names():
    if not FORMER.exists():
        return []
    m = re.search(r"`(.*)`", FORMER.read_text(encoding="utf-8"), flags=re.S)
    lines = (m.group(1) if m else "").splitlines()
    return [l.strip() for l in lines if l.strip() and not l.strip().startswith("#")]


def same_person(arxiv_name, member):
    """名と姓が一致すれば同じ人とみなす（ミドルネーム・アクセントの有無は無視）"""
    a, m = plain(arxiv_name).split(), plain(member).split()
    if len(a) < 2 or len(m) < 2:
        return False
    return a[0] == m[0] and a[-1] == m[-1]


def fetch(params):
    """arXiv API に1回問い合わせる。断られたら間隔を広げて再試行し、だめなら止める"""
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "User-Agent": "planet-formation-mitaka paper list (GitHub Actions)"})
    wait = 20
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return ET.fromstring(r.read())
        except urllib.error.HTTPError as e:
            ra = e.headers.get("Retry-After") if e.headers else None
            w = int(ra) if ra and ra.isdigit() else wait
            print(f"  HTTP {e.code}, {w} 秒待って再試行", file=sys.stderr, flush=True)
            time.sleep(w)
        except Exception as e:
            print(f"  {e}, {wait} 秒待って再試行", file=sys.stderr, flush=True)
            time.sleep(wait)
        wait *= 2
    sys.exit("arXiv API につながりませんでした（papers.js は変更していません）")


def recent_entries(since, until):
    cats = " OR ".join(f"cat:{c}" for c in CATEGORIES)
    q = f"({cats}) AND submittedDate:[{since:%Y%m%d%H%M} TO {until:%Y%m%d%H%M}]"
    entries, start = [], 0
    while True:
        root = fetch({"search_query": q, "sortBy": "submittedDate", "sortOrder": "descending",
                      "start": start, "max_results": PAGE_SIZE})
        page = root.findall("a:entry", NS)
        entries += page
        print(f"  fetched {len(entries)} papers", flush=True)
        if len(page) < PAGE_SIZE:
            return entries
        start += PAGE_SIZE
        time.sleep(5)  # arXiv API の利用ルール（3秒以上あける）


def format_authors(authors, members):
    """先頭3人 + …（4人目以降のメンバー）+ et al.。メンバーは members.js の表記に置き換える"""
    def canon(a):
        for m in members:
            if same_person(a, m):
                return m
        return a
    names = [canon(a) for a in authors]
    if len(names) <= 4:
        return ", ".join(names)
    later = [(i, n) for i, n in enumerate(names) if i >= 3 and n in members]
    s = ", ".join(names[:3])
    if later:
        s += ", …, " + ", ".join(n for _, n in later)
        if later[-1][0] == len(names) - 1:
            return s
    return s + ", et al."


def clean(s):
    return re.sub(r"\s+", " ", s).replace("`", "'").replace("${", "$ {").strip()


def update_published(text):
    """papers.js の中でまだ「雑誌: arXiv:…」の論文を ADS/SciX で調べ、出版済みなら雑誌名・巻・ページに書き換える"""
    token = os.environ.get("ADS_API_TOKEN")
    if not token:
        print("ADS_API_TOKEN がないので、出版情報の更新は飛ばします")
        return text
    ids = re.findall(r"^雑誌:\s*arXiv:(\d{4}\.\d{4,5})\s*$", text, flags=re.M)
    if not ids:
        return text
    pubs = {}
    for i in range(0, len(ids), 40):
        chunk = ids[i:i + 40]
        q = "identifier:(" + " OR ".join(f'"arXiv:{x}"' for x in chunk) + ")"
        url = ADS_API + "?" + urllib.parse.urlencode(
            {"q": q, "fl": "identifier,bibstem,volume,page,property", "rows": 200})
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                docs = json.load(r)["response"]["docs"]
        except Exception as e:
            print(f"::warning::ADS/SciX に問い合わせできませんでした: {e}")
            return text
        for d in docs:
            if "REFEREED" not in d.get("property", []) or not d.get("volume"):
                continue  # 査読付きで巻号が決まったものだけ
            aid = next((x[6:] for x in d.get("identifier", []) if x.startswith("arXiv:")), None)
            if aid in chunk:
                page = (d.get("page") or [""])[0]
                pubs[aid] = ", ".join(v for v in [d["bibstem"][0], d["volume"], page] if v)
        time.sleep(1)
    for aid, j in pubs.items():
        text = re.sub(rf"^雑誌:\s*arXiv:{re.escape(aid)}\s*$", f"雑誌: {j}", text, flags=re.M)
        print(f"published {aid} -> {j}")
    return text


def main():
    members = member_names()
    targets = [m for m in members if m not in SKIP_MEMBERS]
    text = PAPERS.read_text(encoding="utf-8")
    known = set(re.findall(r"(\d{4}\.\d{4,5})", text))
    exclude = set()
    if EXCLUDE.exists():
        exclude = set(re.findall(r"(\d{4}\.\d{4,5})", EXCLUDE.read_text(encoding="utf-8")))
    now = datetime.now(timezone.utc)

    found = {}
    for e in recent_entries(now - timedelta(days=LOOKBACK_DAYS), now):
        aid = re.sub(r"v\d+$", "", e.find("a:id", NS).text.rsplit("/abs/", 1)[-1])
        if aid in known or aid in exclude or aid in found:
            continue
        authors = [a.find("a:name", NS).text.strip() for a in e.findall("a:author", NS)]
        cat = e.find("arxiv:primary_category", NS).get("term")
        hit = [m for m in targets if any(same_person(a, m) for a in authors)
               and (m not in ONLY_CATEGORIES or cat in ONLY_CATEGORIES[m])]
        if not hit:
            continue
        pub = datetime.fromisoformat(e.find("a:published", NS).text.replace("Z", "+00:00"))
        found[aid] = {"date": pub, "title": clean(e.find("a:title", NS).text),
                      "authors": format_authors(authors, members + former_names()), "who": hit}

    if not found:
        print("no new papers")
    blocks = []
    for aid, p in sorted(found.items(), key=lambda x: x[1]["date"], reverse=True):
        d = p["date"]
        blocks.append(
            f"日付: {d.year}/{d.month}/{d.day}\nタイトル: {p['title']}\n著者: {p['authors']}\n"
            f"雑誌: arXiv:{aid}\nURL: https://arxiv.org/abs/{aid}\n")
        print(f"added {aid} ({', '.join(p['who'])}) {p['title']}")
    marker = "window.PAPERS_TEXT = `\n"
    assert marker in text, "papers.js の形式が想定と違います"
    new = text.replace(marker, marker + "\n".join(blocks) + "\n", 1) if blocks else text
    new = update_published(new)
    if new != text:
        PAPERS.write_text(new, encoding="utf-8")


if __name__ == "__main__":
    main()
