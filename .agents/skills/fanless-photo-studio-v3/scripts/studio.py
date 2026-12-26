"""FANLESS Photo Studio V3. One Photoshop owner and immutable stage revisions."""
import argparse, json, hashlib, os, re, shutil, sys, time, uuid, stat, contextlib
from pathlib import Path
import xml.etree.ElementTree as ET
from quality import metadata,analyze,sheet
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
JOBS=ROOT/'jobs'
PROFILES=ROOT/'profiles'
MODES='QUICK STUDIO MASTER CREATIVE COMPETITION BATCH'.split()
RAW='.nef .nrw .dng .arw .cr2 .cr3 .orf .rw2 .raf .pef .srw'.split()
FORMATS=RAW+'.jpg .jpeg .png .tiff .tif .psd'.split()
EVENTS={'color':'com.niksoftware.cep4.ps.filter','viveza':'nikSoftware VIV2','silver':'com.niksoftware.sep2.ps','analog':'com.dxo.aep2.ps','dfine':'nikSoftware Dfine 2.0','raw':'nikSoftware SHP3RPS','output':'nikSoftware SHP3OS','hdr':'com.niksoftware.hdr2.ps.tonemapping','perspective':'dxo.PerspectiveEfex.filter.ps'}
CAPS=[20,20,15,15,15,10,5]
AXES=['光影塑造','色彩与色调','构图与引导','情绪与表达','细节与质感','技术完成度','创意与辨识度']
EDITORIAL='subject first feeling composition depth light color distractions potential technique'.split()
VIEWS='thumbnail fit detail edges artifacts decision'.split()
def check(ok,reason):
    if not ok: raise ValueError(reason)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(obj):return json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)
def write(p,v):
    p=Path(p);tmp=p.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(dump(v),encoding='utf8');os.replace(tmp,p)
def stamp():return time.strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:5]
def log(j,**v):
    with (j/'history.jsonl').open('a',encoding='utf8') as f:
        f.write(json.dumps(dict(at=stamp(),**v),ensure_ascii=False)+'\n')
def job(name):
    path=(JOBS/name).resolve()
    check(path.parent==JOBS and (path/'job.json').exists(),'无此任务')
    return path
def heads(j):return read(j/'heads.json')
def head(j,key):
    p=j/heads(j)[key];check(p.resolve().parent==j,'invalid stage');return p
def validate_files(p):
    rec=read(p/'record.json')
    for name,h in rec['hashes'].items():check(sha(p/name)==h,'文件有变动，重新渲染并复核 '+name)
    return rec
def approved(p):
    check((p/'review.json').is_file(),'必须先查看并复审 '+str(p))
    r=read(p/'review.json')
    check(r['status']=='pass' and r['record']==sha(p/'record.json'),'校样未验收或证据已变更')
    return r
def filled(d,keys):
    for k in keys:check(isinstance(d.get(k),str) and d[k].strip(),'缺少 '+k)
def config_events():
    root=Path(os.environ['ProgramFiles'])/'Common Files/Adobe/Plug-Ins/CC/DxO'
    ids={}
    for p in root.glob('*/*.config'):
        for n in ET.parse(p).iter('id'):ids[n.text]=p.name
    return ids
@contextlib.contextmanager
def exclusive():
    import msvcrt
    p=ROOT/'host.lock'
    with p.open('a+b') as f:
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:raise RuntimeError('Photoshop 正忙，先运行 status，勿重试提交')
        try:
            check(not (ROOT/'busy.json').exists(),'检测到未确认的上次操作，请核实窗口与 host.txt 后再恢复')
            yield
        finally:
            f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def run_host(payload,folder):
    from win32com.client import Dispatch
    app=Dispatch('Photoshop.Application')
    marker=ROOT/'busy.json'
    write(marker,dict(pid=os.getpid(),started=stamp(),folder=str(folder)))
    # No timeouts/retries while Photoshop is in a modal third-party filter.
    try:
        data='var q='+json.dumps(payload,ensure_ascii=True,allow_nan=False)+';\n'+(HERE/'engine.jsx').read_text(encoding='utf8')
        result=app.DoJavaScript(data)
        check(result=='FANLESS_OK','没有收到 Photoshop 完成标志')
    finally:
        report=folder/'host.txt'
        if report.is_file() and report.read_text(encoding='utf-8-sig').splitlines()[-1].startswith(('DONE','FAILED')):
            marker.unlink(missing_ok=True)
def render(j,key,ops,prev,params,points=None,tiff=False,plan=None):
    d=j/(key+'-'+stamp());d.mkdir()
    write(d/'request.json',dict(key=key,parent=prev.name if prev else None,operations=ops,plan=plan,points=points,tiff=tiff,source=params))
    actual=json.loads(dump(ops))
    for i,op in enumerate(actual):
        m=op.get('mask',{})
        if 'zone' in m:
            from regions import build
            m['regionFile']=build(prev/'photo.jpg',m['zone'],d,i)
    payload=dict(out=d.as_posix(),source=prev is None,ops=actual,tiff=tiff,**params)
    log(j,start=d.name);print(d,flush=True)
    try:
        run_host(payload,d)
        return finish(j,d)
    except BaseException as exc:
        log(j,failed=d.name,error=str(exc));raise
def finish(j,d):
    check(d.resolve().parent==j and not (d/'record.json').exists(),'不可覆盖')
    q=read(d/'request.json');key=q['key'];prev=j/q['parent'] if q['parent'] else None
    check(re.fullmatch('source|base|[A-E]',key) and d.name.startswith(key+'-'),'未知阶段')
    check((d/'host.txt').read_text(encoding='utf-8-sig').endswith('DONE'),'主程序尚未成功返回')
    if prev:
        check(prev.resolve().parent==j and (prev.name in heads(j).values() or
              ((q.get('plan') or {}).get('replaces')==heads(j).get(key) and key in heads(j)
               and validate_files(head(j,key))['parent']==prev.name)),'上游已过期')
        approved(prev)
        check(Path(q['source']['file']).resolve()==(prev/'layers.psd').resolve(),'派生文件不一致')
    else:check(not heads(j),'已存在源')
    points=q['points'];tiff=q['tiff']
    stats=analyze(d/'photo.jpg',d,points,prev)
    write(d/'technical.json',stats)
    from inspect_stage import flags
    warnings=flags(stats,read(prev/'technical.json') if prev else None)
    write(d/'checks.json',warnings)
    for flag in warnings:print('复核',flag['observation'])
    names=['checks.json','photo.jpg','layers.psd','fit.jpg','thumb.jpg','detail.png','request.json','host.txt','technical.json']
    names+=[p.name for p in d.glob('nik-*.bin')]+[p.name for p in d.glob('mask-*')]
    if tiff:names.append('print.tif')
    if (d/'difference.png').exists():names.append('difference.png')
    rec=dict(key=key,parent=prev.name if prev else None,hashes={n:sha(d/n) for n in names})
    write(d/'record.json',rec)
    h=heads(j)
    if key=='base':h={'source':h['source']}
    h[key]=d.name
    write(j/'heads.json',h)
    log(j,rendered=d.name,record=sha(d/'record.json'))
    print('待视觉复审',stats['pixels'],stats['icc'],stats.get('change'),flush=True)
    return d
def start(path,mode='STUDIO',maxpx=0,xmp=False,assume=False,acr=None,series=None,reference=False,single=False):
    check(not single or mode=="COMPETITION","--single 仅用于参赛限制")
    src=Path(path).resolve(strict=True)
    check(src.suffix.lower() in FORMATS,'输入格式暂不支持')
    check(not maxpx or maxpx>=320,'测试长边至少 320')
    check(not xmp or src.with_suffix('.xmp').is_file(),'未找到 XMP')
    check(mode!='COMPETITION' or not xmp,'参赛保守模式从原始显影开始，避免导入未经审查的 XMP')
    if acr:
        check(src.suffix.lower() in RAW and not xmp,'显影参数仅适用于无旁车的 RAW 工作副本')
        for k,v in acr.items():
            check(k in ('exposure','temperature','tint','sharpness','luminanceSmoothing','colorNoiseReduction','chromaticAberrationRC','chromaticAberrationBY','vignettingAmount','vignettingMidpoint') and type(v) in (int,float),'ACR 参数未支持')
    j=JOBS/(re.sub(r'[^\w-]','_',src.stem)[:36]+'-'+stamp());j.mkdir(parents=True)
    print('JOB',j.name,flush=True)
    for sub in ['archive','input']:(j/sub).mkdir()
    digest=sha(src)
    side=src.with_suffix('.xmp')
    archive={}
    for f in [src]+([side] if side.is_file() else []):
        dest=j/'archive'/f.name;shutil.copyfile(f,dest);dest.chmod(stat.S_IREAD)
        archive[f.name]=sha(dest);check(sha(f)==archive[f.name],'源文件改变')
        if f==src or xmp:shutil.copyfile(dest,j/'input'/f.name)
    check(archive[src.name]==digest,'源文件已变化')
    write(j/'job.json',dict(mode=mode,single=single,src=str(src),sha256=digest,archive=archive,metadata=metadata(src),test_max=maxpx,series=series,reference=reference))
    write(j/'heads.json',{})
    params=dict(file=(j/'input'/src.name).as_posix(),raw=src.suffix.lower() in RAW,max=maxpx,assume=assume,xmp=xmp,acr=acr)
    render(j,'source',[],None,params)
    return j
def validate_ops(ops,mode,j):
    check(isinstance(ops,list) and (len(ops)>0 or mode=='COMPETITION') and len(ops)<=24,'每步需要操作列表')
    for i,o in enumerate(ops):
        check('plugin' not in o or o.get('kind')=='nik','无关插件字段')
        filled(o,['name','kind'])
        k=o['kind']
        check(k in ('curves','vibrance','hue','bw','nik','blur','usm','crop','rotate','frequency','spot'),'操作未获支持')
        check('\n' not in o['name'] and '\t' not in o['name'],'图层名含换行')
        if mode=='COMPETITION':
            check(k in ('curves','vibrance','hue','bw','usm','crop','rotate'),'保守参赛限制')
        if k=='curves':
            check(o['channels'],'曲线不能为空')
            for ch,arr in o['channels'].items():
                check(ch in ('rgb','r','g','b') and 4<=len(arr)<=32 and len(arr)%2==0 and all(0<=x<=255 for x in arr) and sorted(set(arr[::2]))==arr[::2],'曲线点有误')
        if k=='bw':check(len(o['mix'])==6,'黑白六色通道')
        if k=='rotate':check(o['degrees'] in (90,180,-90),'只支持直角旋转')
        if k=='crop':
            x,y,r,b=o['box'];check(0<=x<r<=1 and 0<=y<b<=1,'裁切范围')
        if 'mask' in o:
            check(k not in ('crop','rotate','spot'),'操作不允许蒙版')
            m=o['mask'];check(sum(t in m for t in ('luma','poly','ellipse','zone'))==1 and 0<=m.get('feather',0)<=.5,'蒙版有误')
            check('regionFile' not in m,'禁止直接传入文件')
            if 'zone' in m:
                check(not any(x['kind'] in ('crop','rotate') for x in ops),'改变尺寸后先单独复核再分区')
        if k=='frequency':
            check(0.4<=o['radius']<=64 and 0<=o.get('smooth',0)<=65 and (not o.get('smooth') or o.get('mask')),'频率或局部平滑参数错误')
            check('opacity' not in o and 'blend' not in o,'频率层使用内置混合')
        if k=='spot':
            filled(o,['authorization'])
            check(1<=o['radius']<=48 and 'mask' not in o and all(len(o[key])==2 and all(0<=v<=1 for v in o[key]) for key in ['from','to']),'修补范围有误')
        if k=='nik':
            check(len(ops)==1,'每个 Nik 调用都要单独取样复核')
            plugin=o['plugin'];event=EVENTS[plugin]
            check(event in config_events(),'本机配置中缺少该事件')
            o['event']=event
            if plugin=='perspective':o['raster']=True
            if o.get('descriptor'):
                name=o['descriptor']
                check(re.fullmatch('[a-zA-Z0-9_-]+',name),'预设名称')
                p=PROFILES/'nik'/(name+'.bin');meta=read(p.with_suffix('.json'))
                check(meta['event']==event and sha(p)==meta['sha256'],'预设与插件不符')
                o['descriptor']=p.as_posix();o['preset_sha256']=meta['sha256']
            elif not o.get('ui'):check(plugin in ('silver','hdr'),'空参数结果不可靠，请使用 ui 或实测的描述符')
        if 'opacity' in o:check(0<o['opacity']<=100,'图层不透明度')
        if 'blend' in o:check(o['blend'] in ('NORMAL','SOFTLIGHT','LUMINOSITY','COLOR','SCREEN','MULTIPLY','OVERLAY'),'混合模式')
def chain(j,p):
    result=[]
    while p:
        check(p.resolve().parent==j and p not in result,'派生关系异常')
        result.append(p)
        name=read(p/'record.json')['parent'];p=j/name if name else None
    return result
def step(j,key,doc,restart=False):
    info=read(j/'job.json');check(not info['reference'],'参考图仅分析')
    mode=info['mode']
    if mode=='BATCH':
        series=ROOT/'series'/info['series'];s=read(series/'series.json')
        check(j.name in s['jobs'] and (series/'direction.json').exists(),'先审全系列')
        filled(read(series/'direction.json'),['language','exceptions'])
    h=heads(j)
    parent=key if key in h and not restart else 'source' if key=='base' else 'base'
    prev=head(j,parent);approved(prev);validate_files(prev)
    filled(doc,['intent','title'])
    check(not (info.get('single') and key not in ('base','A')),'赛事限制为一张')
    check(key=='base' or key in 'ABCDE' and len(key)==1,'分支编号')
    if mode=='QUICK':check(key in ('base','A'),'QUICK 只交付 A')
    if mode=='COMPETITION':
        if info.get('single'):filled(doc,['restriction'])
        filled(doc,['authenticity'])
        if (j/'rules.json').exists():filled(read(j/'rules.json'),['event','category','source','date','allowed','forbidden'])
    ops=json.loads(dump(doc['ops']));validate_ops(ops,mode,j)
    kinds=[o['plugin'] if o['kind']=='nik' else o['kind'] for p in chain(j,prev) for o in read(p/'request.json')['operations']]+[o.get('plugin',o['kind']) for o in ops]
    check(sum(t in ['raw','output','usm'] for t in kinds)<=1,'禁止重复锐化')
    render(j,key,ops,prev,dict(file=(prev/'layers.psd').as_posix()),doc.get('points'),doc.get('tiff',False),doc)
def review(j,key,data):
    p=head(j,key);rec=validate_files(p)
    status=data['status'];check(status in ('pass','revise','unseen'),'复核结论')
    check(data.get('revision')==p.name,'请绑定已查看的实际目录名')
    if status=='pass':
        filled(data,VIEWS)
        if key=='source':filled(data['analysis'],EDITORIAL)
        diff=read(p/'technical.json').get('change',{})
        if diff.get('mean_abs_rgb',1)==0 and not (read(j/'job.json')['mode']=='COMPETITION' and not read(p/'request.json')['operations']):
            from inspect_stage import inspect
            check(inspect(p)['full_resolution_difference']['bbox'],'全尺寸未检出变化，请回退或重试')
    else:
        filled(data,['decision']);check('scores' not in data,'未通过不得评分')
    if 'scores' in data:
        check(key not in ['base','source'] and len(data['scores'])==7 and all(type(x)==int and 0<=x<=m for x,m in zip(data['scores'],CAPS)),'评分越界')
        filled(data,['use','weakness'])
    data.update(record=sha(p/'record.json'),time=stamp())
    if (p/'review.json').exists():write(p/('review-'+stamp()+'.json'),read(p/'review.json'))
    write(p/'review.json',data);log(j,review=p.name,observation=data)
def batch(files,maxpx,assume=False):
    check(len(files)>1,'需要整组照片')
    folder=ROOT/'series'/stamp();folder.mkdir(parents=True);print(folder,flush=True)
    members=[]
    for path in files:
        j=start(path,mode='BATCH',maxpx=maxpx,series=folder.name,assume=assume)
        members.append(j.name)
        write(folder/'intake.json',members)
    sheet([(job(n).name.split('-20')[0],head(job(n),'source')/'fit.jpg') for n in members],folder/'contact.jpg')
    write(folder/'series.json',dict(jobs=members))
def profile_add(j,doc):
    filled(doc,['scope','feedback','strategy'])
    if read(j/'job.json')['reference']:
        a=approved(head(j,'source'))
        filled(doc,['tone_curve','texture','light','transfer','avoid'])
        doc['reference_analysis']=a['analysis'];doc['technical']=str(head(j,'source')/'technical.json')
    doc.update(job=j.name,at=stamp())
    PROFILES.mkdir(parents=True,exist_ok=True)
    with (PROFILES/'feedback.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(doc,ensure_ascii=False)+'\n')
def savepreset(j,key,name):
    check(re.fullmatch('[a-zA-Z0-9_-]+',name),'预设名')
    p=head(j,key);approved(p);validate_files(p);o=read(p/'request.json')['operations'][0]
    check(o['kind']=='nik' and (p/'nik-0.bin').exists(),'没有可复用参数')
    b=PROFILES/'nik'/(name+'.bin');b.parent.mkdir(parents=True,exist_ok=True)
    with b.open('xb') as f:f.write((p/'nik-0.bin').read_bytes())
    write(b.with_suffix('.json'),dict(event=o['event'],sha256=sha(b),source=p.name,notes=approved(p)['decision']))
def retune(j,key,change):
    """Recreate the last Nik smart step from its own input, retaining the old PSD."""
    from nik_tune import tune
    info=read(j/'job.json')
    check(info['mode']!='COMPETITION' and not info['reference'],'此任务禁止 Nik')
    old=head(j,key)
    rec=validate_files(old)
    check(old.name==change['revision'] and rec['key']==key and 'nik-0.bin' in rec['hashes'],'版本不匹配或缺少参数')
    last=read(old/'review.json')
    check(last['record']==sha(old/'record.json') and last['status'] in ['pass','revise'],'请先查看原来的结果')
    parent=j/rec['parent']
    check(parent.resolve().parent==j and parent.name==parent.resolve().name,'无效来源')
    approved(parent)
    validate_files(parent)
    plan=read(old/'request.json')['plan']
    op,=plan['ops']
    check(op['kind']=='nik' and not op.get('raster'),'只支持智能 Nik 末步')
    filled(change,['intent'])
    event=EVENTS[op['plugin']]
    raw=tune((old/'nik-0.bin').read_bytes(),event,change['settings'])
    name='retune-'+stamp()
    dst=PROFILES/'nik'/(name+'.bin')
    dst.parent.mkdir(parents=True,exist_ok=True)
    with dst.open('xb') as f:f.write(raw)
    write(dst.with_suffix('.json'),dict(event=event,sha256=sha(dst),change=change))
    op.update(ui=False,descriptor=name)
    plan.update(intent=change['intent'],replaces=old.name,settings=change['settings'])
    ops=json.loads(dump(plan['ops']))
    validate_ops(ops,info['mode'],j)
    log(j,retune=old.name,settings=change['settings'])
    render(j,key,ops,parent,dict(file=(parent/'layers.psd').as_posix()),plan.get('points'),plan.get('tiff',False),plan)

def host_status():
    marker=ROOT/'busy.json'
    if not marker.is_file():return ''
    try:
        data=read(marker)
        report=Path(data['folder'])/'host.txt'
        rows=report.read_text(encoding='utf-8-sig').splitlines() if report.exists() else []
        state='Photoshop 正在载入'
        for row in rows:
            fields=row.split('\t')
            if fields[0]=='WAIT_NIK':state='等待 Nik 返回 · '+fields[1]
            elif fields[0]=='RETURN_NIK':state='已返回 · '+fields[1]+' · 等待输出'
            elif fields[0]=='EDIT':state='Photoshop · '+fields[1]
            elif fields[0] in ('DOC','DONE'):state='正在保存与校验'
            elif fields[0]=='FAILED':state='处理失败，请检查日志'
        return state
    except (ValueError,KeyError,IndexError,OSError):return '正在确认 Photoshop 状态'

def status():
    print(host_status() or '无 V3 占用标记')
    if (ROOT/'busy.json').exists():print(read(ROOT/'busy.json'))
def main():
    par=argparse.ArgumentParser(description=__doc__);sub=par.add_subparsers(dest='cmd',required=True)
    sub.add_parser('status');sub.add_parser('doctor');a=sub.add_parser('finish');a.add_argument('job');a.add_argument('folder')
    a=sub.add_parser('back');a.add_argument('job');a.add_argument('key',choices=list('ABCDE')+['base']);a.add_argument('revision')
    for name in ['start' ,'reference','batch']:
        a=sub.add_parser(name);a.add_argument('file',nargs='+' if name=='batch' else None);a.add_argument('--max',type=int,default=0)
        if name=='batch':a.add_argument('--assume-srgb',action='store_true')
        else:
            a.add_argument('--mode',default='STUDIO',choices=[x for x in MODES if x!='BATCH'])
            a.add_argument('--xmp',action='store_true');a.add_argument('--assume-srgb',action='store_true');a.add_argument('--acr');a.add_argument('--single',action='store_true')
    for name in ['step','review','report','learn','preset','show','retune']:
        a=sub.add_parser(name);a.add_argument('job')
        if name in ['step','review','preset','retune']:a.add_argument('key',choices=['base','source',*'ABCDE'])
        if name=='step':a.add_argument('--restart',action='store_true')
        if name!='show':a.add_argument('document')
    args=par.parse_args();cmd=args.cmd
    if cmd=='status':return status()
    if cmd=='show':return print(dump(heads(job(args.job))))
    with exclusive():
        if cmd=='doctor':
            from win32com.client import Dispatch
            app=Dispatch('Photoshop.Application')
            print('Photoshop',app.Version,'Disk free GiB',round(shutil.disk_usage(ROOT).free/2**30,1))
            ids=config_events()
            for n,k in EVENTS.items():print(n,ids.get(k,'MISSING'))
            print(app.DoJavaScript('(app.systemInformation.match(/Camera Raw [0-9.]+/) || ["Camera Raw version not detected"])[0]'))
            return
        if cmd in ('start','reference'):return start(args.file,args.mode,args.max,args.xmp,args.assume_srgb,read(args.acr) if args.acr else None,reference=cmd=='reference',single=args.single)
        if cmd=='batch':return batch(args.file,args.max,args.assume_srgb)
        j=job(args.job)
        if cmd=='back':
            h=heads(j);old=head(j,args.key);target=j/args.revision
            check(target in chain(j,old)[1:] and read(target/'record.json')['key']==args.key,'只能恢复同分支的已复审上游')
            approved(target);validate_files(target)
            if args.key=='base':h={'source':h['source']}
            h[args.key]=target.name;write(j/'heads.json',h);log(j,rollback=old.name,to=target.name);return
        if cmd=='finish': return finish(j,j/args.folder)
        if cmd=='preset':return savepreset(j,args.key,args.document)
        document=read(args.document) if args.document!='-' else json.load(sys.stdin)
        if cmd=='step':
            check(args.key!='source','不能覆盖源显影');step(j,args.key,document,args.restart)
        if cmd=='retune':return retune(j,args.key,document)
        if cmd=='review':review(j,args.key,document)
        if cmd=='learn':profile_add(j,document)
        if cmd=='report':
            from gallery import publish
            publish(j,document)
if __name__=='__main__':
    try:main()
    except (ValueError,FileNotFoundError,RuntimeError,KeyError) as exc:
        print('FANLESS ·',exc,file=sys.stderr);sys.exit(2)
