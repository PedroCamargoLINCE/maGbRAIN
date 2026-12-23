# Passagem: Meu PC, avisos por e-mail e leitura das dez peças

- Data e participante: 2026-12-23, PedroCamargoLINCE
- Agente/ambiente: Claude Code (nuvem)
- Ideia e Issue: REP-0026
- Branch: `claude/project-thread-evan9i`
- Objetivo desta contribuição: deixar o monitor fácil para quem nunca montou um PC, sem perder os detalhes, e acompanhar a compra até o fim

## O que mudou
Início novo para quem nunca montou um PC; "Meu PC" (`app/meu-pc.html`, `app/meupc.js`); o painel antigo virou `app/tendencias.html`; leitura diária de placa-mãe, fonte, gabinete, cooler, monitor e HD; "Monte seu PC" com produtos de verdade em todas as peças; avisos por e-mail e RSS (`coleta/avisos.py`); comparação com os EUA pelos produtos da KaBuM.

## Verificações e evidências
Suíte completa: 107 testes passando. Percurso completo no Chromium em 1280 e 390 px, sem erros de script nem rolagem horizontal. Não testado antes do merge: abrir uma Issue de aviso de verdade.

Para repetir:
- `python -m unittest discover -s tests` (os testes de `meupc.js` precisam do Node e são pulados sem ele).
- `cd app && python -m http.server`: em `index.html`, ponha um valor, monte, toque em "Acompanhar este PC" e marque uma compra.
- Aviso: em "Meu PC", "Criar meu aviso" abre a Issue preenchida; o workflow "avisos" responde em cerca de um minuto.

## Pendências e bloqueios
- `painel.js`, `painel.css`, `seguir.js` e `meupc.js` são chamados com `?v=2026-12-23c`: ao mudar um deles, troque em todas as páginas.
- O PC salvo usa `localStorage` (`monitor-meupc`); a lista dos EUA continua em `monitor-eua`, a mesma de `comprar-eua.html`.
- Links antigos do montador guardavam a categoria do Pangoly no lugar do produto: `lerLink` troca pelo produto mais barato dela.
- Novo tipo de peça: classificador em `coleta/componentes.py`, `DIARIO` em `seguir.js`, `CFG` em `peca.html` e, se entrar no PC, `TIPO_DO_SLOT` em `meupc.js`.

## Próxima ação concreta
Daqui a algumas semanas, medir com o histórico se os conselhos de compra acertaram; acrescentar uma segunda loja à leitura diária.

## Estado da tarefa
Concluída com o merge.

## Crédito das contribuições
Pedro (PedroCamargoLINCE): pedido, direção do produto e aprovação. Ferramenta de IA: Claude Code.
