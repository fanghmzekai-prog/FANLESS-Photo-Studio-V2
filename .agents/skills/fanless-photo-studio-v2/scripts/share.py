"""Keep compressed image data, JFIF, Adobe transform and ICC. Never rewrite the source."""
from PIL import Image
import numpy as np
def share(src,dest):
    b=src.read_bytes()
    if b[:2]!=b'\xff\xd8':raise ValueError('JPEG expected')
    data=bytearray(b[:2]);i=2
    while i<len(b):
        if b[i]!=255:raise ValueError('bad JPEG segment')
        tag=b[i+1]
        if tag==0xda:
            data.extend(b[i:]);break
        n=int.from_bytes(b[i+2:i+4],'big')
        if n<2 or i+2+n>len(b):raise ValueError('bad JPEG length')
        block=b[i:i+2+n]
        if not (0xe0<=tag<=0xef or tag==0xfe) or (tag==0xe0 and block[4:9]==b'JFIF\0') or (tag==0xe2 and block[4:16]==b'ICC_PROFILE\0') or (tag==0xee and block[4:9]==b'Adobe'):
            data.extend(block)
        i+=2+n
    else:raise ValueError('missing JPEG scan')
    with dest.open('xb') as f:f.write(data)
    with Image.open(src) as a,Image.open(dest) as d:
        if d.getexif() or d.info.get('xmp') or not d.info.get('icc_profile') or a.info['icc_profile']!=d.info['icc_profile']:
            raise ValueError('metadata or profile mismatch')
        if a.size!=d.size:raise ValueError('image size changed')
        for y in range(0,a.height,128):
            box=(0,y,a.width,min(a.height,y+128))
            if not np.array_equal(np.asarray(a.crop(box)),np.asarray(d.crop(box))):raise ValueError('image mismatch')
