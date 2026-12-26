"""Export verified Nik streams using the local Nik Collection 5 ATN layout."""
from studio import *
import struct
def u(n):return struct.pack('>I',n)
def wide(t):
    b=(t+'\0').encode('utf-16-be');return u(len(b)//2)+b
def text(t):
    b=t.encode('ascii');return u(len(b))+b
def package(name,recipes):
    check(re.fullmatch('[A-Za-z0-9_-]{1,40}',name) and recipes,'choose a short action identifier')
    data=u(16)+wide('FANLESS V2 '+name)+b'\x00'+u(1)+bytes(6)+wide(name)+b'\x01'+u(len(recipes))
    for item in recipes:
        check(re.fullmatch('[A-Za-z0-9_-]+',item),'invalid preset')
        p=PROFILES/'nik'/(item+'.bin');meta=read(p.with_suffix('.json'));ev=meta['event']
        check(sha(p)==meta['sha256'] and ev in EVENTS.values() and ev in config_events(),'check descriptor provenance')
        b=p.read_bytes();check(b[:4]==u(16),'unknown descriptor version')
        n=int.from_bytes(b[4:8],'big');caption=b[8:8+n*2].decode('utf-16-be').rstrip('\0')
        check(b[8+n*2:].startswith(text(ev)),'no named event matched, use interactive UI')
        data+=b'\x00\x01\x00\x00TEXT'+text(ev)+text(caption)+u(0xffffffff)+b[4:]
    out=PROFILES/'nik'/(name+'.atn')
    with out.open('xb') as f:f.write(data)
    print(out)
if __name__=='__main__':
    package(sys.argv[1],sys.argv[2:])
