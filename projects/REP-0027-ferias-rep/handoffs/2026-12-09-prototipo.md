# Passagem de trabalho

- Data e participante: 09/12/2026, PedroCamargoLINCE
- Agente/ambiente (opcional): Claude Code (sessão na nuvem)
- Ideia e Issue: REP-0027; sem Issue
- Branch, commit e PR: `claude/project-thread-s74zpo`
- Objetivo desta contribuição: registrar a ideia e entregar o primeiro protótipo usável

## O que mudou
- Ficha `ideas/REP-0027-ferias-rep/IDEA.md`.
- Site em `projects/REP-0027-ferias-rep/app/` e código da planilha em `app/planilha.gs`.
- `scripts/build_site.py` publica o app em `ferias-rep/`.
- Ficha de crédito `contributions/2026-12-09-ferias-rep.json`.

## Verificações e evidências
Playwright no Chromium (desktop e iPhone 13 emulado), sem erros no console: cadastro, marcação por toque, arrastar, período "de / até", visão geral e conexão com uma imitação do App da Web. O Apps Script não rodou no Google.

## Pendências e bloqueios
Testar `planilha.gs` numa planilha real; preencher o campo `site` depois da publicação.

## Próxima ação concreta
Seguir a aba "Planilha" do site publicado, conectar e conferir que duas pessoas em aparelhos diferentes veem as marcações uma da outra (a página atualiza a cada 20 s).

## Estado da tarefa
Parcial: protótipo pronto; falta o teste com a planilha de verdade.
