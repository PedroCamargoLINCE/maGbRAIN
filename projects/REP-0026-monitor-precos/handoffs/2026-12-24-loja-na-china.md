# Passagem: preço de loja na China por fonte aberta

- Data e participante: 2026-12-24, PedroCamargoLINCE
- Agente/ambiente: Claude Code (nuvem)
- Ideia e Issue: REP-0026
- Branch: `claude/project-thread-evan9i`
- Objetivo desta contribuição: ter preço da China para mais peças sem depender de aprovação

## O que mudou
- `coleta/china.py`: lê a pesquisa mensal frocloud (CC BY 4.0) e o yuan do Banco Central; grava `app/dados/china/referencia.json` no workflow diário.
- `app/montar.html`: o cartão "China" usa esse preço (`lojaChina`, `interno: true`) quando não há anúncio do AliExpress. Fica fora da mistura.
- `app/fontes.html`: crédito, licença e data da pesquisa.

## Verificações e evidências
`python -m unittest discover -s tests` (novos: `tests/test_monitor_china.py` e um caso em `tests/test_monitor_onde.py`) e Chromium em 390 px. A leitura do yuan só roda no GitHub: o Banco Central não é acessível daqui.

## Pendências e bloqueios
- A pesquisa mais recente é de outubro de 2026, e o autor pode não continuar.
- Não consegui abrir o repositório original; a licença foi lida na cópia do tubatools.
- A API oficial do AliExpress continua sendo o caminho para preço de encomenda (`2026-12-24-aliexpress-api.md`).

## Próxima ação concreta
Conferir se `referencia.json` foi gravado pelo workflow "Monitor de preços (China e EUA)".

## Estado da tarefa
Concluída com o merge e a primeira leitura.
