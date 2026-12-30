"""Collect public RSS metadata only. Never fetch the articles or user data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree
import json
import re
import sys

feeds = [
    ("海洋", "伍兹霍尔海洋研究所", "https://www.whoi.edu/feed/"),
    ("科学", "泛科学", "https://pansci.asia/feed"),
    ("科学", "Quanta", "https://www.quantamagazine.org/feed/"),
    ("太空", "NASA", "https://www.nasa.gov/feed/"),
    ("技术", "少数派", "https://sspai.com/feed"),
    ("技术", "奇客资讯", "https://www.solidot.org/index.rss"),
    ("人文", "Aeon", "https://aeon.co/feed.rss"),
    ("人文", "Open Culture", "https://www.openculture.com/feed"),
    ("社会", "报道者", "https://www.twreporter.org/a/rss2.xml"),
    ("社会", "端传媒", "https://theinitium.com/feed/"),
    ("设计", "ArchDaily 中国", "https://www.archdaily.cn/cn/rss"),
    ("博物", "史密森尼杂志", "https://www.smithsonianmag.com/rss/latest_articles/"),
    ("游戏", "机核", "https://www.gcores.com/rss"),
]
now = datetime.now(timezone.utc)


def collect(feed):
    topic, source, url = feed
    records = []
    try:
        req = Request(url, headers={"User-Agent": "Counterflow/1.0 (+https://daizhouhao.github.io/counterflow/)"})
        with urlopen(req, timeout=15) as response:
            xml = response.read(4_000_000).strip()
        if b'<!ENTITY' in xml.upper():
            raise ValueError("unsupported XML")
        root = ElementTree.fromstring(xml)
        for node in root.findall(".//{*}item"):
            title = " ".join(unescape(node.findtext("{*}title") or "").split())
            link = (node.findtext("{*}link") or "").strip()
            if not 2 <= len(title) <= 220 or re.search(r"限时折扣|广告合作|抽奖|早报丨|会员专享|購買連結", title):
                continue
            if source == "奇客资讯" and link.startswith("//"):
                link = "https:" + link
            if not link.startswith("https://") or not urlsplit(link).hostname:
                continue
            try:
                date = parsedate_to_datetime(node.findtext("{*}pubDate") or "").astimezone(timezone.utc)
            except (TypeError, ValueError, OverflowError):
                continue
            if not now - timedelta(days=180) < date < now + timedelta(hours=1):
                continue
            records.append(dict(topic=topic, source=source, title=title, url=link, date=date.date().isoformat()))
    except Exception as exc:
        print(source, type(exc).__name__, file=sys.stderr)
    print(source, len(records), flush=True)
    return records[:16]


if __name__ == "__main__":
    path = Path(sys.argv[1])
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = [r for batch in pool.map(collect, feeds) for r in batch]
    if len({r["source"] for r in rows}) < 6:
        raise SystemExit("Not enough feeds responded. Keeping last edition.")
    if path.is_file():
        rows.extend(r for r in json.loads(path.read_text(encoding="utf8"))["items"]
                    if r["date"] >= (now - timedelta(days=60)).date().isoformat())
    unique = {}
    for record in rows:
        unique.setdefault(record["url"], record)
    items = sorted(unique.values(), key=lambda r: r["date"], reverse=True)
    data = dict(updated=now.isoformat(timespec="seconds"), items=items[:1500])
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
