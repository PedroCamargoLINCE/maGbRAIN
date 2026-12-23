# Passagem: comprar o PC aos poucos

- Data e participante: 2026-12-23, PedroCamargoLINCE
- Agente/ambiente: Claude Code (nuvem)
- Ideia e Issue: REP-0026
- Branch: `claude/project-thread-evan9i`
- Objetivo desta contribuição: dar dados para decidir qual peça comprar em cada mês, usando o histórico antigo que Pedro já tinha baixado

## O que mudou
- `app/painel.js`: `resumirCategoria`, `posicaoNoAno` e `frasePosicao` (lugar do preço de agora entre os 12 meses anteriores).
- `app/meupc.js`: `categoriaDe` (produto para categoria do Pangoly), `emendar` e `lerHistorico` (Pangoly continuado pela variação da KaBuM), `baseDe`, `conselho` com os selos novos, `combina`, compras que não se perdem e `paraLink`/`doLink`.
- `app/meu-pc.html`: barras de 12 meses, "Mês a mês", data da compra, linha de encaixe, cópia em link; no gráfico do total, peça comprada vale o que foi pago.
- `app/montar.html`: peça comprada travada e orçamento em volta dela.
- `app/index.html`, `app/peca.html`, `app/tendencias.html`: mesma série continuada e a posição no ano.
- `coleta/medir_conselho.js` (novo): o que aconteceu com o preço nos 6 meses depois de cada selo, desde 2022.

## Verificações e evidências
Bom mês: depois, mais caro em 47% dos 953 casos e mais barato em 27%. Mês caro nas seis peças sem chip de memória: mais barato em 66% dos 266 casos.

`python -m unittest discover -s tests` e percurso no Chromium em 390 e 1280 px (conselho, mês a mês, compra com data, montador com peça travada, cópia em link para outro navegador). Não testado: iPhone de verdade.

## Pendências e bloqueios
- As médias são por categoria, não do produto exato. H610 usa B760, A520 usa B550, e a maioria dos monitores usa o tipo inteiro.
- Seis tipos (placa-mãe, fonte, gabinete, cooler, monitor e HD) têm uma só leitura própria; o histórico deles para em 10/12/2026 até haver dias suficientes.
- A regra foi escolhida olhando o mesmo histórico em que foi medida, e as janelas se sobrepõem: falta conferir com meses novos.
- Os arquivos comuns agora usam `?v=2026-12-23f`: ao mudar um deles, troque em todas as páginas.

## Próxima ação concreta
Rodar `node coleta/medir_conselho.js` de novo quando entrarem mais meses e rever o grupo `SOBE_JUNTO` quando a alta das memórias acabar.

## Estado da tarefa
Concluída com o merge.
