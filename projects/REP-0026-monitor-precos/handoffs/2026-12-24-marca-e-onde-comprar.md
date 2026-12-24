# Passagem: marca, lugar de compra e preço com ou sem imposto

- Data e participante: 2026-12-24, PedroCamargoLINCE
- Agente/ambiente: Claude Code (nuvem)
- Ideia e Issue: REP-0026
- Branch: `claude/project-thread-evan9i`
- Objetivo desta contribuição: comparar marcas e lugares de compra do mesmo PC, com a mistura mais barata

## O que mudou
- `app/montar.html`: quadro "Onde comprar" (`ONDES`, `cenario`, `aplicarOnde`), troca de marca (`comMarca`, `trocarMarca`), tabela de combinações (`desenharCombos`), marca no formulário do orçamento (`D.pref`) e preço de empate para encomenda (`empate`).
- `app/painel.js`: `semImposto` e `ligarImposto`, usados também em `comprar-eua.html`, `meu-pc.html` e `internacional.html`.
- `app/meupc.js`: `melhorMala` aceita o que já vai na mala (`ja`) e cota infinita (sem imposto).
- `coleta/internacional.py`: coluna `valor_brl` em `custos.csv` e cenário `sem imposto` em `indice.csv`.

## Verificações e evidências
`python -m unittest discover -s tests` (novo: `tests/test_monitor_onde.py`, que roda a página no Node) e percurso no Chromium em 390 e 1280 px. Não testado: iPhone de verdade.

## Pendências e bloqueios
- China só tem preço de memória RAM. Os termos do AliExpress proíbem leitura automática: falta Pedro decidir sobre a API oficial. A leitura diária de memória, de antes, está na mesma situação.
- O frete não entra nas encomendas. A entrega dos EUA fica fora da mistura por isso.
- As opções de peça são as que a KaBuM vende: placa que só existe nos EUA não aparece.
- As entradas de `D.fora` com `auto` são refeitas a cada desenho; não as edite, use `aMao(slot)` antes.
- Os arquivos comuns agora usam `?v=2026-12-24a`: ao mudar um deles, troque em todas as páginas.

## Próxima ação concreta
Com a decisão do Pedro, ligar a API oficial do AliExpress (chave própria, como segredo do repositório) ou desligar a leitura de memória.

## Estado da tarefa
Concluída com o merge.
