#!/usr/bin/env python3
"""Assemble nareshvarapariksa-taiyaku.html from units.json + tr/*.txt chunk files."""
import json, re, glob, html, sys
from indic_transliteration import sanscript as S

U = {u['id']: u for u in json.load(open('/home/user/np/units.json'))}
# Readings of Watson (2006) critical edition for the passages it covers
import os
_W = '/home/user/np/watson/wmap.json'
if os.path.exists(_W):
    for _k, _v in json.load(open(_W)).items():
        U[_k] = dict(U[_k], t=_v)
ORDER = list(U)
MODEL = open('/home/user/kadambari/paramoksanirasa-taiyaku.html').read()
CSS = MODEL[MODEL.find('<style>'):MODEL.find('</style>') + 8]
EXTRA_CSS = """
<style>
.ch-band{padding-block:56px 8px;margin-top:40px;border-top:3px double var(--line)}
.ch-band .eyebrow{display:block;margin-bottom:.3em}
.ch-band h2{font-size:clamp(1.7rem,5.5vw,2.4rem)}
.ch-band .sk{font-family:var(--f-ia);font-style:italic;color:var(--muted);font-size:.95rem;display:block;margin-top:.3em}
.ch-band p{margin-top:1em}
tr.grp td a{color:var(--ink);text-decoration:none}
.mula.rk{border-left-color:var(--tz)}
</style>
"""

def ids_in(a, b):
    i, j = ORDER.index(a), ORDER.index(b)
    return ORDER[i:j + 1]

def deva(t):
    t = t.replace('\\', '.')
    t = re.sub(r'\s*-\s+', ' — ', t)
    t = re.sub(r'-\s*$', ' —', t)
    t = re.sub(r",\s*-", ' —', t)
    d = S.transliterate(t, S.IAST, S.DEVANAGARI)
    d = d.replace(' / ', '<br>')
    d = re.sub(r'।।', '॥', d)
    d = d.replace('||', '॥').replace('|', '।')
    return d

def iast_disp(t):
    return html.escape(t).replace(' / ', '<br>')

def parse_chunks():
    items = []
    for f in sorted(glob.glob('/home/user/np/tr/*.txt')):
        cur = None
        for line in open(f, encoding='utf-8'):
            line = line.rstrip('\n')
            if not line.strip() or line.startswith('#'):
                continue
            if line.startswith('@K '):
                n, ja, sk, *rest = [x.strip() for x in line[3:].split('|')]
                cur = {'kind': 'K', 'n': n, 'ja': ja, 'sk': sk, 'intro': rest[0] if rest else ''}
                items.append(cur)
            elif line.startswith('@s ') or line.startswith('@h '):
                n, ja, sk = [x.strip() for x in line[3:].split('|')]
                cur = {'kind': line[1], 'n': n, 'ja': ja, 'sk': sk}
                items.append(cur)
            elif line.startswith('@b '):
                parts = [x.strip() for x in line[3:].split('|')]
                rng = parts[0]
                typ = parts[1] if len(parts) > 1 else 'c'
                ref = parts[2] if len(parts) > 2 else ''
                a, _, b = rng.partition('..')
                ids = ids_in(a, b or a)
                cur = {'kind': 'b', 'ids': ids, 'typ': typ, 'ref': ref, 'tr': [], 'exp': [], 'fix': [], 'text': None}
                items.append(cur)
            elif line.startswith('tr:'):
                cur['tr'].append(line[3:].strip())
            elif line.startswith('exp:'):
                cur['exp'].append(line[4:].strip())
            elif line.startswith('fix:'):
                o, n = line[4:].split('=>')
                cur['fix'].append((o.strip(), n.strip()))
            elif line.startswith('text:'):
                cur['text'] = line[5:].strip()
            else:
                raise SystemExit(f'{f}: bad line: {line[:80]}')
    return items

def main():
    items = parse_chunks()
    # assign section numbering / verse ranges
    secs = []
    cursec = None
    lastk = {}
    body = []
    bno = 0
    used = set()
    curK = None
    open_section = False
    for it in items:
        if it['kind'] == 'K':
            if open_section:
                body.append('</section>'); open_section = False
            curK = it
            it['secs'] = []
            secs.append(it)
            body.append(f'<section id="ch{it["n"]}" class="wrap ch-band"><span class="eyebrow">第{it["n"]}章</span>'
                        f'<h2>{it["ja"]}</h2><span class="sk" lang="sa-Latn">{it["sk"]}</span>'
                        + (f'<p>{it["intro"]}</p>' if it['intro'] else '') + '</section>')
        elif it['kind'] == 's':
            if open_section:
                body.append('</section>')
            sid = 's' + it['n'].replace('.', '-')
            it['id'] = sid; it['subs'] = []; it['verses'] = []
            curK['secs'].append(it); cursec = it
            body.append(f'<section id="{sid}" class="wrap">\n  <div class="sec-head"><span class="sec-no">{it["n"]}</span><h2>{it["ja"]}</h2>'
                        f'<span class="sub"><span class="ia" lang="sa-Latn">{it["sk"]}</span> @@PG{sid}@@</span></div>')
            open_section = True
        elif it['kind'] == 'h':
            hid = 'h' + it['n'].replace('.', '-')
            it['id'] = hid
            cursec['subs'].append(it)
            sk = f' <span class="sk"><i>{it["sk"]}</i></span>' if it['sk'] else ''
            body.append(f'<h3 class="sub-h" id="{hid}"><span class="snum">{it["n"]}</span>{it["ja"]}{sk}</h3>')
        else:
            for i in it['ids']:
                if i in used and it['text'] is None:
                    print('WARN duplicate', i, file=sys.stderr)
                used.add(i)
            bno += 1
            k = U[it['ids'][0]]['k']
            if it['text'] is not None:
                t = it['text']
            else:
                t = ' '.join(U[i]['t'] for i in it['ids']) if it['typ'] != 'k' and it['typ'] != 'q' else ' / '.join(U[i]['t'] for i in it['ids'])
            if it['typ'] == 'c':
                t = t.replace(' / ', ' ')
            for o, n in it['fix']:
                if o not in t:
                    print('WARN fix not found', it['ids'][0], o, file=sys.stderr)
                t = t.replace(o, n)
            typ = it['typ']
            ref = it['ref']
            cls = 'mula'
            if typ == 'k':
                cls += ' sutra'
                m = re.match(r'NP (\d+)\.(\d+)', ref)
                if m:
                    lastk[k] = m.group(2)
                    cursec['verses'].append(int(m.group(2)))
            elif typ == 'q':
                cls += ' quote'
                ref = ref or '引用'
            elif typ == 'r':
                cls += ' sutra rk'
                ref = ref or 'Rāmakaṇṭha'
            else:
                ref = ref or (f'Prakāśa ad {k}.{lastk[k]}' if k in lastk else 'Prakāśa')
            src = deva(t)
            out = [f'<div class="{cls}" id="b{bno}">', f'  <span class="ref">{ref}</span>',
                   f'  <div class="src deva" lang="sa">{src}</div>']
            trh = ''.join(f'<p>{p}</p>' for p in it['tr'])
            line = f'  <div class="tr">{trh}</div>'
            if it['exp']:
                line += '<div class="exp"><span class="lbl">解説</span>' + ''.join(f'<p>{p}</p>' for p in it['exp']) + '</div>'
            out.append(line)
            out.append('</div>')
            body.append('\n'.join(out))
    if open_section:
        body.append('</section>')
    missing = [i for i in ORDER if i not in used]
    print(f'blocks={bno} units used={len(used)} missing={len(missing)}', file=sys.stderr)
    if '--check' in sys.argv and missing:
        print('first missing:', missing[:10], file=sys.stderr)

    def vr(vs):
        if not vs: return '—'
        a, b = min(vs), max(vs)
        return f'k.{a}' if a == b else f'kk.{a}–{b}'
    bodytxt = '\n'.join(body)
    navs, maprows, kada = [], [], []
    for K in secs:
        navs.append(f'<li><a class="chp" href="#ch{K["n"]}">第{K["n"]}章</a></li>')
        maprows.append(f'<tr class="grp"><td colspan="4"><a href="#ch{K["n"]}">第{K["n"]}章　{K["ja"]}</a>（<i>{K["sk"]}</i>）</td></tr>')
        sub = []
        for s in K['secs']:
            short = s['ja'] if len(s['ja']) <= 12 else s['ja'][:11] + '…'
            navs.append(f'<li><a href="#{s["id"]}"><b>{s["n"]}</b>{short}</a></li>')
            r = vr(s['verses'])
            bodytxt = bodytxt.replace(f'@@PG{s["id"]}@@', f'<span class="pg">{r}</span>' if r != '—' else '')
            subs = '・'.join(h['ja'] for h in s['subs']) or '—'
            maprows.append(f'<tr><td class="num">§{s["n"]}</td><td class="k"><a href="#{s["id"]}">{s["ja"]}</a></td><td class="num">{r}</td><td class="sm">{subs}</td></tr>')
            hs = ''.join(f'<li class="l2"><a href="#{h["id"]}"><span class="n">{h["n"]}</span>{h["ja"]}</a>' + (f'<span class="s">{h["sk"]}</span>' if h['sk'] else '') + '</li>' for h in s['subs'])
            sub.append(f'<li class="l1"><a href="#{s["id"]}"><span class="n">{s["n"]}</span>{s["ja"]}</a>' + (f'<span class="s">{s["sk"]}</span>' if s['sk'] else '') + (f'<ol>{hs}</ol>' if hs else '') + '</li>')
        kada.append(f'<li class="l1"><a href="#ch{K["n"]}"><span class="n">第{K["n"]}章</span>{K["ja"]}</a><span class="s">{K["sk"]}</span><ol>{"".join(sub)}</ol></li>')
    tpl = open('/home/user/np/template.html', encoding='utf-8').read()
    page = (tpl.replace('@@CSS@@', CSS + EXTRA_CSS).replace('@@NAV@@', ''.join(navs))
            .replace('@@MAP@@', '\n'.join(maprows)).replace('@@KADA@@', ''.join(kada))
            .replace('@@BODY@@', bodytxt).replace('@@NBLOCKS@@', str(bno)))
    open('/home/user/kadambari/nareshvarapariksa-taiyaku.html', 'w', encoding='utf-8').write(page)

main()
