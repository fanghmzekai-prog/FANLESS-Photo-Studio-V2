"""Local reference cards. Import only user-authorized files. Seed downloads require an explicit command."""
from pathlib import Path
from io import BytesIO
import argparse,hashlib,json,sys
import numpy as np
from PIL import Image,ImageOps,ImageCms
from studio import PROFILES,sha,read,write,filled,check,stamp
from quality import SRGB,analyze

HOME=PROFILES/'library'
SK='https://raw.githubusercontent.com/scikit-image/scikit-image/v0.25.2/skimage/data/'
SL='https://raw.githubusercontent.com/scikit-learn/scikit-learn/main/sklearn/datasets/images/'
SKREF='https://scikit-image.org/docs/stable/api/skimage.data.html#skimage.data.'
# No photos shipped in the source tree. Fingerprints constrain opt-in downloads.
SEEDS=[
('astronaut.png','88431cd9653ccd539741b555fb0a46b61558b301d4110412b5bc28b5e3ea6cb5','人像 · 环境里的职业线索',
 'NASA / Eileen Collins · Public domain',SKREF+'astronaut','明亮脸部与大面积橙色服装之间留出一圈深色领口，背景航天器解释身份。','用颈部和面颊共同校色，饱和背景与肤色分别处理。','避免把制服橙色迁移到皮肤。'),
('flower.jpg','a77f6ec41e353afdf8bdff2ea981b2955535d8d83294f8cfa49cf4e423dd5638','花卉 · 径向节奏',
 'vultilion / scikit-learn · CC BY 2.0','https://www.flickr.com/photos/vultilion/6056698931/','杏橙从浅色边缘卷到红色中心，低明度青绿背景让轮廓连续。','保留单色通道余量，分开花心与背景的反差。','同色背景要先限定范围，不能只用色相选区。'),
('china.jpg','8378025ad2519d649d02e32bd98990db4ab572357d9f09841c2fbfbb4fefad29','建筑 · 隔湖望远',
 'danielbuechele · CC BY 2.0','https://www.flickr.com/photos/danielbuechele/6061409035/','檐角层层递进，暖色木构在左，右侧大片雾灰交代水域深度。','近景纹理与远处空气分开处理，检视檐部直线。','不要用同等强度的清晰度拉近远岸。'),
('coffee.png','cc02f8ca188b167c775a7101b5d767d1e71792cf762c33d6fa15a4599b5a8de7','静物 · 同色材质',
 'Rachel Michetti · CC0',SKREF+'coffee','白色杯口、红陶和反光金属呈三种高光宽度，木纹给出斜线。','用局部曲线控制反射，保持浅色陶瓷的内外层次。','没有实物色样时不把暖调当成品牌标准色。'),
('rocket.jpg','c2dd0de7c538df8d111e479619b129464d0269d0ae5fd18ca91d33a7fdfea95c','夜景 · 垂直秩序',
 'SpaceX · Public domain',SKREF+'rocket','中央箭体与两组塔架构成纵线，星芒是下方的暖色支点。','保护点光源，按明度分离蓝色夜空和结构。','亮点不等于需要全局消除的过曝。')]

def add(path,notes):
    filled(notes,['title','credit','source','reading','transfer','avoid'])
    path=Path(path)
    digest=sha(path)
    folder=HOME/(digest[:12]+'-'+stamp())
    with Image.open(path) as image:
        im=ImageOps.exif_transpose(image)
        im.thumbnail((1440,1440))
        embedded=image.info.get('icc_profile')
        if embedded:
            im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(BytesIO(embedded)),ImageCms.createProfile('sRGB'),outputMode='RGB')
        im=im.convert('RGB')
        im.info.clear()
        folder.mkdir(parents=True)
        im.save(folder/'proof.jpg',quality=97,icc_profile=SRGB)
    data=analyze(folder/'proof.jpg',folder)
    fields=['palette','shadow_rgb','highlight_rgb','Y_percentiles_0p1_1_5_25_50_75_95_99_99p9','grid_Y','local_contrast','detail_energy']
    card=dict(notes,sha256=digest,color='converted' if embedded else 'assumed sRGB',
              stats={k:data[k] for k in fields})
    write(folder/'card.json',card)
    return folder

def cards():
    return [dict(read(p),path=str(p.parent)) for p in sorted(HOME.glob('*/card.json'))]

def seed(local=None):
    import urllib.request
    known={v['sha256'] for v in cards()}
    for file,h,title,credit,source,reading,transfer,avoid in SEEDS:
        if h in known:continue
        if local: p=Path(local)/file
        else:
            p=HOME/'downloads'/file
            if not p.exists():
                url=(SL if file in ['flower.jpg','china.jpg'] else SK)+file
                with urllib.request.urlopen(url,timeout=40) as res:
                    data=res.read(3000000)
                check(hashlib.sha256(data).hexdigest()==h,'下载内容不符')
                p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb') as f:f.write(data)
        check(sha(p)==h,'样本版本不符 '+file)
        print(add(p,dict(title=title,credit=credit,source=source,reading=reading,transfer=transfer,avoid=avoid)))

def match(stats,tag=''):
    def vector(d):
        q=d['Y_percentiles_0p1_1_5_25_50_75_95_99_99p9']
        return np.array(q[2:7]+d['shadow_rgb']+d['highlight_rgb']+[d['local_contrast']*3],float)
    target=vector(stats)
    items=[]
    for item in cards():
        if tag and tag not in item['title']:continue
        items.append(dict(distance=round(float(np.abs(vector(item['stats'])-target).mean()),2),
                     **{k:item[k] for k in ['title','path','transfer','avoid']}))
    return sorted(items,key=lambda item:item['distance'])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='mode',required=True)
    s=sub.add_parser('seed');s.add_argument('--local')
    s=sub.add_parser('add');s.add_argument('photo');s.add_argument('notes')
    s=sub.add_parser('match');s.add_argument('technical');s.add_argument('--tag',default='')
    sub.add_parser('list')
    a=p.parse_args()
    if a.mode=='seed':seed(a.local)
    elif a.mode=='add':print(add(a.photo,read(a.notes)))
    elif a.mode=='list':print([v['title'] for v in cards()])
    else:print(json.dumps(match(read(a.technical),a.tag),ensure_ascii=False,indent=2))
