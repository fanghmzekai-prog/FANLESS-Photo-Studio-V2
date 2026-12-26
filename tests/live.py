"""Optional real Photoshop regression on two hash-checked public samples."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.agents/skills/fanless-photo-studio-v3/scripts'))
import studio as st
from library import SEEDS
from regions import build

FACE=[
 {
  "kind": "frequency",
  "name": "面部",
  "radius": 2.6,
  "smooth": 26,
  "mask": {
   "zone": {
    "kind": "skin",
    "outline": [
     [
      0.365,
      0.154
     ],
     [
      0.505,
      0.165
     ],
     [
      0.53,
      0.245
     ],
     [
      0.48,
      0.33
     ],
     [
      0.426,
      0.347
     ],
     [
      0.362,
      0.306
     ]
    ],
    "protect": [
     [
      0.391,
      0.197,
      0.035,
      0.021
     ],
     [
      0.481,
      0.198,
      0.033,
      0.021
     ],
     [
      0.436,
      0.284,
      0.05,
      0.027
     ],
     [
      0.44,
      0.239,
      0.033,
      0.021
     ]
    ],
    "edge": 3
   },
   "feather": 0.005
  }
 },
 {
  "kind": "curves",
  "name": "提亮 · 右侧面颊",
  "channels": {
   "rgb": [
    0,
    0,
    120,
    143,
    255,
    255
   ]
  },
  "mask": {
   "ellipse": [
    0.496,
    0.238,
    0.026,
    0.034
   ],
   "feather": 0.02
  }
 },
 {
  "kind": "curves",
  "name": "压暗 · 额头亮部",
  "channels": {
   "rgb": [
    0,
    0,
    170,
    151,
    255,
    255
   ]
  },
  "mask": {
   "ellipse": [
    0.421,
    0.161,
    0.037,
    0.014
   ],
   "feather": 0.013
  }
 },
 {
  "kind": "curves",
  "name": "碎发 · 发梢暖色",
  "channels": {
   "b": [
    0,
    0,
    95,
    109,
    255,
    255
   ]
  },
  "mask": {
   "zone": {
    "kind": "hair",
    "sample": [
     [
      0.397,
      0.108
     ],
     [
      0.541,
      0.16
     ]
    ],
    "tolerance": 23,
    "outline": [
     [
      0.318,
      0.205
     ],
     [
      0.292,
      0.092
     ],
     [
      0.417,
      0.01
     ],
     [
      0.564,
      0.055
     ],
     [
      0.606,
      0.222
     ],
     [
      0.534,
      0.259
     ],
     [
      0.498,
      0.16
     ],
     [
      0.375,
      0.15
     ],
     [
      0.343,
      0.226
     ]
    ]
   }
  }
 }
]
FLOWER=[
 {
  "kind": "curves",
  "name": "花瓣",
  "channels": {
   "rgb": [
    0,
    0,
    130,
    154,
    255,
    250
   ]
  },
  "mask": {
   "zone": {
    "kind": "flowers",
    "sample": [
     [
      0.45,
      0.49
     ],
     [
      0.532,
      0.332
     ],
     [
      0.36,
      0.586
     ],
     [
      0.51,
      0.208
     ]
    ],
    "box": [
     0.24,
     0.16,
     0.72,
     0.86
    ],
    "tolerance": 36
   }
  }
 },
 {
  "kind": "curves",
  "name": "叶片",
  "channels": {
   "rgb": [
    0,
    0,
    90,
    66,
    255,
    255
   ]
  },
  "mask": {
   "zone": {
    "kind": "foliage",
    "sample": [
     [
      0.211,
      0.58
     ],
     [
      0.803,
      0.312
     ],
     [
      0.791,
      0.782
     ]
    ],
    "tolerance": 23,
    "protect": [
     [
      0.48,
      0.518,
      0.21,
      0.316
     ]
    ]
   }
  }
 }
]

def run(parent,ops,key):
    d=st.ROOT/'lab'/(key+'-'+st.stamp())
    d.mkdir(parents=True)
    st.validate_ops(ops,'STUDIO',None)
    for i,op in enumerate(ops):
        mask=op.get('mask',{})
        if 'zone' in mask:
            mask['regionFile']=build(parent/'photo.jpg',mask['zone'],d,i)
    st.run_host(dict(out=d.as_posix(),source=False,ops=ops,tiff=False,
                     file=(parent/'layers.psd').as_posix()),d)
    log=(d/'host.txt').read_text(encoding='utf-8-sig')
    assert log.endswith('DONE') and 'SIXTEEN' in log
    assert (d/'layers.psd').is_file()
    for op in ops:assert 'LAYER\t'+op['name'] in log
    with Image.open(parent/'photo.jpg') as a,Image.open(d/'photo.jpg') as b:
        diff=np.abs(np.asarray(a,float)-np.asarray(b,float))
    print(d,round(float(diff.mean()),4),diff.max())
    if key=='neutral':
        assert diff.mean()<.5 and diff.max()<15
    else:assert diff.max()>5
    return d

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Pass the folder containing astronaut.png and flower.jpg')
    folder=Path(sys.argv[1])
    for f,h,*_ in SEEDS[:2]:st.check(st.sha(folder/f)==h,'Sample mismatch')
    with st.exclusive():
        astro=st.head(st.start(folder/'astronaut.png',assume=True),'source')
        run(astro,[dict(kind='frequency',name='Neutral',radius=2.6)],'neutral')
        run(astro,FACE,'portrait')
        flower=st.head(st.start(folder/'flower.jpg',assume=True),'source')
        run(flower,FLOWER,'flower')
    print('Photoshop regression passed. Inspect masks and pixels before any aesthetic decision.')
