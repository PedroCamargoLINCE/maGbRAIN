"""Histórico de preços a partir do Common Crawl (REP-0026): memória RAM, placa de vídeo, processador e SSD.

Complementa historico_arquivo.py e componentes.py --historico (Arquivo da Internet). Para cada rodada do
Common Crawl desde --desde, acha as páginas de produto da KaBuM, Pichau e Terabyte, reconhece o produto
pelo endereço, baixa a cópia e lê o preço. As leituras entram nos mesmos arquivos do Arquivo da Internet:
  app/dados/arquivo.csv e indice_arquivo.csv (memória RAM);
  app/dados/componentes/<gpu|cpu|ssd>/arquivo.csv e indice_arquivo.csv.
Cada leitura guarda em 'copia' o endereço do registro no índice do Common Crawl. Só biblioteca padrão.
Pode ser interrompido e retomado: cópias já lidas não são baixadas de novo.
Uso: python historico_cc.py [--desde 2024-12] [--paralelo 4] [--minutos 300]
"""
import argparse, datetime as dt, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import commoncrawl as cc  # noqa: E402
import componentes  # noqa: E402
import historico_arquivo as ha  # noqa: E402
from coletar import classificar, ler_csv, DADOS  # noqa: E402

COMPS = ('gpu', 'cpu', 'ssd')


def reconhecer(titulo):
    """('ram', info) ou (componente, info) ou None."""
    info = classificar(titulo)
    if info and ha.e_memoria(titulo):
        return 'ram', info
    for comp in COMPS:
        info = componentes.COMPONENTES[comp]['classificar'](titulo)
        if info:
            return comp, info
    return None


def linha(comp, info, reg, rodada, lido):
    base = {'data': f'{reg["timestamp"][:4]}-{reg["timestamp"][4:6]}-{reg["timestamp"][6:8]}', 'loja': reg['loja'],
            'url': reg['url'], 'titulo': ha.titulo_do_endereco(reg['url']), 'preco': f'{lido[0]:.2f}',
            'disponivel': lido[2], 'metodo': lido[1], 'copia': cc.link(rodada, reg)}
    if comp == 'ram':
        return dict(base, tipo=info['tipo'], gb=info['gb'])
    return dict(base, grupo=info['grupo'], tipo=info.get('tipo', ''), gb=info.get('gb', ''))


def main():
    hoje = dt.date.today()
    ap = argparse.ArgumentParser()
    ap.add_argument('--desde', default=f'{hoje.year - 2}-{hoje.month:02d}')
    ap.add_argument('--paralelo', type=int, default=4)
    ap.add_argument('--minutos', type=float, default=0)
    args = ap.parse_args()
    fim = time.time() + args.minutos * 60 if args.minutos else None

    linhas = {'ram': ler_csv(DADOS / 'arquivo.csv')}
    for comp in COMPS:
        linhas[comp] = ler_csv(componentes.PASTA / comp / 'arquivo.csv')
    sem_preco_path = DADOS / 'commoncrawl_sem_preco.txt'
    sem_preco = set(sem_preco_path.read_text(encoding='utf-8').split()) if sem_preco_path.exists() else set()
    lidas = {l['copia'] for ls in linhas.values() for l in ls} | sem_preco
    novas = {k: 0 for k in linhas}

    def salvar():
        ha.salvar(linhas['ram'])
        for comp in COMPS:
            componentes.salvar_arquivo(comp, linhas[comp])
        sem_preco_path.write_text('\n'.join(sorted(sem_preco)) + '\n', encoding='utf-8')

    def ler(rodada, comp, info, reg):
        lido = ha.ler_preco(cc.html(reg))
        return rodada, comp, info, reg, lido

    rodadas = cc.rodadas(args.desde)
    print(f'{len(rodadas)} rodadas do Common Crawl desde {args.desde}: {", ".join(rodadas)}', flush=True)
    with ThreadPoolExecutor(max_workers=max(1, args.paralelo)) as pool:
        for rodada in rodadas:
            if fim and time.time() > fim:
                print('Tempo esgotado; o próximo run continua de onde parou.', flush=True)
                break
            try:
                regs = cc.paginas(rodada, list(cc.LOJAS_CC))
            except Exception as erro:  # noqa: BLE001
                print(f'{rodada}: não consegui ler o índice ({erro})', file=sys.stderr, flush=True)
                continue
            tarefas = []
            for reg in regs:
                achado = reconhecer(ha.titulo_do_endereco(reg['url']))
                if achado and cc.link(rodada, reg) not in lidas:
                    tarefas.append(pool.submit(ler, rodada, *achado, reg))
            for t in as_completed(tarefas):
                try:
                    rod, comp, info, reg, lido = t.result()
                except Exception as erro:  # noqa: BLE001
                    print(f'  cópia falhou ({erro})', file=sys.stderr)
                    continue
                marca = cc.link(rod, reg)
                lidas.add(marca)
                if lido:
                    linhas[comp].append(linha(comp, info, reg, rod, lido))
                    novas[comp] += 1
                else:
                    sem_preco.add(marca)
            salvar()
            print(f'{rodada}: {len(regs)} páginas das lojas, {len(tarefas)} cópias novas de peças; leituras novas até aqui: {novas}', flush=True)
    salvar()
    print('Pronto: ' + ', '.join(f'{k} {len(v)} leituras ({novas[k]} novas)' for k, v in linhas.items()), flush=True)


if __name__ == '__main__':
    main()
