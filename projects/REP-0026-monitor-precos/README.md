# Monitor de preços de peças

Objetivo: um dashboard que mostra se o preço das peças de PC está subindo ou caindo, com a tendência geral de cada componente em primeiro lugar e o histórico de cada produto em segundo. Começa pela memória RAM. Ideia em [REP-0026](../../ideas/REP-0026-monitor-precos/IDEA.md).

## O que tem aqui
- `app/index.html`: o dashboard, uma página estática sem dependências externas. Na publicação do mapa fica em `monitor-precos/`.
- `app/dados/`: os dados que a página lê (detalhes abaixo).
- `coleta/coletar.py`: o coletor diário, só com a biblioteca padrão do Python.
- `../../.github/workflows/monitor-precos.yml`: roda o coletor todo dia às 7h de Brasília, grava os dados na `main` e republica o mapa.

## Usar
Para ver localmente: `cd app && python -m http.server` e abra http://localhost:8000 (abrir o arquivo direto do disco não funciona, porque a página lê os CSVs).

Para coletar à mão: `python coleta/coletar.py` (ou `--so kabum`, `--so trendforce`, `--data AAAA-MM-DD`). Testes: `python -m unittest tests.test_monitor_precos` na raiz do repositório.

## Dados e fontes
Cada linha carrega a coluna `fonte`, e a página mostra uma etiqueta para cada número: **coletor**, **lido à mão** ou **notícia**. Nada é estimado ou simulado.

| Arquivo | O que guarda | Fonte |
|---|---|---|
| `indice.csv` | Por dia, tipo (DDR4/DDR5) e capacidade: quantidade de produtos, mediana, quartis e mediana de R$/GB. Só produtos da própria KaBuM, disponíveis, de desktop. | coletor |
| `precos.csv` | Preço no PIX, preço de oferta e preço cheio de cada produto, gravado só quando muda. | coletor; 5 produtos lidos à mão em 30/11/2026 |
| `produtos.json` | Título, tipo, capacidade, velocidade, link e datas em que o produto foi visto. | coletor |
| `spot.csv` | Preço spot dos chips e pentes de DRAM na TrendForce (US$). | coletor; leitura manual de 30/11/2026; quatro pontos de novembro citados pela Hardware.com.br |
| `contrato.csv` | Preço de contrato da TrendForce (2ª quinzena de setembro e de outubro de 2026). | leitura manual |
| `contexto.json` | Pontos e fatos datados citados pela imprensa, com link. | notícias |

Fica de fora do índice: memória de notebook (SO-DIMM), de servidor (ECC/RDIMM), DDR3 e anúncios de marketplace (estes aparecem na tabela de produtos).

## Limites conhecidos
- Não existe histórico brasileiro diário antes de 30/11/2026 aqui. Zoom e Buscapé, que têm histórico, bloqueiam leitura automática; o Arquivo da Internet não estava acessível do ambiente usado. O índice ganha forma com as coletas.
- Uma loja só (KaBuM). A mediana de uma loja pode refletir a política de preços dela.
- O leitor da página da TrendForce foi escrito a partir do conteúdo lido em 30/11/2026, não do HTML bruto; a primeira coleta automática confirma se ele acerta a tabela. Se falhar, o dia fica sem spot (nada é inventado) e o workflow mostra o erro.
