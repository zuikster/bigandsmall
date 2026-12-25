"""Add a day, or only check the days and rewrite days.js.

python3 daily/build.py WORKDIR 2026-12-25     reads WORKDIR/picks.json, fetches the twelve pictures at full size, writes the day
python3 daily/build.py                        checks every day and writes days.js

picks.json: a list of six {"a": NASA, "b": microscope}, each side {"n": candidate number, "title", "text", "credit" (optional), "crop" (optional)}.
crop is [left, top, right, bottom] as fractions of the picture, to cut off a burned-in label strip.
"""
import datetime, io, json, re, sys, warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageCms, ImageOps
import archives as A

warnings.filterwarnings('ignore')
Image.MAX_IMAGE_PIXELS = 400_000_000
root = Path(__file__).resolve().parent.parent
LONG = 1600


def srgb(im):
    icc = im.info.get('icc_profile')
    im = ImageOps.exif_transpose(im)
    if im.mode.startswith('I;16') or im.mode == 'I':
        im = im.point(lambda v: v / 256).convert('L')
    im = im.convert('RGB') if im.mode != 'CMYK' or not icc else im
    if icc:
        try:
            im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)), ImageCms.createProfile('sRGB'), outputMode='RGB')
        except Exception:
            im = im.convert('RGB')
    return im


def add(work, date):
    datetime.date.fromisoformat(date)
    found = {c['n']: c for c in json.loads((work / 'candidates.json').read_text())}
    picks = json.loads((work / 'picks.json').read_text())

    def make(p):
        c = found[p['n']]
        im = srgb(Image.open(io.BytesIO(A.full(c))))
        if p.get('crop'):
            l, t, r, b = p['crop']
            im = im.crop((round(l * im.width), round(t * im.height), round(r * im.width), round(b * im.height)))
        im.thumbnail((LONG, LONG), Image.LANCZOS)
        name = c['src'] + '-' + re.sub(r'[^A-Za-z0-9_-]', '_', c['id'].split('/')[1] if c['src'] == 'nffa' else c['id']) + '.webp'
        im.save(root / 'img' / name, quality=82, method=5)
        return dict(src=c['src'], id=c['id'], title=p['title'], text=p['text'], credit=p.get('credit') or c['credit'], url=c['url'], img='img/' + name, w=im.width, h=im.height)
    with ThreadPoolExecutor(6) as t:
        made = list(t.map(make, [d[k] for d in picks for k in 'ab']))
    (root / 'days' / (date + '.json')).write_text(json.dumps(dict(date=date, pairs=[dict(a=made[i], b=made[i + 1]) for i in range(0, len(made), 2)]), ensure_ascii=False, indent=1) + '\n')


def check():
    days, bad, seen = {}, [], {}
    for f in sorted((root / 'days').glob('*.json')):
        d = json.loads(f.read_text())
        k = f.stem
        if len(d['pairs']) != 6:
            bad.append('%s: %d pairs, needs 6' % (k, len(d['pairs'])))
        if len({p['b']['src'] for p in d['pairs']}) < 3:
            bad.append(k + ': the microscope pictures come from fewer than three archives')
        for p in d['pairs']:
            if p['a']['src'] != 'nasa':
                bad.append('%s %s: the left picture must be from NASA' % (k, p['a']['id']))
            for x in (p['a'], p['b']):
                who = '%s %s' % (k, x['id'])
                bad += ['%s: no %s' % (who, y) for y in ('title', 'text', 'credit', 'url') if not x.get(y)]
                if len(x['text']) > 230:
                    bad.append(who + ': caption is longer than 230 characters')
                if min(x['w'], x['h']) < 500 or max(x['w'], x['h']) < 800:
                    bad.append('%s: too small, %d x %d' % (who, x['w'], x['h']))
                if (x['src'] == 'nffa' and 'CC BY 4.0' not in x['credit']) or (x['src'] == 'wellcome' and not re.search('CC BY 4.0|CC0|public domain', x['credit'])) or (x['src'] in ('cil', 'cdc') and 'public domain' not in x['credit']):
                    bad.append(who + ': the credit must state the licence')
                if '{' in x['credit'] or 'UNKNOWN' in x['credit']:
                    bad.append(who + ': broken credit')
                if not (root / x['img']).exists():
                    bad.append(who + ': picture file missing')
                if (x['src'], x['id']) in seen:
                    bad.append('%s: already shown on %s' % (who, seen[x['src'], x['id']]))
                seen[x['src'], x['id']] = k
        days[k] = d['pairs']
    if bad:
        sys.exit('\n'.join(bad))
    (root / 'days.js').write_text('// Written by daily/build.py from days/*.json. a = NASA, b = microscope.\nconst DAYS=' + json.dumps(days, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print(len(days), 'days,', len(seen), 'pictures. days.js written.')


if len(sys.argv) > 2:
    add(Path(sys.argv[1]).resolve(), sys.argv[2])
check()
