"""Measurement and proof sheets only. Photoshop renders every photograph."""
import io
import os
import math
from pathlib import Path
import cv2 as cv
import numpy as np
import exifread
from PIL import Image, ImageCms, ImageDraw, ImageFont, ImageOps

cv.setNumThreads(3)
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()

def metadata(path):
    tags = {}
    try:
        with open(path, 'rb') as file:
            exif = exifread.process_file(file, details=False, extract_thumbnail=False)
        for field in ('Image Make','Image Model','Image Orientation','EXIF LensModel','EXIF LensMake',
                      'EXIF ExposureTime','EXIF ExposureBiasValue','EXIF FNumber','EXIF ISOSpeedRatings',
                      'EXIF FocalLength','EXIF FocalLengthIn35mmFilm','EXIF WhiteBalance','EXIF ColorSpace',
                      'EXIF DateTimeOriginal','EXIF MeteringMode','EXIF Flash','EXIF ExposureProgram'):
            if field in exif:
                tags[field] = str(exif[field])[:200]
    except Exception as error:
        tags['read_error'] = str(error)
    src = dict(filename=path.name, bytes=path.stat().st_size, format=path.suffix.upper()[1:], exif=tags,
               icc='RAW 用显影工作空间，源 ICC 未判定', pixels=None)
    if path.suffix.lower() in ('.jpg','.jpeg','.tif','.tiff','.png','.psd','.webp'):
        try:
            with Image.open(path) as im:
                src.update(pixels=im.size, icc=profile(im), format=im.format, mode=im.mode)
        except Exception as e:
            src.update(read_error=str(e))
    return src

def profile(img):
    p = img.info.get('icc_profile')
    if not p:
        return '未嵌入或未读出'
    try:
        return ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(p))).strip()
    except Exception:
        return 'ICC 无法解析'

def rnd(x):
    return round(float(x),4)

def rgbmask(a,m):
    return [rnd(v) for v in np.mean(a[m],axis=0)] if m.any() else None

def luma(a):
    return cv.cvtColor(a, cv.COLOR_RGB2GRAY)

def ev(y):
    x=y/255
    return x/12.92 if x<0.04045 else ((x+0.055)/1.055)**2.4

def qmetrics(a):
    y = luma(a)
    hi = cv.Laplacian(y,cv.CV_32F)
    smooth = cv.GaussianBlur(y,(7,7),1.3)
    edges = cv.magnitude(cv.Sobel(smooth,cv.CV_32F,1,0),cv.Sobel(smooth,cv.CV_32F,0,1))
    flat = (edges < 7) & (y>6) & (y<247)
    def residual(v):
        e = cv.Laplacian(v,cv.CV_32F)[flat]
        return rnd(np.median(abs(e-np.median(e)))/3.0165) if len(e)>50 else None
    uv = cv.cvtColor(a,cv.COLOR_RGB2YCrCb)
    return dict(sharpness_laplacian_var=rnd(hi.var()),flat_pixel_ratio=rnd(flat.mean()),
                luma_noise_proxy=residual(y), chroma_noise_proxy=[residual(uv[:,:,i]) for i in (1,2)],
                strong_edges_pct=rnd(100*(edges>100).mean()),local_contrast=rnd((y.astype(float)-cv.GaussianBlur(y,(0,0),6)).std()))

def palette(a):
    im=Image.fromarray(a).resize((180,120)).quantize(colors=6,method=Image.Quantize.MEDIANCUT)
    pal=im.getpalette()
    return [{'rgb':'#%02x%02x%02x'%tuple(pal[3*k:3*k+3]),'pct':rnd(n/216)} for n,k in sorted(im.getcolors(),reverse=True)]

def analyze(path, out, points=None, prev=None):
    out=Path(out)
    with Image.open(path) as im:
        im.load()
        icc=profile(im)
        if 'srgb' not in icc.lower(): raise ValueError('要求嵌入 sRGB 的实拍校样，实际为 '+icc)
        w,h=im.size
        # Use a reduced working array for spatial measurements and full resolution for histogram and crops.
        hist=np.asarray(im.histogram()).reshape((3,256))
        lum=np.asarray(im.convert('L').histogram())
        sm=im.copy()
        sm.thumbnail((1440,1440),Image.Resampling.LANCZOS)
        sm.save(out/'fit.jpg',quality=96,subsampling=0,icc_profile=SRGB)
        thumb=sm.copy()
        thumb.thumbnail((340,340),Image.Resampling.LANCZOS)
        thumb.save(out/'thumb.jpg',quality=95,icc_profile=SRGB)
        a=np.asarray(sm.convert('RGB'))
        y=luma(a)
        H,W=y.shape
        cnt=w*h
        p=[int(x) for x in np.searchsorted(np.cumsum(lum),np.array([.001,.01,.05,.25,.50,.75,.95,.99,.999])*cnt)]
        rgbmax=a.max(axis=2)
        neutral=(np.ptp(a,axis=2)<18)&(y>50)&(y<227)
        hf=cv.Laplacian(cv.GaussianBlur(y,(5,5),1.2),cv.CV_32F)
        energy=cv.resize(abs(hf),(5,5),interpolation=cv.INTER_AREA)
        pos=np.unravel_index(np.argmax(energy),energy.shape)
        if not points: points=[[(pos[1]+.5)/5,(pos[0]+.5)/5],[.50,.5],[.8,.15],[.12,.84]]
        size=min(w,h,440)
        cols=2
        board=Image.new('RGB',(cols*size,(size+27)*math.ceil(len(points)/cols)),'#1a1a1a')
        pen=ImageDraw.Draw(board)
        tiles=[]
        for i,(u,v) in enumerate(points):
            x,y0= max(0,min(w-size,round(u*w-size/2))),max(0,min(h-size,round(v*h-size/2)))
            crop=im.crop((x,y0,x+size,y0+size))
            x1,y1=(i%cols)*size,(i//cols)*(size+27)
            board.paste(crop,(x1,y1+27))
            pen.text((x1+8,y1+6), f'1:1   x {x}   y {y0}   {size} px',fill='white',font_size=14)
            tiles.append(dict(box=[x,y0,x+size,y0+size],**qmetrics(np.asarray(crop))))
        board.save(out/'detail.png',icc_profile=SRGB)
    grid=cv.resize(y,(5,5),interpolation=cv.INTER_AREA).tolist()
    lines=cv.HoughLinesP(cv.Canny(y,60,160),1,np.pi/360,60,minLineLength=max(24,min(W,H)//8),maxLineGap=6)
    angles=[] if lines is None else [math.degrees(math.atan2(b2-b1,a2-a1)) for a1,b1,a2,b2 in lines.reshape(-1,4)]
    vert=[(t%180)-90 for t in angles if abs((t%180)-90)<16]
    horiz=[(t+90)%180-90 for t in angles if abs((t+90)%180-90)<16]
    border=np.ones((H,W),bool);border[H//6:-H//6,W//6:-W//6]=False
    edge=cv.Canny(y,60,150)>0
    fringe=border & edge & (((a[:,:,0].astype(float)+a[:,:,2])/2-a[:,:,1])>25)
    result=dict(pixels=[w,h],icc=icc,RGB256=hist.tolist(),Y256=lum.tolist(),
        Y_percentiles_0p1_1_5_25_50_75_95_99_99p9=p,
        black_pct=rnd(100*lum[0]/cnt),white_pct=rnd(100*lum[255]/cnt),
        near_black_pct=rnd(100*lum[:5].sum()/cnt),near_white_pct=rnd(100*lum[251:].sum()/cnt),
        RGB_zero_pct=[rnd(100*n/cnt) for n in hist[:,0]],RGB_255_pct=[rnd(100*n/cnt) for n in hist[:,-1]],
        display_EV_p01_p99=rnd(math.log2(ev(p[-2])/ev(p[1]))) if p[1]>0 else None,
        # Not sensor latitude, measured WB, AF lock, CA, distortion or a lens profile.
        neutral_candidate_rgb=rgbmask(a,neutral), neutral_fraction=rnd(neutral.mean()),
        shadow_rgb=rgbmask(a,y<=p[2]),highlight_rgb=rgbmask(a,y>=p[6]),palette=palette(a),
        grid_Y=grid,detail_energy=energy.round(2).tolist(),
        edge_magenta_pct=rnd(100*fringe.sum()/max(1,(border&edge).sum())),
        border_minus_center_Y=rnd(float(y[border].mean())-y[~border].mean()),
        vertical_deviation_deg=[rnd(z) for z in np.percentile(vert,[10,50,90])] if vert else None,
        horizontal_median_deg=rnd(np.median(horiz)) if horiz else None,
        tiles=tiles, **qmetrics(a),
        limits='统计来自显影后的 sRGB 校样。全尺寸直方图与原像素切片，空间量来自缩图。线段、边缘偏紫、中心差、平坦区残差只提示复查；不能推断镜头畸变、色差、暗角、真实白平衡、合焦或传感器宽容度。')
    if prev:
        with Image.open(Path(prev)/'fit.jpg') as img:
            old=np.array(img)
        new=np.array(Image.open(out/'fit.jpg'))
        if old.shape==new.shape:
            diff=cv.absdiff(old,new)
            result['change']={'mean_abs_rgb':rnd(diff.mean()),'p99':rnd(np.percentile(diff,99)),
                              'changed_pct':rnd(100*(diff.max(axis=2)>2).mean())}
            Image.fromarray(cv.convertScaleAbs(diff,alpha=4)).save(out/'difference.png')
        else: result['change']={'geometry_changed':True}
    return result

def sheet(items,path):
    n=len(items)
    cols=2 if n<=4 else 3
    width=660 if n<=4 else 490
    height=int(width*.69)
    banner=64
    canvas=Image.new('RGB',(cols*width+20,banner+math.ceil(n/cols)*(height+55)+22),'#141519')
    draw=ImageDraw.Draw(canvas)
    try:
        fonts=Path(os.environ.get('WINDIR','Windows'))/'Fonts'
        big=ImageFont.truetype(str(fonts/'arialbd.ttf'),22)
        font=ImageFont.truetype(str(fonts/'msyh.ttc'),18)
    except OSError: big=font=ImageFont.load_default(size=18)
    draw.text((22,22),'FANLESS    /    PHOTO STUDIO     +     V2',font=big,fill='#e8e3db')
    for i,(label,source) in enumerate(items):
        with Image.open(source) as im:
            pic=ImageOps.contain(im,(width-16,height),Image.Resampling.LANCZOS)
            x,y=i%cols*width+10,i//cols*(height+55)+banner
            canvas.paste(pic,(x+(width-pic.width)//2,y+(height-pic.height)//2))
            draw.text((x+10,y+height+8),label,font=font,fill='#e8e3db')
    canvas.save(path,quality=95,icc_profile=SRGB,subsampling=0)
