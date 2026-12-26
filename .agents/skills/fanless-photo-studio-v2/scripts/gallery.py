"""Build an offline, versioned portfolio from reviewed files only."""
from studio import *
from share import share
from html import escape
from urllib.parse import quote
from PIL import Image
import numpy as np

def label(p):
    q=read(p/'request.json')
    return q['plan']['title'] if q.get('plan') else '原始显影'
def e(t):return escape(str(t),quote=True)
def publish(j,doc):
    info=read(j/'job.json');h=heads(j);keys=sorted(set(h)-{'base','source'})
    min_count=1 if info['mode']=='QUICK' or info.get('single') else 3
    check('base' in h and len(keys)>=min_count and set('ABC'[:min_count])<=set(keys),'独立方案不足')
    check(not info['reference'],'参考图不交付')
    filled(doc,['pick','why','comparison','remaining','title'])
    pick=doc['pick'];check(pick in keys,'推荐版不存在')
    for name,digest in info['archive'].items():
        check(sha(j/'archive'/name)==digest,'存档完整性校验失败')
    check(sha(info['src'])==info['sha256'],'原始引用已变化，请核实原件')
    src=head(j,'source');base=head(j,'base')
    validated=set();images=[];approaches=set();notes={}
    for key in keys:
        p=head(j,key);seq=chain(j,p)
        check(base in seq and seq[-1]==src,'必须从同一校正版本派生')
        branch=seq[:seq.index(base)]
        check(all(read(t/'record.json')['key']==key for t in branch),'版本串联')
        if info['mode']=='MASTER':check(len(branch)>=2,'MASTER 至少进行两轮有目的的创作与复审')
        for v in seq:
            if v not in validated:validate_files(v);approved(v);validated.add(v)
        scores=approved(p).get('scores')
        check(scores and len(scores)==7,'缺少实际复核评分 '+key)
        # Reject cosmetic-only clones, leave the artistic judgement to the reviewer.
        layout=[(o['kind'],o.get('plugin'),o.get('mask'),o.get('box'),o.get('blend')) for v in reversed(branch) for o in read(v/'request.json')['operations']]
        signature=json.dumps(layout,sort_keys=True)
        check(info['mode']=='COMPETITION' or signature not in approaches,'不同方案应有构图、局部路径或技法差异')
        approaches.add(signature)
        a=np.asarray(Image.open(p/'fit.jpg').resize((120,80)),float)
        for b in images:check(info['mode']=='COMPETITION' or abs(a-b).mean()>.5,'预览高度重复，需复核方案')
        images.append(a)
        notes[key]=[o['name'] for v in reversed(seq) for o in read(v/'request.json')['operations']]
    out=j/('delivery-'+stamp());out.mkdir()
    def path(p,n):return '../'+quote(p.name)+'/'+quote(n)
    sheet([('01 / 原始显影',src/'fit.jpg'),('BASE / 共同底稿',base/'fit.jpg'),*[(k+' / '+label(head(j,k)),head(j,k)/'fit.jpg') for k in keys]],out/'contact.jpg')
    sheet([(k+'  '+label(head(j,k)),head(j,k)/'fit.jpg') for k in keys],out/'styles.jpg')
    pages=[];tabs=[];data=[];report={'versions':{},'choice':doc,'axes':AXES,'maximum':CAPS,'mode':info['mode'],'sha256':info['sha256']}
    for k in ['source','base',*keys]:
        p=head(j,k);r=approved(p);tech=read(p/'technical.json');caption=label(p);rating=r.get('scores')
        data.append(dict(src=path(p,'fit.jpg'),full=path(p,'photo.jpg'),title=caption,pixels=tech['pixels']))
        tabs.append(f'<button data-i="{len(data)-1}">{e(caption) if k not in keys else k+"　"+e(caption)}</button>')
        if k not in keys:continue
        report['versions'][k]={'title':caption,'scores':rating,'total':sum(rating),'operations':notes[k],'review':r,'revision':p.name}
        sheet([('原始显影',src/'fit.jpg'),(k+'  '+caption,p/'fit.jpg')],out/(k+'-before-after.jpg'))
        shared=k+'-sRGB.jpg'
        share(p/'photo.jpg',out/shared)
        report['versions'][k]['share_sha256']=sha(out/shared)
        distribution=''.join(f'<li>{n} <b>{s} / {cap}</b></li>' for n,s,cap in zip(AXES,rating,CAPS))
        links=''.join(f'<a href="{path(p,n)}">{txt} ↗</a>' for n,txt in [('photo.jpg','含元数据 JPEG'),('layers.psd','分层 PSD'),('detail.png','100% 切片'),('technical.json','检测值'),('host.txt','图层核验'),('print.tif','TIFF')] if (p/n).exists())
        seq=chain(j,p)
        record=''.join(f'<p><a href="{path(v,"request.json")}">{e(label(v))} · 参数</a>　<a href="{path(v,"review.json")}">复核</a></p>' for v in reversed(seq))
        pages.append(f"""<article><a href="{path(p,'photo.jpg')}"><img loading="lazy" src="{path(p,'fit.jpg')}" alt="{e(caption)}"></a>
        <h2>{k}　{e(caption)}<span>{sum(rating)}<small> / 100</small></span></h2><p>{e(r['decision'])}</p>
        <p>适合{e(r['use'])}。{e(r['weakness'])}</p><details><summary>检查结果与评分</summary>
        <ul>{distribution}</ul><p>{e(' '.join(r[v] for v in VIEWS[:-1]))}</p><p>{e(' → '.join(notes[k]))}</p>{record}</details>
        <nav><a href="{shared}">分享 JPEG ↗</a>{links}<a href="{k}-before-after.jpg">前后对照 ↗</a></nav></article>""")
    rules='非参赛流程。'
    if info['mode']=='COMPETITION':
        rules='保守真实性流程，具体赛事与类别规则尚未核对。' if not (j/'rules.json').exists() else '赛事核对记录见 rules.json，投稿前复核。'
        if (j/'rules.json').exists():report['rules']=read(j/'rules.json')
    src_review=approved(src)['analysis'];report['analysis']=src_review
    write(out/'review.json',report)
    exif=info['metadata']['exif']
    headnote='　·　'.join(exif[k] for k in ['Image Model','EXIF LensModel','EXIF ExposureTime'] if k in exif)
    warning='缩尺验证稿　' if info['test_max'] else ''
    content=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(doc['title'])}　/　FANLESS</title><style>
*{{box-sizing:border-box}}body{{margin:0 auto;padding:3vw;max-width:1600px;background:#151618;color:#e7e4de;font:16px/1.8 'Microsoft YaHei',sans-serif}}header,nav,footer{{display:flex;align-items:center;gap:15px;flex-wrap:wrap}}header{{justify-content:space-between;border-bottom:1px solid #454647;padding-bottom:12px}}header b,small,footer{{font:12px/1.7 Arial,sans-serif;letter-spacing:1.7px;color:#bebaaf}}h1{{font:normal clamp(34px,5vw,74px) SimSun,serif;margin:.65em 0 .3em}}p{{max-width:76ch;color:#c2c0bc}}nav{{margin:20px 0}}a,summary{{color:#e3c69e;text-decoration:none;cursor:pointer;font-size:14px}}button{{font:inherit;cursor:pointer;color:#ddd;background:transparent;padding:5px 10px;border:1px solid #555}}button[aria-pressed=true],button:hover{{color:#151618;background:#e7e4de}}img{{display:block;width:100%;height:auto}}#view{{position:relative;background:#0b0c0d;overflow:hidden}}#under{{position:absolute;inset:0;clip-path:inset(0 50% 0 0)}}#line{{position:absolute;background:white;top:0;bottom:0;left:50%;width:1px}}input{{width:100%;accent-color:#eac597}}#cards{{display:grid;gap:2.4vw;grid-template-columns:repeat(auto-fit,minmax(min(100%,345px),1fr))}}article{{padding:24px 0;border-top:1px solid #454647}}h2{{font-weight:400;font-size:22px}}span,b{{float:right;color:#edd4ac}}ul{{padding:0;list-style:none}}footer{{border-top:1px solid #454647;padding:22px 0}}details p{{font-size:14px}}@media(max-width:700px){{body{{padding:5vw}}header,nav{{gap:8px}}button{{font-size:14px}}}}
</style><header><b>FANLESS　 /　 PHOTO STUDIO V2</b><small>{warning}{e(info['mode'])}　 /　{e(info['metadata']['filename'])}</small></header>
<h1>{e(doc['title'])}</h1><small>{e(headnote)}</small><nav id="tabs">{''.join(tabs)}</nav>
<div id="view"><a id="full"><img id="over" alt="所选画面"></a><img id="under" alt="共同底稿" style="pointer-events:none"><i id="line"></i></div>
<input type="range" id="mix" min="0" max="100" value="0" aria-label="底稿占比"><small id="hint"></small>
<h2>首选　{pick}　{e(label(head(j,pick)))}</h2><p>{e(doc['why'])}</p><p>{e(doc['comparison'])} {e(doc['remaining'])}</p>
<nav><a href="contact.jpg">全组联排 ↗</a><a href="styles.jpg">风格对比 ↗</a><a href="{path(base,'layers.psd')}">共同底稿 PSD ↗</a><a href="{path(base,'photo.jpg')}">底稿 JPEG ↗</a><a href="../job.json">原件记录 ↗</a><a href="../history.jsonl">编辑日志 ↗</a><a href="review.json">评审数据 ↗</a></nav>
<div id="cards">{''.join(pages)}</div><footer>{e(rules)} 评分仅供内部创作比较。原像素复核采用局部取样。本页仅供本地审阅，完整文件可含序列号、路径和拍摄信息。分享 JPEG 去除 EXIF、XMP 和 IPTC，保留 ICC。匿名投稿仍需检查画面、文件名和比赛规定。</footer>
<script>const shots={json.dumps(data,ensure_ascii=False).replace('<',chr(92)+'u003c')};
const $=id=>document.getElementById(id),slider=$('mix'),tabs=[...document.querySelectorAll('button')];
function mix(){{$('under').style.clipPath='inset(0 '+(100-slider.value)+'% 0 0)';$('line').style.left=slider.value+'%';$('line').hidden=slider.value==0||slider.value==100}}
function choose(i){{let s=shots[i],same=i>1&&String(s.pixels)==String(shots[1].pixels);$('over').src=s.src;$('full').href=s.full;$('under').src=shots[1].src;slider.hidden=!same;slider.value=0;mix();$('hint').textContent=(same?'拖动滑杆比较左侧底稿与右侧成片。':'')+s.title+'　'+s.pixels.join(' × ')+'　点击查看全尺寸';tabs.forEach((t,k)=>t.setAttribute('aria-pressed',k===i))}}
tabs.forEach((t,i)=>t.onclick=()=>choose(i));slider.oninput=mix;choose({keys.index(pick)+2})</script></html>"""
    (out/'index.html').write_text(content,encoding='utf8')
    for link in set(re.findall(r'(?:href|src)="([^"]+)"',content)):
        from urllib.parse import unquote
        z=(out/unquote(link)).resolve()
        check(z.is_relative_to(j) and z.is_file(),'缺少本地交付文件 '+link)
    log(j,delivery=out.name,chosen=pick,review_sha256=sha(out/'review.json'))
    print(out/'index.html')
