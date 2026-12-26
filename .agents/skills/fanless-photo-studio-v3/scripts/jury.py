"""Randomized, metadata-free judging packets. Keep keys in the local workspace."""
import json, secrets, sys
from pathlib import Path
from PIL import Image
from studio import ROOT,head,heads,approved,validate_files,write,read,sha,stamp,check,filled,CAPS

def prepare(job):
    job=Path(job).resolve()
    keys=sorted(set(heads(job))&set('ABCDE'))
    check(len(keys)>=2,'需要至少两版可比较的校样')
    secrets.SystemRandom().shuffle(keys)
    desk=ROOT/'jury'/stamp()
    packet=desk/'proofs'
    packet.mkdir(parents=True)
    codes={}
    for i,k in enumerate(keys):
        p=head(job,k)
        check('scores' in approved(p),'待评审分支需有完整内部评分')
        validate_files(p)
        code='P%02d'%(i+1)
        files={}
        for src,suffix in [('thumb.jpg','small'),('fit.jpg','view'),('detail.png','detail')]:
            path=packet/(code+'-'+suffix+'.png')
            with Image.open(p/src) as im:
                im=im.convert('RGB')
                im.info.clear()
                im.save(path)
            files[path.name]=sha(path)
        codes[code]=dict(branch=k,revision=p.name,images=files)
    write(desk/'key.json',dict(job=str(job),codes=codes))
    return packet

def submit(packet,ballot):
    packet=Path(packet).resolve()
    desk=packet.parent
    check(desk.parent==(ROOT/'jury').resolve() and packet.name=='proofs','评审目录不匹配')
    key=read(desk/'key.json')
    codes=key['codes']
    filled(ballot,['reviewer','reason'])
    check(set(ballot['ratings'])==set(codes) and ballot['pick'] in codes,'漏评或编号错误')
    rows={}
    for code,meta in codes.items():
        for f,digest in meta['images'].items():
            check(sha(packet/f)==digest,'校样已被修改')
        p=head(Path(key['job']),meta['branch'])
        check(p.name==meta['revision'],'版本已更新，重新出题')
        validate_files(p)
        prior=approved(p)
        verdict=ballot['ratings'][code]
        filled(verdict,['strength','risk','detail'])
        score=verdict['scores']
        check(len(score)==len(CAPS) and all(type(v)==int and 0<=v<=cap for v,cap in zip(score,CAPS)),'七项评分范围错误')
        rows[code]=dict(branch=meta['branch'],revision=p.name,total=sum(score),
                       studio_total=sum(prior['scores']),review=verdict)
    record=dict(pick=codes[ballot['pick']]['branch'],reviewer=ballot['reviewer'],
                reason=ballot['reason'],results=rows)
    with (desk/'verdict.json').open('x',encoding='utf8') as f:
        json.dump(record,f,ensure_ascii=False,indent=2)
    return record

if __name__=='__main__':
    if sys.argv[1]=='prepare':print(prepare(sys.argv[2]))
    elif sys.argv[1]=='submit':print(json.dumps(submit(sys.argv[2],read(sys.argv[3])),ensure_ascii=False))
    else:raise SystemExit('prepare JOB_PATH | submit PACKET BALLOT.json')
