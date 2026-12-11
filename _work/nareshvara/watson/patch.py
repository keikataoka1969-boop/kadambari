import glob,re,sys
files={f:open(f).read().split('\n') for f in sorted(glob.glob('tr/k1-*.txt'))}
def find(uid):
    for f,L in files.items():
        for i,l in enumerate(L):
            if re.match(r'@b '+re.escape(uid)+r'(\.\.\S+)? \|',l): return f,i
    raise SystemExit('nf '+uid)
def block_lines(f,i):
    L=files[f];j=i+1
    while j<len(L) and not L[j].startswith('@'): j+=1
    return range(i+1,j)
def set_tr(uid,new):
    f,i=find(uid);L=files[f]
    for k in block_lines(f,i):
        if L[k].startswith('tr:'): L[k]='tr: '+new;return
    raise SystemExit('notr '+uid)
def sub_tr(uid,old,new):
    f,i=find(uid);L=files[f]
    for k in block_lines(f,i):
        if L[k].startswith('tr:') and old in L[k]: L[k]=L[k].replace(old,new,1);return
    raise SystemExit(f'nosub {uid} {old}')
def add_exp(uid,text):
    f,i=find(uid);L=files[f];r=block_lines(f,i)
    for k in r:
        if L[k].startswith('exp:'): L[k]=L[k]+text;return
    L.insert(r[-1]+1 if len(r) else i+1,'exp: '+text.lstrip())
exec(open(sys.argv[1]).read())
for f,L in files.items(): open(f,'w').write('\n'.join(L))
