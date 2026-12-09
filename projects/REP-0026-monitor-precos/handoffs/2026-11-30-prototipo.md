# Passagem de trabalho

- Data e participante: 2026-11-30, PedroCamargoLINCE
- Agente/ambiente (opcional): Claude Code, contêiner Linux sem acesso de rede às lojas
- Ideia e Issue: REP-0026, sem Issue
- Branch, commit e PR: claude/project-thread-cr71f4
- Objetivo desta contribuição: registrar a ideia e entregar o primeiro protótipo funcional do monitor, com dados reais

## O que mudou
Ideia em `ideas/REP-0026-monitor-precos/IDEA.md`. Projeto em `projects/REP-0026-monitor-precos/` com dashboard (`app/`), dados iniciais (`app/dados/`) e coletor (`coleta/coletar.py`). Workflow diário em `.github/workflows/monitor-precos.yml`. Histórico de dois anos pelo Arquivo da Internet em `coleta/historico_arquivo.py` e `.github/workflows/monitor-precos-historico.yml` (manual), pedido pelo proponente depois da primeira versão. Página incluída em `scripts/build_site.py` como `monitor-precos/`. Testes em `tests/test_monitor_precos.py`.

## Verificações e evidências
- `python -m unittest discover -s tests` e `python scripts/build_site.py` passam.
- Dashboard aberto no Chromium (Playwright) em 1200 px e 390 px, claro e escuro, sem erros no console e sem rolagem horizontal.
- Fontes pesquisadas: a API de catálogo da KaBuM respondeu com 1.634 itens de memória (17 páginas de 100); a página de spot da TrendForce mostrou as tabelas de spot, pente e contrato. Escorregaopreco não tinha histórico para os produtos testados; Zoom bloqueia leitura automática; o Arquivo da Internet foi bloqueado no ambiente usado.
- Não executado: o coletor e o script do histórico contra os sites reais (sem rede no ambiente). A página foi conferida com um histórico de teste gerado localmente, que não está no repositório.

## Pendências e bloqueios
Ver STATUS.md: rodar a primeira coleta depois do merge e publicar o campo `site`.

## Próxima ação concreta
Na aba Actions, rodar "Monitor de preços (coleta diária)" (workflow_dispatch) e conferir `projects/REP-0026-monitor-precos/app/dados/indice.csv`.

## Estado da tarefa
Parcial: protótipo pronto, coleta automática ainda não testada na rede real.
