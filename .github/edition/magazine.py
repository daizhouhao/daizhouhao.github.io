"""Typeset self-contained Chinese issues. Coordinates below run from the top."""
from datetime import date
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import random
import tempfile
from urllib.request import urlopen

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image
from pypdf import PdfReader
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as PdfFont
from reportlab.pdfgen.canvas import Canvas

W, H, X = 420, 590, 31
B = W - 2 * X
RED, INK, GRAY, PAPER = '#b82920', '#201f1d', '#635e56', '#fffdf7'
ART = {
    '2026-12-30': ('harvestlarge.jpg', .5, '彼得·勃鲁盖尔《收割者》局部，1565 年，纽约大都会艺术博物馆',
                   'https://www.metmuseum.org/art/collection/search/435809', '麦田里的午餐', 6),
    '2026-12-31': ('fox.jpg', .72, '歌川广重《王子装束榎木除夕狐火》局部，1857 年，布鲁克林博物馆',
                   "https://commons.wikimedia.org/wiki/File:Hiroshige,_New_Year%27s_Eve_Foxfires_at_the_Changing_Tree,_Oji,_1857.jpg", '除夕夜的狐火', 6),
    '2027-01-01': ('tampa.jpg', .48, '刘易斯·海因摄，坦帕雪茄厂的朗读员，1909 年，美国国会图书馆',
                   'https://www.loc.gov/resource/nclc.04521/', '车间里的朗读者', 4)
}
FONTS = {
    'Serif': ('2e61f4355afd22b801791b0df176065082423b87', '050080d9255a86808f2945bffac582b31ef32bc36411ce29563b4961670c66f9'),
    'Sans': ('2894aab31764f10f29c421bdfd2340d3b382d384', 'a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da')
}


def register(issues):
    cache = Path(os.environ.get('CF_TEMP', tempfile.gettempdir() + '/cf-fonts'))
    cache.mkdir(parents=True, exist_ok=True)
    chars = Path(__file__).read_text('utf8') + json.dumps(issues, ensure_ascii=False)
    chars = ''.join(sorted({c for c in chars if ord(c) >= 32 and c != '\ufeff'}))
    for family, (rev, digest) in FONTS.items():
        path = cache / (family + '.ttf')
        if not path.exists() or sha256(path.read_bytes()).hexdigest() != digest:
            url = f'https://raw.githubusercontent.com/google/fonts/{rev}/ofl/noto{family.lower()}sc/Noto{family}SC%5Bwght%5D.ttf'
            with urlopen(url, timeout=60) as response:
                raw = response.read()
            if sha256(raw).hexdigest() != digest:
                raise ValueError('Font checksum failed')
            path.write_bytes(raw)
        source = TTFont(path, recalcTimestamp=False)
        opts = subset.Options()
        opts.layout_features = []
        cutter = subset.Subsetter(options=opts)
        cutter.populate(text=chars)
        cutter.subset(source)
        for name, wght in ([('Body', 455), ('Head', 900)] if family == 'Serif' else [('Sans', 540)]):
            font = instantiateVariableFont(source, {'wght': wght})
            for record in font['name'].names:
                if record.nameID == 6:
                    record.string = ('NotoSC-' + name).encode(record.getEncoding())
            buffer = BytesIO()
            font.save(buffer)
            pdfmetrics.registerFont(PdfFont(name, BytesIO(buffer.getvalue())))


def width(t, f, s):
    return pdfmetrics.stringWidth(t, f, s)


def lines(text, font, size, limit):
    result = []
    for para in text.splitlines():
        while para:
            n, w = 0, 0
            for char in para:
                w += width(char, font, size)
                if w > limit + .01:
                    break
                n += 1
            if n < len(para):
                end = n
                while n > 1 and (para[n] in '、。，；！？：》】）”’%.,?!' or para[n-1] in '“‘（《【' or
                                 (para[n-1:n+1].isascii() and para[n-1:n+1].isalnum())):
                    n -= 1
                if n == 1:
                    n = end
            result.append(para[:n].rstrip())
            para = para[n:].lstrip()
    if len(result) >= 2 and len(result[-1]) < 4 and len(result[-2]) > 8:
        last = result[-2]
        for n in range(3,7):
            if last[-n] not in '，；？！、。”》）' and last[-n-1] not in '“《（' and not last[-n].isascii():
                result[-2:] = [last[:-n],last[-n:]+result[-1]]
                break
    return result


def illustration(c, day, top, height):
    """A date-seeded woodcut of ridges and reflected light, clipped by caller."""
    rng = random.Random(day)
    sky, sun, hills = rng.choice([
        ('#eadcbe', '#eb632b', ['#c49a74','#996d5a','#53264b','#282c39']),
        ('#c1d8d0', '#f9edc7', ['#86aba8','#437b80','#28565a','#0d3036']),
        ('#edbea0', '#fff4cf', ['#cb7661','#a14431','#582635','#271e2b'])])
    c.setFillColor(sky)
    c.rect(0, H-top-height, W, height, stroke=0, fill=1)
    cx = rng.uniform(90, 330)
    c.setFillColor(sun)
    c.circle(cx, H-top-height*.33, min(height*.24, 62), stroke=0, fill=1)
    for i, col in enumerate(hills):
        phase = rng.uniform(0, 7)
        pts = [(x, H-top-height*(.38+.101*i+.10*math.sin(x/93+phase)+.03*math.cos(x/29+phase)+rng.uniform(-.008,.008))) for x in range(0,W+1,2)]
        path = c.beginPath()
        path.moveTo(0,H-top-height)
        for x,y in pts:
            path.lineTo(x,y)
        path.lineTo(W,H-top-height)
        path.close()
        c.setFillColor(col)
        c.drawPath(path,stroke=0,fill=1)
    c.setLineWidth(.68)
    for i in range(95):
        y = H-top-height*(.73+i*.003)
        c.setStrokeColor(hills[1] if i%2 else hills[2])
        c.line(0,y,W,y)
        x = rng.gauss(cx, i*.18)
        c.setStrokeColor(sun)
        c.line(x-rng.random()*20,y,x+rng.random()*20,y)


def compose(d, number, path):
    day, items = d['date'], d['items']
    dt = date.fromisoformat(day)
    art = ART.get(day)
    c = Canvas(str(path), pagesize=(W,H), invariant=1, pageCompression=1,
               initialFontName='Body', lang='zh-CN')
    c.setTitle(f'逆流 · 第 {number:03} 期　{d["title"]}')
    c.setAuthor('逆流 · 每日选读')
    stamp = f'{dt:%Y.%m.%d}'
    count = len(items)+3

    def label(x, y, t, s, f='Sans', color=INK, right=False):
        if not 0 < y < H or width(t, f, s) > (x if right else W-x)+.1:
            raise ValueError(f'Overflow at {x},{y}: {t}')
        c.setFillColor(color)
        c.setFont(f,s)
        (c.drawRightString if right else c.drawString)(x,H-y,t)

    def block(x,y,rows,s,leading,f='Body',color=INK):
        for t in rows:
            label(x,y+s,t,s,f,color)
            y += leading
        return y

    def rule(y, x=X, end=W-X, col='#c5bfb1', weight=.6):
        c.setLineWidth(weight)
        c.setStrokeColor(col)
        c.line(x,H-y,end,H-y)

    def go(key,top,bottom,left=X,right=W-X):
        c.linkRect('',key,(left,H-bottom,right,H-top),relative=0,thickness=0)

    def start(key,title):
        c.bookmarkPage(key)
        c.addOutlineEntry(title,key)
        c.setFillColor(PAPER)
        c.rect(0,0,W,H,fill=1,stroke=0)
        if key != 'cover':
            label(X,30,'逆流',14,'Head',RED)
            label(X+40,29,'每日选读',9)
            label(W-X,29,f'第 {number:03} 期    /    {stamp}',9,'Sans',GRAY,True)
            rule(40,col=INK,weight=.8)
            rule(551)
            label(X,571,'返回目录' if key != 'contents' else '返回封面',10,'Sans',RED)
            go('contents' if key != 'contents' else 'cover',552,586,X,X+75)
            label(W-X,572,f'{c.getPageNumber():02}   /   {count:02}',10,'Sans',GRAY,True)

    start('cover','封面')
    c.setFillColor(RED)
    c.rect(0,H-104,W,104,fill=1,stroke=0)
    label(19,81,'逆流',75,'Head',PAPER)
    label(182,51,'每 日 选 读',13,'Sans',PAPER)
    label(182,72,'COUNTERFLOW',9,'Sans',PAPER)
    label(W-22,51,f'第 {number:03} 期',13,'Sans',PAPER,True)
    label(W-22,72,stamp,10,'Sans',PAPER,True)
    c.saveState()
    clip = c.beginPath()
    clip.rect(0,H-434,W,330)
    c.clipPath(clip,stroke=0)
    if art:
        im = Image.open(Path(__file__).parent/'art'/art[0])
        im.thumbnail((1450,1800))
        stream = BytesIO()
        im.convert('RGB').save(stream,format='JPEG',quality=90)
        scale = max(W/im.width,330/im.height)*(1.065 if 'tampa' in art[0] else 1)
        w,h = im.width*scale,im.height*scale
        c.drawImage(ImageReader(stream),(W-w)/2,H-104-h+min(h-330,max(0,h*art[1]-165)),w,h)
    else:
        illustration(c,day,104,330)
    c.restoreState()
    title = art[4] if art else d['title']
    label(26,462,'封 面 故 事' if art else '本 期 选 题',11,'Sans',RED)
    for s in range(37,15,-1):
        main = lines(title,'Head',s,W-52)
        if len(main)*s*1.16 <= 65:
            break
    block(24,469,main,s,s*1.16,'Head')
    rule(541,26,W-26,INK)
    desc = d['title'] if art else items[d['pick']-1]['title']
    label(26,566,desc,min(13,290/width(desc,'Body',1)),'Body')
    label(W-26,566,'目录  ›',12,'Sans',RED,True)
    go('p'+str(art[5]) if art else 'contents',104,540,0,W)
    go('contents',540,H,0,W)
    c.showPage()

    start('contents','本期目录')
    label(X,91,'本期目录',29,'Head')
    label(W-X,89,'CONTENTS',10,'Sans',RED,True)
    for s in range(15,9,-1):
        intro = lines(d['intro'],'Body',s,B)
        titles = [lines(row['title'],'Sans',s-1,B-40) for row in items]
        height = len(intro)*s*1.53+sum(len(t)*(s+4)+17 for t in titles)
        if height < 326:
            break
    else:
        raise ValueError('Contents exceed one page')
    y = block(X,111,intro,s,s*1.53)+20
    extra = max(0,(326-height)/len(items))
    for i,(row,t) in enumerate(zip(items,titles),1):
        rule(y)
        base = y+9+extra/2
        label(X,base+s,f'{i+2:02}',s,'Head',RED)
        block(X+36,base,t,s-1,s+4,'Sans')
        end = y+len(t)*(s+4)+17+extra
        go('p'+str(i),y,end)
        y=end
    rule(y)
    label(X,y+23,f'{count:02}',14,'Head',RED)
    label(X+36,y+23,'本周专题与今日一问',13)
    go('end',y,y+34)
    label(X,516,'封面图像',9,'Sans',RED)
    if art:
        label(X,534,art[2]+'  ↗',9,'Sans',GRAY)
        c.linkURL(art[3],(X,H-544,W-X,H-519))
    else:
        label(X,534,'《沿岸》系列　依刊期绘制的原创版画风插图',10,'Sans',GRAY)
    c.showPage()

    for i,row in enumerate(items,1):
        start('p'+str(i),row['title'])
        label(X,83,f'{i:02}',27,'Head',RED)
        label(X+47,81,row['section'],13,'Sans',RED)
        if i==d['pick']:
            label(W-X,81,'如果只读一篇',11,'Sans',RED,True)
        for step in range(36,17,-1):
            s = step/2
            size = min(26,s*1.58)
            tt = lines(row['title'],'Head',size,B)
            # Prefer a semantic break when a two-line headline has a comma.
            if len(tt)==2 and '，' in row['title']:
                a,b = row['title'].split('，',1)
                if a and b and max(width(k,'Head',size) for k in (a+'，',b)) <= B:
                    tt = [a+'，',b]
            body = lines(row['body'],'Body',s,B)
            why = lines(row['why'],'Body',s*.89,B-14)
            src = [(lines(name,'Sans',10.5,B-22),url) for name,url in row['links']]
            src_y = 539-sum(len(t)*15+5 for t,url in src)
            bottom = 103+len(tt)*size*1.29+18+len(body)*s*1.66+20+len(why)*s*1.45
            if bottom < src_y-18:
                break
        else:
            raise ValueError('Article too long for one page: '+row['title'])
        y = block(X,103,tt,size,size*1.29,'Head')+18
        y = block(X,y,body,s,s*1.66)+20
        end = block(X+14,y,why,s*.89,s*1.45,'Body','#524738')
        c.setLineWidth(2)
        c.setStrokeColor(RED)
        c.line(X+1,H-y-3,X+1,H-end+4)
        rule(src_y-10)
        y = src_y
        for t,url in src:
            label(X,y+11,'↗',11,'Sans',RED)
            end = block(X+19,y,t,10.5,15,'Sans',GRAY)+5
            c.linkURL(url,(X,H-end+2,W-X,H-y+2))
            y = end
        c.showPage()

    start('end','本周专题与今日一问')
    label(X,87,'本周专题',13,'Sans',RED)
    y = block(X,104,lines(d['series'],'Body',16,B),16,26)
    rule(y+22,col=INK)
    label(X,y+61,'今日一问',13,'Sans',RED)
    for s in range(24,11,-1):
        question = lines(d['question'],'Head',s,B)
        if y+80+len(question)*s*1.55 < 490:
            break
    else:
        raise ValueError('Closing text exceeds one page')
    block(X,y+80,question,s,s*1.55,'Head')
    label(X,530,'逆流    /    AI 选编',11,'Sans',GRAY)
    label(W-X,530,'往期归档  ↗',11,'Sans',RED,True)
    c.linkURL('https://daizhouhao.github.io/counterflow/archive.html',(W-130,H-542,W-X,H-508))
    c.showPage()
    c.save()
    pdf = PdfReader(path)
    if len(pdf.pages) != count:
        raise ValueError('Unexpected page count')
    clean = lambda t: ''.join(t.split())
    for i,row in enumerate(items,2):
        page = pdf.pages[i]
        text = clean(page.extract_text())
        urls = [a.get_object().get('/A',{}).get('/URI') for a in page['/Annots']]
        if not all(clean(row[k]) in text for k in ('title','body','why')) or not all(u in urls for _,u in row['links']):
            raise ValueError('PDF verification failed: '+row['title'])


def publish(issues,base):
    pending = [(i,d) for i,d in enumerate(issues,1) if not (base/d['date']/'issue.pdf').is_file()]
    if pending:
        register([d for _,d in pending])
    for i,d in pending:
        dest = base/d['date']/'issue.pdf'
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as work:
            tmp = Path(work)/'issue.pdf'
            compose(d,i,tmp)
            tmp.replace(dest)
