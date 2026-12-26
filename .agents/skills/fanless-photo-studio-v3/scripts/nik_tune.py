"""Derive a new local Nik 5 preset from a verified, recorded filter. No factory data included."""
import base64
import json
import re
import argparse
from studio import PROFILES, EVENTS, read, sha, check, write

def unpack(raw):
    check(raw[:4]==bytes([0,0,0,16]),'不支持的描述符版本')
    fields=[]
    for tag in [b'confTEXT',b'parsTEXT']:
        check(raw.count(tag)==1,'此滤镜不是已验证的 Nik 5 双字段结构')
        at=raw.index(tag)+8
        n=int.from_bytes(raw[at:at+4],'big')
        end=at+4+2*n
        check(n<1000000 and end<=len(raw),'参数长度异常')
        text=raw[at+4:end].decode('utf-16-be')
        check(text.endswith(chr(0)),'参数未结束')
        fields.append((at,end,base64.b64decode(text[:-1],validate=True)))
    check(fields[0][1]<=fields[1][0] and fields[0][2]==fields[1][2],'参数字段不一致')
    return json.loads(fields[0][2].rstrip(bytes([0]))),fields

def tune(raw, event, params):
    cfg,fields=unpack(raw)
    check(event.encode('ascii') in raw and params,'缺少原始事件或参数')
    def number(k,lo,hi):
        v=params[k]
        check(type(v) in (int,float) and lo<=v<=hi,'参数范围 '+k)
        return v
    if event==EVENTS['viveza']:
        check(set(params)=={'x','y','radius','brightness'},'需要单点位置、半径和亮度')
        local,=cfg['LocalParameters']
        point,=local['Geometry']['PositiveControlPoints']
        check(cfg['LocalParametersActive'] and not local['Options']['Disabled'] and
              point['RadiusUnit']=='normalizedByDiagonal' and 'VivezaBrightness' in local['Corrections'],'需要本机启用的单控制点样本')
        point['Center']=[number(k,0,1) for k in ['x','y']]
        point['Radius']=number('radius',.01,.45)
        local['Corrections']['VivezaBrightness']=number('brightness',-80,80)
    elif event==EVENTS['color']:
        check(set(params)=={'strength'},'仅支持古典柔焦强度')
        single,=cfg['ColorEfexParams']
        f=single['ClassicalSoftFocus']
        check(not f['DisableFilter'] and 'strength' in f and cfg['ColorEfexActive'],'需要已启用的柔焦')
        f['strength']=number('strength',0,1)
    else:raise ValueError('未验证的配置')
    packed=base64.b64encode(json.dumps(cfg,ensure_ascii=False,indent=4,allow_nan=False).encode()+b'\n\x00')
    replacement=(len(packed)+1).to_bytes(4,'big')+(packed.decode()+chr(0)).encode('utf-16-be')
    for start,end,_ in reversed(fields):raw=raw[:start]+replacement+raw[end:]
    check(unpack(raw)[0]==cfg,'参数写入未通过回读')
    return raw

def derive(src,dst,settings):
    check(all(re.fullmatch('[a-zA-Z0-9_-]+',s) for s in [src,dst]),'名称不合法')
    a,b=[PROFILES/'nik'/(s+'.bin') for s in [src,dst]]
    meta=read(a.with_suffix('.json'))
    check(sha(a)==meta['sha256'] and not b.with_suffix('.json').exists(),'源配置已改动或目标已存在')
    raw=tune(a.read_bytes(),meta['event'],settings)
    with b.open('xb') as out:out.write(raw)
    write(b.with_suffix('.json'),dict(event=meta['event'],sha256=sha(b),source=src,
        source_sha256=meta['sha256'],settings=settings))
    return b

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('target')
    parser.add_argument('settings',help='JSON 文件')
    args=parser.parse_args()
    print(derive(args.source,args.target,read(args.settings)))
