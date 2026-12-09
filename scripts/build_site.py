"""Build a static catalog from idea records; Python standard library only."""
import json, re, shutil
from contributions import load_contributions, aggregate
import placar
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STATES=['inbox','exploring','ready','building','trying','done','parked']
def build():
    records=[]
    for p in sorted((ROOT/'ideas').glob('*/IDEA.md')):
        raw=p.read_text(encoding='utf-8')
        front=raw.split('---',2)[1]
        meta=dict(re.findall(r'^([a-z_]+):\s*(.*)$',front,re.M))
        ident=meta['id']; status=meta.get('status','inbox')
        if status not in STATES: raise ValueError(f'{p}: unknown status {status}')
        def section(prefix):
            return next((s.split('\n',1)[1].strip() for s in raw.split('\n## ')[1:] if s.startswith(prefix)), '')
        site=meta.get('site','').strip('"')
        if site and not (site.startswith('https://') or re.fullmatch(r'[a-z0-9-]+/',site)):
            raise ValueError(f'{p}: invalid site URL')
        # Projeto externo (CONTRIBUTING.md): o código vive no repositório de origem; aqui fica só a ficha.
        repo=meta.get('repo','').strip().strip('"').rstrip('/')
        if repo and not re.fullmatch(r'https://[^\s"<>]+',repo):
            raise ValueError(f'{p}: invalid repo URL')
        owner=meta.get('owner','').strip().strip('"')
        records.append(dict(id=ident,title=meta['title'].strip('"'),status=status,site=site,repo=repo,owner='' if owner=='null' else owner,summary=section('Registro'),next=section('Próxima'),path=p.relative_to(ROOT).as_posix()))
    ids=[r['id'] for r in records]
    if len(ids)!=len(set(ids)): raise ValueError('Duplicate IDs')
    people, contributions=load_contributions(ROOT, ids)
    for record in records:
        record['activity']=aggregate(record['id'],people,contributions)
    links=json.loads((ROOT/'site/relations.json').read_text())
    links=[l for l in links if l['source'] in ids and l['target'] in ids]
    out=ROOT/'dist'; out.mkdir(exist_ok=True)
    html=(ROOT/'site/index.html').read_text()
    data=json.dumps(dict(ideas=records,links=links,people=people,contributions=contributions),ensure_ascii=False).replace('<','\\u003c')
    (out/'index.html').write_text(html.replace('/*CATALOG*/',data))
    (out/'.nojekyll').touch()
    # Placar do README (docs/MAPA.md): contado aqui, nunca à mão.
    numbers=placar.stats(records,people,contributions,sum(p.is_dir() for p in (ROOT/'projects').glob('*')))
    (out/'placar.svg').write_text(placar.render(numbers))
    (out/'placar.json').write_text(json.dumps({k:numbers[k] for k in ('ideas','projects','contributions','people')}))
    shutil.copytree(ROOT/'site/assets', out/'assets', dirs_exist_ok=True)
    # Published project pages; a fresh maGbRAIN (scripts/new_group.py) has none of them yet.
    for source, target in [('projects/REP-0014-mag-batas/app','mag-batas'),('projects/REP-0016-rv1a/app','rv1a'),('projects/REP-0012-cerebro-mosca/app','cerebro-mosca'),('projects/REP-0019-notas-semestre/app','notas-semestre'),('projects/REP-0021-sisotool-web/app','sisotool-web'),('projects/REP-0026-monitor-precos/app','monitor-precos'),('projects/REP-0027-ferias-rep/app','ferias-rep')]:
        if (ROOT/source).is_dir():
            shutil.copytree(ROOT/source, out/target, dirs_exist_ok=True)
    # Old published addresses remain compatible; canonical pages belong to REP-0012.
    canonical=out/'cerebro-mosca'
    legacy=out/'mosca-guia'
    if canonical.is_dir():
        shutil.copytree(canonical, legacy, dirs_exist_ok=True)
        for page in canonical.rglob('*.html'):
            relative=page.relative_to(canonical)
            target='https://pedrocamargolince.github.io/maGbRAIN/cerebro-mosca/'+relative.as_posix()
            (legacy/relative).write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url='+target+'"><link rel="canonical" href="'+target+'"><a href="'+target+'">Abrir no Cérebro de mosca</a>')
    print(f'Built {len(records)} ideas and {len(links)} relationships')
if __name__=='__main__': build()


