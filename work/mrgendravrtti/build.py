#!/usr/bin/env python3
"""Build mrgendravrtti-taiyaku.html from data/*.txt

Data format (line based):
  @CH n | 和題 | skt title | verse range label
  @SEC n.m | 和題 | skt
  @B kind | ref | folio | kada topic
      kind: v=vṛtti, m=mūla verse, q=quote, c=colophon/verse of commentator, lac=lacuna
      for m: ref like "2.5" or "2.5-6" or "y5"; text lines optional (default from mula.json)
  following lines: IAST text (joined with spaces; a line '/' forces <br>)
  = Japanese translation paragraph
  ! note paragraph (解説)
  > quotation paragraph inside translation (blockquote)
"""
import re, json, html, sys, glob, os
from indic_transliteration import sanscript as S

D = os.path.dirname(os.path.abspath(__file__))
MULA = json.load(open(os.path.join(D, '..', 'mula.json')))

def deva(t):
    t = t.replace('’', '\u0001').replace('‘', '\u0002')
    t = re.sub(r"([kgṅcjñṭḍṇtdnpbmyrlvśṣs])\s+(?=[a-zāīūṛṝḷṅñṭḍṇśṣ'])", r'\1', t)
    t = t.replace(" '", "'").replace("'", 'ऽ')
    parts = re.split(r'(\[[^\]]*\]|\d+)', t)
    out = []
    for p in parts:
        if re.fullmatch(r'\d+', p or ''):
            out.append(p.translate(str.maketrans('0123456789', '०१२३४५६७८९')))
        elif p.startswith('[') and p.endswith(']'):
            out.append('[' + S.transliterate(p[1:-1], S.IAST, S.DEVANAGARI) + ']')
        else:
            out.append(S.transliterate(p, S.IAST, S.DEVANAGARI))
    r = ''.join(out)
    r = r.replace('\u0001', '’').replace('\u0002', '‘')
    r = r.replace('ऽ ', 'ऽ').replace(' ऽ', ' ऽ')
    r = r.replace('||', '॥').replace('|', '।')
    return r

def esc(s):
    return html.escape(s, quote=False)

def inline(s):
    # allow *x* for <i>x</i> (IAST words) in Japanese
    s = esc(s)
    s = re.sub(r'\*([^*]+)\*', r'<i>\1</i>', s)
    s = re.sub(r'\*\*', '', s)
    return s

def _parse(tok):
    m = re.fullmatch(r'(\d+)([a-f]*)', tok)
    return int(m.group(1)), m.group(2)

def verse_parts(r):
    """'2.5' '2.5-6' '2.16-17ab' '2.17cd-18ab' 'y5' -> [(key, halfspec)]"""
    r = r.strip()
    if r.startswith('y'):
        pre, v = 'MrgT_4.', r[1:]
    else:
        p, v = r.split('.', 1)
        pre = 'MrgT_1,%s.' % p
    if '-' in v:
        a, b = v.split('-')
        (na, ha), (nb, hb) = _parse(a), _parse(b)
    else:
        na, ha = _parse(v); nb, hb = na, ha
    out = []
    for n in range(na, nb + 1):
        h = ''
        if n == na and ha: h = ha
        if n == nb and hb and n != na: h = hb
        if na == nb: h = ha
        out.append((pre + str(n), h))
    return out

def mula_key(r):
    return [k for k, h in verse_parts(r)]

def mlabel(r):
    if r.startswith('y'):
        return 'yp ' + r[1:].replace('-', '–')
    return r.replace('-', '–')

chapters = []
cur_ch = cur_sec = cur_b = None
for f in sorted(glob.glob(os.path.join(D, 'data', 'p*.txt'))):
    for line in open(f, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'):
            continue
        if line.startswith('@CH'):
            a = [x.strip() for x in line[3:].split('|')]
            cur_ch = dict(n=a[0], ja=a[1], sk=a[2], rng=a[3] if len(a) > 3 else '', secs=[])
            chapters.append(cur_ch)
            cur_sec = None
            continue
        if line.startswith('@SEC'):
            a = [x.strip() for x in line[4:].split('|')]
            cur_sec = dict(n=a[0], ja=a[1], sk=a[2] if len(a) > 2 else '', blocks=[])
            cur_ch['secs'].append(cur_sec)
            continue
        if line.startswith('@B'):
            a = [x.strip() for x in line[2:].split('|')]
            while len(a) < 4:
                a.append('')
            cur_b = dict(kind=a[0], ref=a[1], fol=a[2], topic=a[3], src=[], tr=[], ex=[])
            if cur_sec is None:
                cur_sec = dict(n='', ja='', sk='', blocks=[])
                cur_ch['secs'].append(cur_sec)
            cur_sec['blocks'].append(cur_b)
            continue
        if line.startswith('='):
            cur_b['tr'].append(('p', line[1:].strip()))
        elif line.startswith('>'):
            cur_b['tr'].append(('q', line[1:].strip()))
        elif line.startswith('!'):
            cur_b['ex'].append(line[1:].strip())
        else:
            cur_b['src'].append(line.strip())

# numbering
bno = 0
VSET = set()
last_fol = ''
for ch in chapters:
    for sec in ch['secs']:
        for b in sec['blocks']:
            bno += 1
            b['id'] = 'b%d' % bno
            if b['fol']:
                last_fol = b['fol']
            b['folio'] = last_fol
            if b['kind'] == 'm':
                VSET.update(mula_key(b['ref']))

def render_src(b):
    if b['kind'] == 'm':
        if b['src']:
            lines = ' '.join(b['src']).split(' / ')
            nums = rng(b['ref'][1:] if b['ref'].startswith('y') else b['ref'].split('.', 1)[1])
            return '<br>'.join(esc(deva(l)) for l in lines) + ' ॥<span class="kno">%s</span>' % mlabel(b['ref'])
        out = []
        for k, half in verse_parts(b['ref']):
            ls = MULA.get(k)
            if not ls:
                print('missing verse', k, file=sys.stderr)
                continue
            ls = [l for l in ls if not l.startswith('#')]
            num = k.split('.')[-1]
            if half:
                idx = {'ab': [0], 'cd': [1], 'ef': [2], 'abcd': [0, 1], 'cdef': [1, 2]}.get(half, [0])
                ls = [ls[i] for i in idx if i < len(ls)]
            dl = [esc(deva(l)) for l in ls]
            for i in range(len(dl) - 1):
                dl[i] += ' ।'
            if half and not (half.endswith('d') and len(MULA[k]) == 2) and not half.endswith('f'):
                dl[-1] += ' ।'
            else:
                dl[-1] += ' ॥ %s ॥' % deva(num)
            out.append('<br>'.join(dl))
        return '<br>'.join(out) + '<span class="kno">%s</span>' % mlabel(b['ref'])
    txt = ' '.join(b['src'])
    parts = txt.split(' / ')
    return '<br>'.join(esc(deva(p)) for p in parts)

def render_tr(b):
    o = []
    q = []
    for k, t in b['tr']:
        if k == 'q':
            q.append('<p>%s</p>' % inline(t))
            continue
        if q:
            o.append('<blockquote class="q">%s</blockquote>' % ''.join(q)); q = []
        o.append('<p>%s</p>' % inline(t))
    if q:
        o.append('<blockquote class="q">%s</blockquote>' % ''.join(q))
    return ''.join(o)

KIND = {'v': '', 'm': ' sutra root', 'q': ' quote', 'c': ' quote', 'lac': ' quote'}

def refline(b, ch):
    fol = '<span class="pg">f.%s</span>' % b['folio'] if b['folio'] else ''
    if b['kind'] == 'm':
        lab = 'Mṛg %s' % mlabel(b['ref'])
    elif b['kind'] == 'v':
        lab = 'Vṛtti' + (' ad %s' % mlabel(b['ref']) if b['ref'] else '')
    else:
        lab = b['ref'] or ''
    return '<span class="ref">%s %s</span>' % (fol, esc(lab))

body = []
for ch in chapters:
    cid = 's%s' % ch['n']
    body.append('<section id="%s" class="wrap">' % cid)
    eyebrow = '第%s章' % ch['n'] if ch['n'] != 'Y' else 'ヨーガ部'
    body.append('<div class="chapter-band" id="%s-top"><div class="eyebrow">%s</div><h2 class="ch-title">%s</h2><p class="deva-title" lang="sa">%s</p><p class="muted ia" lang="sa-Latn">%s　<span class="pg">%s</span></p></div>'
                % (cid, eyebrow, esc(ch['ja']), esc(deva(ch['sk'])), esc(ch['sk']), esc(ch['rng'])))
    for sec in ch['secs']:
        if sec['n']:
            sec['id'] = 'h' + sec['n'].replace('.', '-')
            body.append('<h3 class="sub-h" id="%s"><span class="snum">§%s</span>%s <span class="sk"><i>%s</i></span></h3>'
                        % (sec['id'], sec['n'], esc(sec['ja']), esc(sec['sk'])))
        for b in sec['blocks']:
            ex = ''
            if b['ex']:
                ex = '<div class="exp"><span class="lbl">解説</span>%s</div>' % ''.join('<p>%s</p>' % inline(x) for x in b['ex'])
            if b['kind'] == 'lac':
                body.append('<div class="mula quote" id="%s">\n  %s\n  <div class="tr"><p>%s</p></div>%s\n</div>' % (b['id'], refline(b, ch), render_tr(b) or '', ex))
                continue
            body.append('<div class="mula%s" id="%s">\n  %s\n  <div class="src deva" lang="sa">%s</div>\n  <div class="tr">%s</div>%s\n</div>'
                        % (KIND[b['kind']], b['id'], refline(b, ch), render_src(b), render_tr(b), ex))
    body.append('</section>')

nverses = len(VSET)
NCH = sum(1 for c in chapters if c['n'] != 'Y')
NYV = sum(1 for k in VSET if k.startswith('MrgT_4.'))
# map
maprows = []
for ch in chapters:
    subs = '・'.join(esc(s['ja']) for s in ch['secs'] if s['n'])
    lab = ch['n'] if ch['n'] != 'Y' else 'yp'
    maprows.append('<tr><td class="num">%s</td><td class="k"><a href="#s%s">%s</a><span class="sm">%s</span></td><td class="num">%s</td><td class="sm">%s</td></tr>'
                   % (lab, ch['n'], esc(ch['ja']), esc(ch['sk']), esc(ch['rng']), subs or '—'))

# kada
def kada():
    o = ['<ol>']
    for ch in chapters:
        lab = ('第%s章' % ch['n']) if ch['n'] != 'Y' else 'ヨーガ部'
        o.append('<li class="l1"><a href="#s%s"><span class="n">%s</span>%s　%s</a><span class="s">%s</span>'
                 % (ch['n'], ch['n'] if ch['n'] != 'Y' else 'Y', lab, esc(ch['ja']), esc(ch['sk'])))
        secs = [s for s in ch['secs'] if s['n']]
        if secs:
            o.append('<ol>')
            for s in secs:
                o.append('<li class="l2"><a href="#%s"><span class="n">§%s</span>%s</a><span class="s">%s</span>' % (s['id'], s['n'], esc(s['ja']), esc(s['sk'])))
                items = []
                k3 = 0
                for b in s['blocks']:
                    if not b['topic']:
                        continue
                    if b['kind'] == 'm':
                        k3 += 1
                        items.append(['l3', b, '%s.%d' % (s['n'], k3), []])
                    else:
                        if items and items[-1][0] == 'l3' and items[-1][1]['kind'] == 'm':
                            par = items[-1]
                            par[3].append(b)
                        else:
                            k3 += 1
                            items.append(['l3', b, '%s.%d' % (s['n'], k3), []])
                if items:
                    o.append('<ol>')
                    for _, b, num, kids in items:
                        v = '<span class="v">%s偈</span>' % mlabel(b['ref']) if b['kind'] == 'm' else ''
                        o.append('<li class="l3"><a href="#%s"><span class="n">%s</span>%s</a>%s' % (b['id'], num, inline(b['topic']), v))
                        if kids:
                            o.append('<ol>')
                            for j, kb in enumerate(kids, 1):
                                o.append('<li class="l4"><a href="#%s"><span class="n">%s.%d</span>%s</a></li>' % (kb['id'], num, j, inline(kb['topic'])))
                            o.append('</ol>')
                        o.append('</li>')
                    o.append('</ol>')
                o.append('</li>')
            o.append('</ol>')
        o.append('</li>')
    o.append('</ol>')
    return ''.join(o)

nav = ''.join('<li><a href="#s%s"><b>%s</b>%s</a></li>' % (ch['n'], ch['n'] if ch['n'] != 'Y' else 'Y',
              esc(ch['ja'] if len(ch['ja']) <= 12 else ch['ja'][:11] + '…')) for ch in chapters)

exec(open(os.path.join(D, 'front.py'), encoding='utf-8').read())
tmpl = open(os.path.join(D, 'page.tmpl'), encoding='utf-8').read()
out = (open(os.path.join(D, 'head.html'), encoding='utf-8').read()
       + tmpl.replace('{{NAV}}', nav).replace('{{MAP}}', '\n'.join(maprows)).replace('{{KADA}}', kada())
       .replace('{{BODY}}', '\n'.join(body)).replace('{{NBLOCKS}}', str(bno)).replace('{{NVERSES}}', str(nverses)).replace('{{HERO}}', HERO).replace('{{INTRO}}', INTRO).replace('{{FOOTER}}', FOOTER)
       .replace('{{NB}}', str(bno)).replace('{{NV}}', str(nverses - NYV)).replace('{{NY}}', str(NYV)))
outp = sys.argv[1] if len(sys.argv) > 1 else os.path.join(D, 'mrgendravrtti-taiyaku.html')
open(outp, 'w', encoding='utf-8').write(out)
print('blocks', bno, 'verses', nverses, 'chapters', len(chapters), '->', outp)
