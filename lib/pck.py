import struct,sys,os,re
def index(pck):
    f=open(pck,"rb"); assert f.read(4)==b"GDPC"; f.read(16)
    flags,base=struct.unpack("<IQ",f.read(12)); f.read(64)
    n=struct.unpack("<I",f.read(4))[0]; out=[]
    for i in range(n):
        l=struct.unpack("<I",f.read(4))[0]; p=f.read(l).rstrip(b"\0").decode()
        meta=f.tell()
        off,sz=struct.unpack("<QQ",f.read(16)); md5=f.read(16); fl=struct.unpack("<I",f.read(4))[0]
        out.append(dict(path=p,off=off,size=sz,md5=md5,flags=fl,meta=meta))
    return base,out
if __name__=="__main__":
    pck,dest,pat=sys.argv[1],sys.argv[2],sys.argv[3]
    base,idx=index(pck); f=open(pck,"rb"); k=0
    for e in idx:
        if re.search(pat,e["path"]) and ".godot/imported" not in e["path"]:
            f.seek(base+e["off"]); d=f.read(e["size"])
            o=os.path.join(dest,e["path"][6:]); os.makedirs(os.path.dirname(o),exist_ok=True); open(o,"wb").write(d); k+=1
    print("extracted",k)
