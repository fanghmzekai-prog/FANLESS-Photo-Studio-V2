"""Edge-aware selections from the last color-managed Photoshop proof. No network."""
from pathlib import Path
import numpy as np
import cv2 as cv
from PIL import Image
import json

REGIONS = {'sky','mountain','water','foliage','flowers','architecture','person','skin','hair','sample'}

def coords(p, n):
    if len(p)!=n or any(not 0<=v<=1 for v in p):
        raise ValueError('归一化坐标应在 0 到 1 之间')
    return p

def guided(g, a, r):
    def avg(arr):
        return cv.boxFilter(arr,-1,(2*r+1,2*r+1))
    mg,ma=avg(g),avg(a)
    slope=(avg(g*a)-mg*ma)/(avg(g*g)-mg*mg+.0009)
    return np.clip(avg(slope)*g+avg(ma-slope*mg),0,1)

def draw_mask(image, zone):
    kind=zone['kind']
    if kind not in REGIONS: raise ValueError('未知分区')
    h,w=image.shape[:2]
    def xy(p):
        x,y=coords(p,2)
        return (round(x*(w-1)),round(y*(h-1)))
    roi=np.zeros((h,w),np.uint8)
    polygon=zone.get('outline')
    if polygon:
        if len(polygon)<3:raise ValueError('轮廓点不足')
        cv.fillPoly(roi,[np.array([xy(p) for p in polygon],np.int32)],1)
    else:
        x,y,u,v=coords(zone.get('box',[0,0,1,1]),4)
        if x>=u or y>=v: raise ValueError('分区范围')
        cv.rectangle(roi,xy([x,y]),xy([u,v]),1,-1)
    seeds=zone.get('sample',[])
    if kind=='person':
        if not seeds or roi.all():raise ValueError('人物需外框和内部点')
        mark=roi*cv.GC_PR_FGD
        for p in seeds:cv.circle(mark,xy(p),max(1,w//170),cv.GC_FGD,-1)
        for p in zone.get('background',[]):cv.circle(mark,xy(p),max(1,w//150),cv.GC_BGD,-1)
        cv.setRNGSeed(12)
        cv.grabCut(image,mark,None,None,None,4,cv.GC_INIT_WITH_MASK)
        a=(mark%2).astype('float32')
    elif seeds:
        lab=cv.cvtColor(image,cv.COLOR_RGB2LAB).astype('float32')
        dist=np.full((h,w),999,np.float32)
        for s in seeds:
            x,y=xy(s)
            v=np.median(lab[max(0,y-2):y+3,max(0,x-2):x+3],axis=(0,1))
            d=lab-v
            d[:,:,0]*=float(zone.get('light_weight',.52))
            dist=np.minimum(dist,np.sqrt(np.sum(d*d,axis=2)))
        a=np.clip((float(zone.get('tolerance',30))-dist)/10+.5,0,1)
    elif kind=='architecture' and polygon:
        a=roi.astype('float32')
    else:
        hsv=cv.cvtColor(image,cv.COLOR_RGB2HSV)
        hue,s,v=cv.split(hsv)
        if kind=='skin':
            a=((hue<26)|(hue>169))&(s>=20)&(s<178)&(v>50)
        elif kind=='foliage':a=(hue>27)&(hue<88)&(s>24)
        elif kind=='sky':a=(hue>85)&(hue<126)&(v>92)&(s>23)
        elif kind=='water':a=(hue>73)&(hue<128)&(v>34)
        else:raise ValueError('此分区需要 sample 色样点')
        a=a.astype('float32')
    a*=roi
    holes=np.zeros_like(roi)
    for p in zone.get('protect',[]):
        x,y,rx,ry=coords(p,4)
        cv.ellipse(holes,xy([x,y]),(round(w*rx),round(h*ry)),0,0,360,1,-1)
    a[holes>0]=0
    radius=max(1,min(36,int(zone.get('edge',5))))
    gray=cv.cvtColor(image,cv.COLOR_RGB2GRAY).astype('float32')/255
    a=guided(gray,a,radius)
    a[holes>0]=0
    if a.mean()<.0001 or a.mean()>.998:raise ValueError('空或全选，请检查分区与采样')
    return np.uint8(a*255+.5)

def build(src,zone,folder,index):
    with Image.open(src) as im:
        size=im.size
        im.thumbnail((2000,2000))
        rgb=np.array(im.convert('RGB'))
    alpha=draw_mask(rgb,zone)
    prefix=Path(folder)/('mask-'+str(index))
    path=prefix.with_suffix('.png')
    Image.fromarray(alpha).resize(size,Image.Resampling.BILINEAR).save(path)
    m=alpha[:,:,None].astype('float32')/510
    overlay=Image.fromarray(np.uint8(rgb*(1-m)+np.array([255,61,94])*m))
    overlay.thumbnail((900,900))
    overlay.save(str(prefix)+'-overlay.jpg',quality=93)
    prefix.with_suffix('.json').write_text(json.dumps(dict(zone=zone,fraction=float(alpha.mean()/255),size=size)),encoding='utf8')
    return path.as_posix()
