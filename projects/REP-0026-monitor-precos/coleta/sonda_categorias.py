"""Sonda temporária: descobre as categorias da KaBuM para placa de vídeo, processador e SSD. Será removida."""
import json, re, sys, time, urllib.request
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from coletar import UA

API = ('https://servicespub.prod.api.aws.grupokabum.com.br/catalog/v2/products-by-category/'
       '{slug}?page_number=1&page_size=20&facet_filters=&sort=most_searched')


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except Exception as e:  # noqa: BLE001
        return getattr(e, 'code', None), str(e)


st, html = get('https://www.kabum.com.br/hardware')
print('hardware page', st, len(html))
slugs = sorted(set(re.findall(r'["\'(/](hardware/[a-z0-9\-/]+)', html)))
print('slugs found:', len(slugs))
for s in slugs[:200]:
    print('  ', s)
cands = ['hardware/placa-de-video-vga', 'hardware/placa-de-video-vga/placa-de-video-nvidia',
         'hardware/placa-de-video-vga/placa-de-video-amd', 'hardware/processadores',
         'hardware/processadores/processador-amd', 'hardware/processadores/processador-intel',
         'hardware/ssd-2-5', 'hardware/disco-rigido-hd-ssd', 'hardware/ssd', 'hardware/ssd-m-2',
         'hardware/disco-rigido-hd-ssd/ssd-2-5', 'hardware/disco-rigido-hd-ssd/ssd-m2', 'hardware/ssd-2-5/ssd-m-2-nvme']
cands += [s for s in slugs if re.search(r'video|vga|process|ssd|disco|armazen', s)]
vistos = set()
for slug in cands:
    if slug in vistos:
        continue
    vistos.add(slug)
    st, txt = get(API.format(slug=slug))
    try:
        d = json.loads(txt)
        meta = d.get('meta') or {}
        tit = [(i.get('attributes') or {}).get('title', '')[:110] for i in d.get('data', [])[:6]]
        print(f'\n== {slug}: status {st}, total_items {meta.get("total_items_count")}, pages {meta.get("total_pages_count")}')
        for t in tit:
            print('   -', t)
        if d.get('data'):
            a = d['data'][0].get('attributes', {})
            print('   keys:', sorted(a.keys())[:40])
    except ValueError:
        print(f'\n== {slug}: status {st}, not json: {txt[:120]}')
    time.sleep(1)
