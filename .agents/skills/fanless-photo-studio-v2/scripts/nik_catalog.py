"""Read only the locally installed Nik 5 action set layout. No actions are executed."""
from studio import *
from io import BytesIO
import base64
def entries(p):
    raw=p.read_bytes();f=BytesIO(raw)
    def take(n):
        b=f.read(n)
        check(len(b)==n,'truncated ATN');return b
    def num():return int.from_bytes(take(4),'big')
    def wide():return take(2*num()).decode('utf-16-be').rstrip('\0')
    def ascii_text():return take(num()).decode('ascii')
    check(num()==16 and wide()=='Nik Collection 5 Meta Presets','unsupported set')
    take(1);count=num()
    for _ in range(count):
        take(6);name=wide();take(1)
        for idx in range(num()):
            check(take(8)==b'\0\1\0\0TEXT','unsupported command flags')
            event=ascii_text();caption=ascii_text()
            check(event in EVENTS.values() and num()==0xffffffff,'unrecognized event')
            start=f.tell()
            check(wide() and ascii_text()==event,'mismatched action')
            filters=[]
            for _ in range(num()):
                key=take(num() or 4);kind=take(4)
                if kind==b'long':take(4)
                elif kind==b'TEXT':
                    val=wide()
                    if key==b'conf':
                        decoded=base64.b64decode(val).decode('utf-8',errors='replace')
                        if decoded.startswith('{'):
                            payload=json.JSONDecoder().raw_decode(decoded)[0]
                            filters=[next(iter(o)) for o in payload.get('ColorEfexParams',[])]
                else:raise ValueError('unknown ATN field, stop')
            data=bytes([0,0,0,16])+raw[start:f.tell()]
            yield {'action':name,'step':idx+1,'event':event,'caption':caption,'filters':filters,
                   'sha256':hashlib.sha256(data).hexdigest()},data
    check(f.tell()==len(raw),'trailing data')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--atn',type=Path,required=True)
    parser.add_argument('--select',type=int);parser.add_argument('--name')
    args=parser.parse_args()
    records=list(entries(args.atn))
    if args.select is None:
        print(dump([dict(index=i,**m) for i,(m,b) in enumerate(records)]))
    else:
        check(args.name and re.fullmatch('[A-Za-z0-9_-]+',args.name),'missing unique local name')
        meta,b=records[args.select];dest=PROFILES/'nik'/(args.name+'.bin')
        dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f:f.write(b)
        write(dest.with_suffix('.json'),dict(source=str(args.atn),**meta))
        print(dump(meta))
