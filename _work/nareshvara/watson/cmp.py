import json,re,sys
m=json.load(open('wmap.json'))
W=open('/tmp/claude-0/s/623138565755/scratchpad/wmain.txt').read()
W=re.sub(r'\n#P\d+\n','\n',W)
def norm(s):
    o=[];p=[]
    for i,ch in enumerate(s):
        c=ch.lower()
        if c in 'ṃñṅ': c='m'
        if c.isalpha(): o.append(c);p.append(i)
    return ''.join(o),p
WN,WP=norm(W)
eng=re.compile(r'\b(the|is|of|that|and|not|which|this|be|it|as|to|in|for)\b',re.I)
def english(region):
    out=[]
    for para in re.split(r'\n\s*\n',region):
        q=re.sub(r'\s+',' ',para).strip()
        if len(eng.findall(q))>=2 or (q and len(q)<60 and eng.search(q)): out.append(q)
    return out
cur=0
ids=sorted(m)
for uid in ids:
    t=m[uid]; tn,_=norm(t)
    a=-1
    for off in range(0,min(len(tn)-15,200),5):
        a=WN.find(tn[off:off+18]); 
        if a>=0: a=max(0,a-off); break
    b=-1
    for off in range(0,min(len(tn)-15,200),5):
        k=len(tn)-off
        b=WN.find(tn[k-18:k],a if a>=0 else 0)
        if b>=0: b=b+off-12; break
    if a<0 or b<0: print('##',uid,'NOTFOUND');continue
    s=WP[a]; e=WP[min(b+len(tn[-30:]),len(WP)-1)]
    # extend to include the following English paragraph(s) up to 1200 chars or next Sanskrit
    tail=W[e:e+2500]
    seg=W[s:e]+tail
    out=english(seg)
    txt=' ¶ '.join(out)
    print('##',uid, txt[:1800])
