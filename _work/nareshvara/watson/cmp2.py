import json,re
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
eng=re.compile(r'\b(the|is|of|that|and|not|which|this|be|it|as|to|in|for|we|you)\b',re.I)
ids=sorted(m,key=lambda k:(1 if "1-0091"<=k<="1-0097" else 0,k))
starts={}
pos=WN.find(norm('CHAPTER 1: Can We Infer')[0])
for uid in ids:
    tn,_=norm(m[uid]); a=-1
    for off in range(0,max(1,min(len(tn)-15,300)),5):
        a=WN.find(tn[off:off+18],pos)
        if a>=0: a=max(pos,a-off); break
    if a>=0: starts[uid]=a; pos=a+5
out=[]
for i,uid in enumerate(ids):
    if uid not in starts: out.append(f'## {uid} NOTFOUND');continue
    nxt=[starts[j] for j in ids[i+1:] if j in starts]
    e=WP[nxt[0]] if nxt else WP[starts[uid]]+6000
    region=W[WP[starts[uid]]:e]
    keep=[]
    for para in re.split(r'\n\s*\n',region):
        q=re.sub(r'\s+',' ',para).strip()
        if not q or len(eng.findall(q))<2: continue
        if '[' in q or q.startswith(('Objection','Reply','Thus it','As ','For ','Therefore')) or re.match(r'^\d',q): keep.append(q)
    out.append(f'## {uid} '+' ¶ '.join(keep))
open('cmp/tr2.txt','w').write('\n'.join(out))
