import json,sys
U=json.load(open('units.json'))
a,b=sys.argv[1],sys.argv[2]
on=False
for u in U:
    if u['id']==a: on=True
    if on: print(f"{u['id']}{' V' if u['v'] else ''}{' +' if u['cont'] else ''}: {u['t']}")
    if u['id']==b: break
