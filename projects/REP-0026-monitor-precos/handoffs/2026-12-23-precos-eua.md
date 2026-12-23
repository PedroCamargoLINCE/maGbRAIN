# Passagem de trabalho

- Data e participante: 23/12/2026, Pedro (PedroCamargoLINCE)
- Agente/ambiente (opcional): Claude Code
- Ideia e Issue: REP-0026
- Branch, commit e PR: `claude/project-thread-dxdwog`
- Objetivo desta contribuição: preços atuais das lojas dos EUA sem depender da API da Best Buy

## O que mudou
`coleta/eua.py`, `app/dados/eua/`, `app/comprar-eua.html`, a memória dos EUA em "Importar", a sugestão de preço em "Monte seu PC" e um passo no workflow diário. Fonte, alternativas descartadas e limites estão em `INTERNACIONAL.md`.

## Verificações e evidências
Testes do repositório passaram (`python -m unittest discover -s tests`). Páginas abertas no Chromium em 1280 e 390 px. Não executado: workflow no GitHub Actions e conferência de preços nas lojas.

## Pendências e bloqueios
Nenhum bloqueio. O PR 83 (API da Best Buy) fica a critério de Pedro.

## Próxima ação concreta
Depois do merge, rodar "Monitor de preços (China e EUA)" à mão e conferir `monitor-precos/comprar-eua.html` publicada.

## Estado da tarefa
Concluída, em revisão.

## Crédito das contribuições
Pedro (`pedrocamargolince`) pediu e conduziu. Ferramenta: Claude Code.
