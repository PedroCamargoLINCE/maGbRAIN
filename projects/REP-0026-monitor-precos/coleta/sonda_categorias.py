"""Sonda temporária: confere o reconhecimento de modelos nos catálogos reais da KaBuM. Será removida."""
import collections, json, sys, time
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import componentes as c
from coletar import baixar

for comp, conf in c.COMPONENTES.items():
    ok, fora, pagina, total = [], [], 1, 1
    while pagina <= total and pagina <= 60:
        d = json.loads(baixar(c.KABUM.format(categoria=conf['categoria'], pagina=pagina)))
        total = int((d.get('meta') or {}).get('total_pages_count') or 1)
        for it in d.get('data', []):
            p = c.ler_produto(comp, it)
            (ok if p else fora).append(p or it.get('attributes', {}).get('title', ''))
        pagina += 1
        time.sleep(1)
    validos = [p for p in ok if p['disponivel'] and not p['marketplace'] and p['efetivo']]
    print(f'\n##### {comp}: {len(ok)} reconhecidos, {len(fora)} fora, {len(validos)} no índice')
    cont = collections.Counter(p['grupo'] for p in validos)
    print('grupos:', cont.most_common(60))
    print('fora (amostra):')
    for t in fora[:70]:
        print('   -', t[:120])
    for g, _ in cont.most_common(5):
        precos = sorted(p['efetivo'] for p in validos if p['grupo'] == g)
        print(f'   {g}: {precos[:3]} ... {precos[-3:]}')
