"""Compute flags on real previews. No flag constitutes an aesthetic grade."""
from studio import *
import numpy as np
from PIL import Image,ImageChops
def flags(a,b=None):
    result=[]
    def add(what,note):result.append(dict(check=what,observation=note))
    for tag,label in [('RGB_255_pct','通道高端'),('RGB_zero_pct','通道低端')]:
        for i,v in enumerate(a[tag]):
            change=(v-b[tag][i]) if b else None
            if v>=.25 or (change is not None and change>.10):
                add('溢出',f"{'RGB'[i]} {label} {v:.4f}%"+(f" 相比上一步 {change:+.4f} 个百分点" if change is not None else ''))
    if a['near_black_pct']>6 or a['near_white_pct']>6:
        add('两端保留',f"近黑 {a['near_black_pct']:.2f}% · 近白 {a['near_white_pct']:.2f}%，分辨剪影与丢失的纹理")
    if a['edge_magenta_pct']>2:add('高反差边缘','外围有洋红边候选，须分辨霓虹、主体颜色与镜头色差')
    if b and a['pixels']==b['pixels']:
        for i,(new,old) in enumerate(zip(a['tiles'],b['tiles'])):
            if new['box']!=old['box']:continue
            v=old['sharpness_laplacian_var']
            if v>1:
                r=new['sharpness_laplacian_var']/v
                if r<.70 or r>1.60:add('局部纹理',f'切片 {i+1} 高频能量比 {r:.2f}，对照过锐、噪声、柔化与边缘光晕')
        grid=np.asarray(a['grid_Y'])-np.asarray(b['grid_Y'])
        y,x=np.unravel_index(np.argmax(abs(grid)),grid.shape)
        if abs(grid[y,x])>18:add('光影重心',f'5×5 网格第 {y+1} 行第 {x+1} 列平均亮度差 {grid[y,x]:+.1f}，检查局部突变')
    return result
def inspect(p):
    rec=validate_files(p)
    a=read(p/'technical.json')
    old=p.parent/rec['parent'] if rec['parent'] else None
    b=read(old/'technical.json') if old else None
    diff=None
    if b and b['pixels']==a['pixels']:
        with Image.open(p/'photo.jpg') as im,Image.open(old/'photo.jpg') as before:
            d=ImageChops.difference(im,before)
            diff=dict(bbox=d.getbbox(),channel_range=d.getextrema())
    return dict(revision=p.name,attention=flags(a,b),full_resolution_difference=diff)
if __name__=='__main__':
    print(dump(inspect(head(job(sys.argv[1]),sys.argv[2]))))
