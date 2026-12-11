import json,re,difflib,sys
U=json.load(open('../units.json'))
idx={u['id']:i for i,u in enumerate(U)}
def norm(s):
    out=[];pos=[]
    for i,ch in enumerate(s):
        c=ch.lower()
        if c in 'ṃñṅ': c='m'
        if c.isalpha():
            out.append(c);pos.append(i)
    return ''.join(out),pos
def run(wfile,a,b):
    W=open(wfile).read().replace('‘','')
    W=re.sub(r"’(?=[\s,.|?;:]|$)",'',W).replace('’',"'")
    ids=[U[i]['id'] for i in range(idx[a],idx[b]+1)]
    texts=[U[idx[i]]['t'] for i in ids]
    big=' ⁂ '.join(texts)
    starts=[];p=0
    for t in texts: starts.append(p); p+=len(t)+3
    mn,mpos=norm(big); wn,wpos=norm(W)
    sm=difflib.SequenceMatcher(None,mn,wn,autojunk=False)
    blocks=[bl for bl in sm.get_matching_blocks() if bl.size>0]
    def m2w(i):
        # mb normalized index -> watson normalized index
        best=None
        for bl in blocks:
            if bl.a<=i<bl.a+bl.size: return bl.b+(i-bl.a)
            if bl.a>i: return bl.b
        return len(wn)
    # map unit starts (orig) to normalized
    import bisect
    res={}
    cov0=blocks[0].a; cov1=blocks[-1].a+blocks[-1].size
    for k,uid in enumerate(ids):
        s0=starts[k]; s1=s0+len(texts[k])
        n0=bisect.bisect_left(mpos,s0); n1=bisect.bisect_left(mpos,s1)
        if n1<=cov0 or n0>=cov1: continue
        pre=''; post=''
        if n0<cov0: pre=big[s0:mpos[cov0]]; n0=cov0
        if n1>cov1: post=big[mpos[cov1-1]+1:s1]; n1=cov1
        w0=m2w(n0); w1=m2w(n1-1)+1
        o0=wpos[w0] if w0<len(wpos) else len(W)
        o1=wpos[w1-1]+1
        # extend o1 over trailing punctuation
        while o1<len(W) and W[o1] in " .,|?'!;:" and not (W[o1]==' ' and o1+1<len(W) and W[o1+1].isalpha()): o1+=1
        # extend o0 back over leading quote
        while o0>0 and W[o0-1] in "'": o0-=1
        seg=W[o0:o1].strip()
        res[uid]=(pre+seg+post).strip()
    return res
if __name__=='__main__':
    out={}
    for wf,a,b in [('w1.txt','1-0033','1-0044'),('w2.txt',sys.argv[1],sys.argv[2]),('w3.txt',sys.argv[3],sys.argv[4]),('w4.txt',sys.argv[5],sys.argv[6])]:
        out.update(run(wf,a,b))
    json.dump(out,open('wmap.json','w'),ensure_ascii=False,indent=0)
