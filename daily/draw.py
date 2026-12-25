"""Draw a day's candidates at random from the archives, leaving out every picture already shown.

python3 daily/draw.py WORKDIR     writes candidates.json, a preview of each and contact sheets into WORKDIR
"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import archives as A

root, work = Path(__file__).resolve().parent.parent, Path(sys.argv[1]).resolve()
work.mkdir(parents=True, exist_ok=True)
used = {(p['src'], p['id']) for f in (root / 'days').glob('*.json') for d in json.loads(f.read_text())['pairs'] for p in (d['a'], d['b'])}
HOW_MANY = dict(nasa=66, nasa_micro=2, wellcome=16, cil=16, cdc=16, nffa=18)


def draw(k):
    try:
        return A.DRAW[k](HOW_MANY[k])
    except Exception as e:
        print(k, 'could not be reached:', e)
        return []


with ThreadPoolExecutor(5) as t:
    found = [c for l in t.map(draw, HOW_MANY) for c in l if (c['src'], c['id']) not in used]


def save(ic):
    n, c = ic
    c['n'] = A.SOURCES[c['src']] + '%03d' % n
    f = work / (c['n'] + '.jpg')
    try:
        f.write_bytes(c.pop('data', None) or A.get(c['preview']))
        subprocess.run(['identify', str(f)], check=True, capture_output=True)
        return c
    except Exception as e:
        print('no preview', c['src'], c['id'], e)


with ThreadPoolExecutor(10) as t:
    found = [c for c in t.map(save, enumerate(found)) if c]
(work / 'candidates.json').write_text(json.dumps(found, indent=1, ensure_ascii=False))
for name, want in (('sheet_nasa', lambda c: c['src'] == 'nasa' and not c.get('micro')), ('sheet_micro', lambda c: c['src'] != 'nasa' or c.get('micro'))):
    files = [str(work / (c['n'] + '.jpg')) for c in found if want(c)]
    if files:
        subprocess.run(['montage', '-label', '%t', *files, '-thumbnail', '200x170', '-geometry', '204x174+2+2', '-tile', '10x', '-pointsize', '13', str(work / (name + '.jpg'))], check=True)
print({k: sum(c['src'] == k for c in found) for k in A.SOURCES}, 'in', work)
