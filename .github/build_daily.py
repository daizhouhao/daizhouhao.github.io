"""Build the public reading pages from reviewed issue data. No network access."""
from datetime import date
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

root = Path(__file__).resolve().parents[1] / "daily"


def check(obj, fields):
    if not isinstance(obj, dict) or set(obj) != set(fields.split()):
        raise ValueError("Unexpected or missing fields")
    for key, value in obj.items():
        if key == "articles":
            continue
        if not isinstance(value, str) or not value.strip() or len(value) > 1800:
            raise ValueError(key)
        if any(marker in value for marker in ("<Cite", "MemoryCite", ".url.uri", "chatgpt.com/", "file://", "@")):
            raise ValueError("Review private data or unresolved references")


def read(path):
    data = json.loads(path.read_text(encoding="utf8"))
    check(data, "date volume theme english intro articles")
    if date.fromisoformat(data["date"]).isoformat() != path.stem:
        raise ValueError(path)
    items = data["articles"]
    if not isinstance(items, list) or len(items) != 3:
        raise ValueError("Expected three articles")
    for item in items:
        check(item, "title zh author source published level minutes url lead note")
        u = urlsplit(item["url"])
        if u.scheme != "https" or not u.hostname or u.username or u.password:
            raise ValueError("Use a direct HTTPS source")
    if len({a['url'] for a in items}) != 3:
        raise ValueError("Duplicate sources")
    return data


def article(item, number):
    a = {k: escape(v) for k, v in item.items()}
    kind = "主读" if number == 1 else "备选"
    return f"""<article>
<div class="tag">0{number}　{kind}　·　{a['source']}</div>
<h2 lang="en"><a href="{a['url']}">{a['title']}</a></h2>
<h3>{a['zh']}</h3>
<div class="meta">{a['author']}<br>{a['published']} · {a['level']} · 约 {a['minutes']} 分钟</div>
<p lang="en">{a['lead']}</p>
<p>{a['note']}</p>
<a class="source" href="{a['url']}">阅读原文 ↗</a>
</article>"""


def render(issue, prefix):
    d = {k: escape(v) for k, v in issue.items() if k != 'articles'}
    stories = "\n".join(article(v, i) for i, v in enumerate(issue["articles"], 1))
    return f"""<!doctype html>
<html lang="zh-CN"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{d['theme']} · The Curious Mind · {d['date']}</title>
<meta name="description" content="{d['intro']}">
<link rel="canonical" href="https://daizhouhao.github.io/daily/{d['date']}/">
<link rel="stylesheet" href="{prefix}../style.css">
<link rel="stylesheet" href="{prefix}reading.css">
</head><body><main>
<header class="mast"><a href="{prefix}../">← 站点目录</a><a href="{prefix}archive.html">往期目录 ↗</a></header>
<section class="edition">
<div class="tag">每日英文思想阅读　·　<a href="{prefix}{d['date']}/">{d['date']}</a>　·　Vol. {d['volume']}</div>
<h1 lang="en">The Curious Mind</h1>
<h2>{d['theme']}</h2>
<em lang="en">{d['english']}</em>
<p>{d['intro']}</p>
</section>
{stories}
<footer><a href="{prefix}">最新一期</a>　/　<a href="{prefix}archive.html">往期目录</a>　/　<a href="{prefix}../">站点目录</a></footer>
</main></body></html>
"""


def write(path, content):
    path.parent.mkdir(exist_ok=True)
    path.write_text(content, encoding="utf8", newline="\n")


issues = [read(p) for p in sorted((root / 'issues').glob('*.json'), reverse=True)]
if not issues:
    raise ValueError("No issues to publish")
links = []
for data in issues:
    day = data['date']
    page = root / day / "index.html"
    if data is issues[0] or not page.exists():
        write(page, render(data, '../'))
    links.append(f'<a href="./{day}/"><div><p>{day}</p><h2>{escape(data["theme"])}</h2></div></a>')
write(root / 'index.html', render(issues[0], './'))
write(root / 'archive.html', f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>往期目录 · The Curious Mind</title>
<link rel="stylesheet" href="../style.css"><link rel="stylesheet" href="reading.css">
</head><body><main>
<header class="mast"><a href="../">← 站点目录</a><a href="./">最新一期 ↗</a></header>
<section class="edition"><div class="tag">往期目录</div><h1 lang="en">The Curious Mind</h1></section>
<nav class="directory">{''.join(links)}</nav></main></body></html>
""")
