import struct,os
LANGS=["es","de","fr","it","ja","zh-CN","fil"]
def parse(d):
    k=10; offs=[]; strs=[]
    while True:
        z=d.find(b"\0",k)
        if z==k: k+=1; break
        offs.append(k-10); strs.append(d[k:z]); k=z+1
    tail=d[k:]
    return strs,offs,tail          # tail = lists+map+bytecode (bytecode refs into strings)
def bc_start(tail):
    k=0
    for _ in range(3):
        while struct.unpack_from("<I",tail,k)[0]!=0xffffffff: k+=4
        k+=4
    return k
def find_refs(versions):
    """versions: list of raw files of the same story in different languages.
    returns list of (pos_in_tail, string_index)"""
    ps=[parse(d) for d in versions]
    n=len(ps[0][0]); L=len(ps[0][2])
    if any(len(p[0])!=n or len(p[2])!=L for p in ps): return None
    maps=[{o:i for i,o in enumerate(p[1])} for p in ps]
    bc=bc_start(ps[0][2]); refs=[]
    # candidates: positions where tails differ
    diff=set()
    t0=ps[0][2]
    for p in ps[1:]:
        t=p[2]
        for i in range(bc,L):
            if t[i]!=t0[i]: diff.add(i)
    seen=set()
    for i in sorted(diff):
        for s in range(i-3,i+1):
            if s<bc or s in seen or s+4>L: continue
            idx=None; ok=True
            for p,m in zip(ps,maps):
                v=struct.unpack_from("<I",p[2],s)[0]
                if v not in m or (idx is not None and m[v]!=idx): ok=False; break
                idx=m[v]
            if ok: refs.append((s,idx)); seen.update(range(s,s+4)); break
    return refs
def build(strs,tail,refs):
    offs=[];o=0
    for s in strs: offs.append(o); o+=len(s)+1
    t=bytearray(tail)
    for pos,idx in refs: struct.pack_into("<I",t,pos,offs[idx])
    return b"\x01\x00\x14\x00\x00\x00\x00\x00\x00\x00"+b"".join(s+b"\0" for s in strs)+b"\0"+bytes(t)
