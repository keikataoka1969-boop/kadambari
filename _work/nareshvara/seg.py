import re, json
L=open('mb.txt').read().split('\n')
ranges={1:(85,2577),2:(2616,3545),3:(3587,6316)}  # 1-based inclusive line ranges (approx)
VERSEEND=re.compile(r'\|\|\s*\d+\s*\|\|\s*$')
KEEP_DASH=('iti','cet','āha','ucyate','tathā hi','yataḥ','nanu','ityāha','iti cet','uktam','āhuḥ')
def paras(lines):
    ps=[];cur=[]
    for l in lines:
        if l.strip()=='' :
            if cur: ps.append(cur);cur=[]
        else: cur.append(l.rstrip())
    if cur: ps.append(cur)
    return ps
def join(pl):
    out=pl[0]
    for l in pl[1:]:
        if re.search(r'[a-zāīūṛṝḷṅñṭḍṇśṣṃḥ]-$',out) and not re.search(r'(iti|cet|āha|ucyate|hi|yataḥ|uktam|āhuḥ|tathā|ca|vā|ityarthaḥ)-$',out):
            out=out[:-1]+l.lstrip()
        else: out=out+' '+l.lstrip()
    return re.sub(r'\s+',' ',out).strip()
def isverse(pl):
    t=' '.join(pl)
    if len(pl)>4: return False
    if any(len(x)>75 for x in pl): return False
    return bool(re.search(r'(\|\|?\s*(\d+\s*\|\|)?\s*$)',t)) and len(t)<260
units=[]
for k,(a,b) in ranges.items():
    ps=paras(L[a-1:b])
    # merge page-break splits
    merged=[]
    for p in ps:
        if merged and not isverse(p) and not merged[-1]['v']:
            prev=merged[-1]['t']
            if not re.search(r'(\||-|:|—)\s*$',prev) and re.match(r'[a-zāīūṛṝḷṅñṭḍṇśṣ]',p[0]):
                merged[-1]['t']=join([prev]+p); merged[-1]['lines']+=p; continue
        merged.append({'t':join(p) if not isverse(p) else ' / '.join(x.strip() for x in p),'v':isverse(p),'lines':p})
    n=0
    for m in merged:
        t=m['t']
        if m['v'] or len(t)<700:
            pieces=[t]
        else:
            # split at sentence dandas into ~350-650 char pieces
            sents=re.split(r'(?<=\|)\s+(?!\|)',t)
            pieces=[];cur=''
            for s in sents:
                if cur and len(cur)+len(s)>600 and len(cur)>250:
                    pieces.append(cur);cur=s
                else: cur=(cur+' '+s).strip()
            if cur:
                if pieces and len(cur)<120: pieces[-1]+=' '+cur
                else: pieces.append(cur)
        for i,pc in enumerate(pieces):
            n+=1
            units.append({'id':f'{k}-{n:04d}','k':k,'v':m['v'],'t':pc,'cont':i>0})
json.dump(units,open('units.json','w'),ensure_ascii=False,indent=0)
import collections
c=collections.Counter(u['k'] for u in units); print(c, sum(len(u['t']) for u in units))
print(collections.Counter(u['v'] for u in units))
