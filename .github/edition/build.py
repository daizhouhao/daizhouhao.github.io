"""Generate a static daily with permanent dates. Run from anywhere in this checkout."""
import json, sys, re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from html import escape as e
from xml.etree import ElementTree as ET
from email.utils import formatdate
from calendar import timegm
from magazine import publish

base = Path(__file__).resolve().parents[2] / 'counterflow'
host = 'https://daizhouhao.github.io/counterflow/'
sections = ['当下', '每周深读', '陌生世界', '编辑私藏']


def valid(ok, reason):
    if not ok:
        raise ValueError(reason)


def fields(obj, keys):
    valid(isinstance(obj, dict) and set(obj) == set(keys.split()), keys)


def check(d, day):
    fields(d, 'date title pick intro series question items')
    valid(date.fromisoformat(day).isoformat() == d['date'] == day, 'date')
    valid(1 <= len(d['items']) <= 6 and type(d['pick']) is int and 1 <= d['pick'] <= len(d['items']), 'pick')
    texts = [d['title'],d['intro'],d['series'],d['question']]
    urls = set()
    for row in d['items']:
        fields(row, 'section title body why links')
        valid(row['section'] in sections and 1 <= len(row['links']) <= 4, 'section or links')
        texts.extend([row['title'],row['body'],row['why']])
        for label, link in row['links']:
            texts.append(label)
            u = urlsplit(link)
            valid(u.scheme == 'https' and u.hostname and not u.username and not u.password and
                  not re.search(r'[\s<>"\\]', link) and link not in urls, link)
            urls.add(link)
    valid(all(isinstance(t,str) and t.strip() and len(t)<550 for t in texts), 'empty or too long')


def write(path, content):
    path.parent.mkdir(exist_ok=True, parents=True)
    if not path.exists() or path.read_text(encoding='utf8') != content:
        path.write_text(content, encoding='utf8', newline='\n')


def page(title, body, active, prefix, canonical):
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{e(title)} · 逆流</title>
<link rel="canonical" href="{host}{canonical}">
<link rel="icon" href="{prefix}mark.svg">
<link rel="stylesheet" href="{prefix}style.css">
<link rel="stylesheet" href="{prefix}reader.css">
<link rel="alternate" type="application/rss+xml" title="逆流 · 每日选读" href="{prefix}rss.xml">
<script defer src="{prefix}app.js"></script></head>
<body><header><div class="wrap top">
<a class="brand" href="{prefix}index.html"><img alt="" width="39" src="{prefix}mark.svg">逆流</a>
<nav><a class="{'on' if active=='issue' else ''}" href="{prefix}index.html">最新一期</a>
<a class="{'on' if active=='archive' else ''}" href="{prefix}archive.html">往期归档</a>
<button id="bookmarks">我的收藏</button></nav>
<a class="outline" href="{prefix}rss.xml" title="复制链接到 RSS 阅读器订阅"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 4a16 16 0 0 1 16 16M4 11a9 9 0 0 1 9 9"/><circle cx="5" cy="19" r="1.5" fill="currentColor"/></svg> RSS</a>
</div></header>
<main class="wrap">{body}</main>
<dialog><div class="line"><h2>我的收藏</h2><button id="close" aria-label="关闭">×</button></div>
<p>收藏只保存在当前浏览器。</p><div id="saved"></div></dialog>
<footer class="wrap"><span>逆流　 /　 每日选读</span><span>由 AI 选编 · 点击来源查阅原文</span></footer></body></html>
'''


def render(d, number, p, previous):
    day = d['date']
    dt = date.fromisoformat(day)
    label = f'{dt.year} 年 {dt.month} 月 {dt.day} 日　星期{"一二三四五六日"[dt.weekday()]}'
    toc, rows = '', ''
    for n, row in enumerate(d['items'], 1):
        title = e(row['title'])
        idx = sections.index(row['section'])
        toc += f'<a href="#p{n}"><span>{n:02}</span>{title}</a>'
        links = ''.join(f'<a href="{e(link)}" target="_blank" rel="noopener noreferrer">{e(name)} ↗</a>' for name,link in row['links'])
        rows += f'''<article id="p{n}" data-key="{day}/#p{n}">
<span class="no">{n:02}</span><div class="copy"><div class="meta t{idx}">{row['section']}</div>
<h3>{title}</h3><p>{e(row['body'])}</p><p class="why">{e(row['why'])}</p>
<div class="links">{links}</div></div>
<button class="save" aria-label="收藏《{title}》" title="收藏" aria-pressed="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="M6 4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v17l-6-4-6 4Z"/></svg></button>
</article>'''
    prev = f'<a href="{p}{previous}/index.html">← 上一期</a>' if previous else '<span>创刊号</span>'
    pdf = f'{p}{day}/issue.pdf'
    return page(day+' · '+d['title'], f'''
<div class="edition"><div class="editionBar">
<a href="{p}{day}/" title="本期永久链接">第 {number:03} 期　{day}</a>
<div><a id="pdf" href="{pdf}" target="_blank" rel="noopener">打开 PDF ↗</a>
<a download="逆流-{day}.pdf" href="{pdf}">下载</a>
<button id="mode" hidden>文字版</button></div></div>
<section id="reader" aria-label="在线阅读" hidden>
<div class="shelf">
<h2>{e(d['title'])}</h2>
<div class="chapters"><a href="#cover">封面</a><a href="#contents">本期目录</a>
{toc}<a href="#end">本周专题与今日一问</a></div>
<div class="fine">{prev}<a href="{p}archive.html">全部往期 →</a></div>
</div>
<div class="desk">
<div class="controls"><button id="back" aria-label="上一页">‹</button>
<select id="jump" aria-label="跳转到指定页面"></select>
<span id="folio" aria-live="polite"></span>
<button id="forward" aria-label="下一页">›</button>
<button id="zoom" aria-pressed="false">放大</button>
<button id="keep" hidden aria-pressed="false">收藏</button></div>
<div id="sheet"><div id="paper">正在排版…</div></div>
<div id="sources"></div>
</div>
</section>
<p id="notice" hidden>在线翻页暂不可用。可打开上方 PDF，或继续阅读文字版。</p>
</div>
<script type="module" src="{p}reader.js?v=2"></script>
<div id="textIssue">
<section class="hero"><div id="date">{label}</div>
<h1>今天，读点别的。</h1><p>第 {number:03} 期　/　{e(d['title'])}</p></section>
<div class="columns"><section>
<div class="line"><h2>本期选读 <small>共 {len(d['items'])} 篇</small></h2><a class="perma" href="{p}{day}/index.html">本期永久链接 ↗</a></div>
<div class="list">{rows}</div>
<div class="question"><b>今天留一个问题</b><p>{e(d['question'])}</p></div>
<div class="line bottom">{prev}<a href="{p}archive.html">查看全部往期 →</a></div>
</section><aside><div class="pick"><h3>如果只读一篇</h3>
<a href="#p{d['pick']}">{e(d['items'][d['pick']-1]['title'])} ↓</a><p>{e(d['intro'])}</p></div>
<div class="toc"><h3>本期目录</h3>{toc}</div><div class="series"><h3>本周专题</h3>{e(d['series'])}</div>
</aside></div></div>''','issue',p,day+'/')


def build():
    issues = []
    for f in sorted((base/'issues').glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8-sig'))
        check(d,f.stem)
        issues.append(d)
    valid(issues,'no issues')
    publish(issues,base)
    channel = ET.Element('rss', version='2.0')
    ch = ET.SubElement(channel, 'channel')
    for tag, value in [('title','逆流 · 每日选读'),('link',host),('description','从陌生的生活和重要的变化里读懂世界。')]:
        ET.SubElement(ch,tag).text=value
    cards = ''
    for i,d in reversed(list(enumerate(issues))):
        day=d['date']
        prev=issues[i-1]['date'] if i else None
        write(base/day/'index.html',render(d,i+1,'../',prev))
        if i==len(issues)-1:
            write(base/'index.html',render(d,i+1,'',prev))
        titles=' · '.join(row['title'] for row in d['items'])
        cards+=f'<a class="card" href="{day}/index.html"><time>{day}　/　第 {i+1:03} 期</time><h2>{e(d["title"])} →</h2><p>{e(titles)}</p></a>'
        if i>=len(issues)-30:
            item=ET.SubElement(ch,'item')
            ET.SubElement(item,'enclosure',url=host+day+'/issue.pdf',
                          length=str((base/day/'issue.pdf').stat().st_size),type='application/pdf')
            for tag, value in [('title',day+' · '+d['title']),('link',host+day+'/'),('guid',host+day+'/'),
                               ('pubDate',formatdate(timegm(date.fromisoformat(day).timetuple()),usegmt=True)),
                               ('description',e(titles))]:
                ET.SubElement(item,tag).text=value
    write(base/'rss.xml',ET.tostring(channel,encoding='utf-8',xml_declaration=True).decode()+'\n')
    write(base/'archive.html',page('往期归档',f'''<section class="hero"><div id="date">共 {len(issues)} 期</div><h1>往期归档</h1>
<input type="search" aria-label="搜索往期" placeholder="搜索日期、主题或文章标题"></section>
<section id="archive">{cards}</section><p id="empty" hidden>没有找到匹配的期刊。</p>''','archive','','archive.html'))
    print('Built',len(issues),'issues. Latest:',issues[-1]['date'])


if __name__=='__main__':
    build()
