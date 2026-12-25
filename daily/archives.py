"""The five archives: draw random candidates, and fetch one picture at full size.

Every candidate is a dict: src, id, title, note (the archive's own text), credit, url, thumb (local file).
Only pictures the archive marks as public domain, CC0 or CC BY are returned.
"""
import html, io, json, random, re, subprocess, urllib.parse, urllib.request
from pathlib import Path

UA = {'User-Agent': 'Mozilla/5.0 (compatible; image-diptychs/1.0)'}


SOURCES = dict(nasa='n', wellcome='w', cil='c', cdc='d', nffa='f')  # the letter each candidate's number starts with


def get(url, rng=None, timeout=60):
    h = dict(UA)
    if rng:
        h['Range'] = 'bytes=%d-%d' % rng
    return urllib.request.urlopen(urllib.request.Request(url.replace('http:', 'https:', 1).replace(' ', '%20'), headers=h), timeout=timeout).read()


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()


# ---------- NASA Image and Video Library ----------
NASA_TERMS = """HiRISE dunes|HiRISE crater|HiRISE layers|HiRISE frost|HiRISE gullies|HiRISE polygons|HiRISE ridges|HiRISE south pole|Mars dust|Mars clouds
Cassini rings|Cassini Enceladus|Cassini Dione|Cassini Tethys|Cassini Iapetus|Cassini Hyperion|Cassini Rhea|Cassini Titan|Saturn storm|Saturn hexagon
Juno Jupiter clouds|Jupiter red spot|Io volcano|Europa surface|Ganymede surface|Callisto|Triton|Miranda|Ariel Uranus|Neptune clouds
Pluto surface|Charon|Ceres crater|Vesta surface|Eros asteroid|Bennu surface|comet nucleus|Mercury crater|Mercury MESSENGER surface|Venus Magellan
Apollo lunar surface orbit|Moon crater LROC|Moon far side|Ranger moon|Sun SDO|sunspot|solar flare|solar prominence|corona sun
Hubble nebula|Hubble galaxy|planetary nebula|supernova remnant|Chandra remnant|Spitzer nebula|star cluster|Webb nebula
river delta space station|desert dunes space station|glacier space station|clouds space station|hurricane eye|lake salt space station|reef space station|islands space station|aurora space station|city lights space station
phytoplankton bloom|sea ice MODIS|volcano plume satellite|ASTER river|ASTER desert|ASTER glacier|Landsat delta|cloud vortices|sand sea|lava flow satellite""".replace('\n', '|').split('|')
SKIP = re.compile(r"artist|illustration|concept|diagram|graph|chart|\bmap\b|mosaic of images|animation|simulat|engineer|technician|crew|astronaut|portrait|launch|rover's|wheel|hardware|clean room|poster|logo|patch", re.I)


def nasa(n):
    out = {}
    for term in random.sample(NASA_TERMS, min(len(NASA_TERMS), n)):
        try:
            q = 'https://images-api.nasa.gov/search?media_type=image&page_size=60&q=' + urllib.parse.quote(term)
            items = json.loads(get(q))['collection']['items']
        except Exception as e:
            print('nasa', term, e)
            continue
        random.shuffle(items)
        k = 0
        for i in items:
            d = i['data'][0]
            if SKIP.search(d.get('title', '')) or 'artist' in d.get('description', '').lower() or not i.get('links'):
                continue
            out[d['nasa_id']] = dict(src='nasa', id=d['nasa_id'], title=d['title'], note=text(d.get('description'))[:900],
                                     credit=d.get('secondary_creator') or d.get('photographer') or 'NASA/' + d.get('center', ''), date=d.get('date_created', '')[:10],
                                     url='https://images.nasa.gov/details/' + d['nasa_id'], preview=i['links'][0]['href'])
            k += 1
            if k == 2:
                break
    return random.sample(list(out.values()), min(n, len(out)))


NASA_MICRO = ['S72-53029', 'S72-55208']


def nasa_micro(n):
    """NASA's own electron micrographs of Moon rock. There are only a few."""
    out = []
    for i in NASA_MICRO[:n]:
        d = json.loads(get('https://images-api.nasa.gov/search?nasa_id=' + i))['collection']['items'][0]
        out.append(dict(src='nasa', id=i, title=d['data'][0]['title'], note=text(d['data'][0]['description']), date=d['data'][0]['date_created'][:10],
                        credit='NASA', url='https://images.nasa.gov/details/' + i, preview=d['links'][0]['href'], micro=True))
    return out


def nasa_full(i):
    files = [x['href'] for x in json.loads(get('https://images-api.nasa.gov/asset/' + urllib.parse.quote(i)))['collection']['items']]
    for end in ('~large.jpg', '~orig.jpg', '~medium.jpg', '~orig.png', '~orig.tif'):
        for f in files:
            if f.endswith(end):
                return get(f, timeout=180)
    raise ValueError('no picture file for ' + i)


# ---------- Wellcome Collection ----------
WELLCOME_TERMS = 'pollen SEM|diatom|crystals micrograph|leaf surface SEM|moth wing scales|butterfly wing SEM|polarised light crystals|vitamin crystals|red blood cells SEM|spores SEM|radiolarian|foraminifera|kidney stone SEM|insect eye SEM|bone SEM|velcro SEM|cancer cells SEM|biofilm SEM|plant stem section|yeast SEM|egg SEM|hair SEM|caffeine crystals|soap film|liquid crystal|volvox|neurones micrograph|feather SEM|seed SEM|petal SEM|cartilage micrograph|retina micrograph|fungus SEM|embryo micrograph|drug crystals|blood clot SEM|nanoparticles|tooth SEM'.split('|')
LICENCE = {'cc-by': 'CC BY 4.0', 'cc-0': 'CC0', 'pdm': 'public domain'}
MICRO = re.compile(r'SEM|TEM|microgra|microscop|crystal|cell|polari[sz]ed|pollen|diatom|fluoresc|confocal', re.I)


def wellcome(n):
    out = {}
    for term in random.sample(WELLCOME_TERMS, min(len(WELLCOME_TERMS), max(4, n // 2))):
        try:
            r = json.loads(get('https://api.wellcomecollection.org/catalogue/v2/images?' + urllib.parse.urlencode(
                {'query': term, 'locations.license': 'cc-by,cc-0,pdm', 'pageSize': 40, 'include': 'source.contributors'})))['results']
        except Exception as e:
            print('wellcome', term, e)
            continue
        random.shuffle(r)
        k = 0
        for a in r:
            t, w = a['thumbnail'], a['source']
            by = (t.get('credit') or ', '.join(c['agent']['label'] for c in w.get('contributors', []))).strip().rstrip('.')
            if not MICRO.search(w['title']) or t['license']['id'] not in LICENCE or not by:
                continue
            base = t['url'].replace('/info.json', '')
            out[a['id']] = dict(src='wellcome', id=a['id'], title=w['title'], note='', credit=', '.join(dict.fromkeys([by, 'Wellcome Collection', LICENCE[t['license']['id']]])),
                                url='https://wellcomecollection.org/works/' + w['id'], base=base, preview=base + '/full/400,/0/default.jpg')
            k += 1
            if k == 2:
                break
    return random.sample(list(out.values()), min(n, len(out)))


# ---------- Cell Image Library, public domain electron micrographs only ----------
CIL = 'https://www.cellimagelibrary.org'
CIL_LIST = CIL + '/images?advanced_search=Advanced+Search&public_domain=true&still=true&image_search_parms%5Bimage_mode_bim%5D=scanning+electron+microscopy+(SEM)&per_page=100&page='


def cil(n):
    ids = []
    for p in (1, 2):
        ids += re.findall(r'<a href="/images/(\d+)"><img', get(CIL_LIST + str(p)).decode('utf8', 'replace'))
    out = []
    for i in random.sample(sorted(set(ids)), min(len(set(ids)), n + 6)):
        try:
            h = get(CIL + '/images/' + i).decode('utf8', 'replace')
        except Exception as e:
            print('cil', i, e)
            continue
        if 'public domain' not in text(h).lower():
            continue
        ld = [json.loads(x, strict=False) for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S) if '"license"' in x]
        # credit only what the record itself names, and only where its own licence field says public domain
        who = [text(x) for x in re.findall(r"<dd class='eol_dd'>(.*?)</dd>", (re.search(r'-Names-+>(.*?)<!-+End Names', h, re.S) or [''])[0], re.S)]
        if not ld or 'publicdomain' not in ld[0]['license'] or not who:
            continue
        d = ld[0]
        out.append(dict(src='cil', id=i, title=re.sub(r'^.*?CIL:\d+, |\. CIL\. Dataset$', '', text(d['name'])), note=text(d['description'])[:900],
                        credit='%s, Cell Image Library, CIL:%s, public domain' % (' and '.join(who), i),
                        url=CIL + '/images/' + i, preview='https://cildata.crbs.ucsd.edu/media/thumbnail_display/%s/%s_thumbnailx512.jpg' % (i, i)))
        if len(out) == n:
            break
    return out


# ---------- CDC Public Health Image Library ----------
PHIL = 'https://wwwn.cdc.gov/phil/'
# Runs of record numbers that are rich in electron micrographs.
PHIL_RUNS = [(7000, 13500), (7970, 7984), (8700, 8830), (9950, 10150), (10000, 10150), (11100, 11200), (11700, 11760)]


def cdc_one(i):
    h = get(PHIL + 'Details.aspx?pid=%s' % i, timeout=25).decode('utf8', 'replace')
    f = {k: text(re.sub(r'<!--.*?-->', '', m.group(1), flags=re.S)) if (m := re.search(r'id="lbl%s">(.*?)</span>' % k, h, re.S)) else '' for k in ('Desc', 'CopyRight', 'PhotoCredit', 'Contprov', 'CretDt')}
    if not re.search(r'electron micro', f['Desc'], re.I) or not re.search(r'public domain', f['CopyRight'], re.I) or re.search(r'protected|obtain permission', f['CopyRight'], re.I):
        return None
    who = f['PhotoCredit'] or f['Contprov'].replace('CDC/', '').strip() or 'Photographer not recorded'
    return dict(src='cdc', id=str(i), title=f['Desc'][:90], note=f['Desc'][:900], date=f['CretDt'], credit='%s, CDC Public Health Image Library, public domain' % who,
                url=PHIL + 'Details.aspx?pid=%s' % i, preview=PHIL + 'PHIL_Images/%s/%s_lores.jpg' % (i, i))


def cdc(n):
    from concurrent.futures import ThreadPoolExecutor
    pids = {random.randint(*random.choice(PHIL_RUNS)) for _ in range(n * 9)}

    def one(i):
        try:
            return cdc_one(i)
        except Exception:
            return None
    with ThreadPoolExecutor(8) as t:
        found = [x for x in t.map(one, pids) if x]
    return random.sample(found, min(n, len(found)))


# ---------- NFFA-Europe SEM dataset: ten tar files, read a random slice at a time ----------
NFFA = 'https://b2share.eudat.eu/records/t2v4p-2x965'
NFFA_SETS = {'Biological': 'Biological sample', 'Fibres': 'Fibres', 'Films_Coated_Surface': 'Films and coated surfaces', 'Nanowires': 'Nanowires', 'Particles': 'Particles',
             'Patterned_surface': 'Patterned surface', 'Porous_Sponge': 'Porous sponge', 'Powder': 'Powder', 'MEMS_devices_and_electrodes': 'Micro-machines and electrodes', 'Tips': 'Tips'}
NFFA_CREDIT = 'Aversa, Modarres, Cozzini and Ciancio, NFFA-Europe SEM dataset, CC BY 4.0, label cropped'


def nffa_url(s):
    return '%s/files/%s.tar?download=1' % (NFFA, s)


def nffa_size(s):
    r = urllib.request.urlopen(urllib.request.Request(nffa_url(s), headers=dict(UA, Range='bytes=0-0')), timeout=60)
    return int(r.headers['Content-Range'].split('/')[1])


def tar_members(buf, start):
    """(name, offset, size) of each file whose header lies in this slice. tar headers sit on 512-byte steps."""
    p = 0
    while p + 512 <= len(buf):
        b = buf[p:p + 512]
        if b[257:262] == b'ustar' and b[156:157] in (b'0', b'\0'):
            try:
                size = int(b[124:135].strip(b'\0 ') or b'0', 8)
            except ValueError:
                p += 512
                continue
            yield b[:100].split(b'\0')[0].decode('utf8', 'replace'), start + p + 512, size
            p += 512 + (size + 511) // 512 * 512
        else:
            p += 512


def nffa(n):
    out = []
    names = list(NFFA_SETS)
    random.shuffle(names)
    for s in (names * 3)[:n]:
        try:
            top = nffa_size(s)
            a = random.randrange(0, max(1, top - 3_000_000)) // 512 * 512
            buf = get(nffa_url(s), (a, a + 2_999_999), 120)
            for name, off, size in tar_members(buf, a):
                if name.lower().endswith('.jpg') and off + size <= a + len(buf) and size > 30000:
                    i = name.split('/')[-1][:-4]
                    out.append(dict(src='nffa', id='%s/%s/%d/%d' % (s, i, off, size), title=NFFA_SETS[s], note='Dataset category: %s. The record gives no other description.' % NFFA_SETS[s],
                                    credit=NFFA_CREDIT, url=NFFA, data=buf[off - a:off - a + size]))
                    break
        except Exception as e:
            print('nffa', s, e)
    return out


def full(c):
    """The picture's bytes at the largest useful size."""
    s, i = c['src'], c['id']
    if s == 'nasa':
        return nasa_full(i)
    if s == 'wellcome':
        return get(c['base'] + '/full/2000,/0/default.jpg', timeout=120)
    if s == 'cil':
        return get(CIL + '/download/web_jpeg/image/' + i, timeout=180)
    if s == 'cdc':
        return get(PHIL + 'PHIL_Images/%s/%s.tif' % (i, i), timeout=180)
    if s == 'nffa':
        t, _, off, size = i.split('/')
        return get(nffa_url(t), (int(off), int(off) + int(size) - 1), 120)
    raise ValueError(s)


DRAW = dict(nasa=nasa, nasa_micro=nasa_micro, wellcome=wellcome, cil=cil, cdc=cdc, nffa=nffa)
