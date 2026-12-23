# China e EUA: RAM de fora, em reais

Pedido do proponente (09/12/2026): "dados sobre peças chinesas [...] nos últimos 4 anos", "contabilizar as taxas de importação", o mesmo para os EUA e, só para os EUA, "opções de compra lá sem importação".

## O que tem aqui
- `app/internacional.html`: página própria, no visual do painel brasileiro. Na publicação do mapa fica em `monitor-precos/internacional.html`.
- `coleta/impostos.py`: a conta de imposto, época por época, com a fonte de cada regra. Testes em `tests/test_monitor_internacional.py`.
- `coleta/internacional.py`: câmbio do Banco Central, busca do AliExpress, histórico pelo Arquivo da Internet e o cálculo em reais.
- `../../.github/workflows/monitor-precos-internacional.yml`: roda todo dia às 7h20 (câmbio + AliExpress) e, pelo botão "Run workflow", o histórico.

## Preços dos EUA: Pricify (23/12/2026)
Pedro esperou duas semanas pela chave da API da Best Buy e pediu outro caminho. O que foi avaliado:

| Caminho | Resultado |
|---|---|
| **Dados abertos do [Pricify](https://pricify.ai)** ([repositório](https://github.com/pricify-ai/pc-hardware-prices)) | **Escolhido.** Licença CC BY 4.0, sem chave nem cadastro. Toda segunda saem os 100 produtos mais procurados de cada peça, com o menor preço entre Amazon, Newegg, Micro Center, B&H, Best Buy e outras, código do fabricante e estoque. |
| Ler as páginas da Newegg, Micro Center, Best Buy ou Amazon | Descartado. O GitHub Actions já tinha recebido recusa de Newegg, Micro Center e Amazon, e o monitor não contorna bloqueio de robô. Um [resumo de terceiros](https://conductatlas.com/platform/best-buy/best-buy-terms-of-use/) dos termos da Best Buy lista proibição de navegação automatizada. |
| Chaves da Best Buy de outras pessoas | Descartado: não são nossas para usar. |
| Raspadores prontos (Apify, Oxylabs e parecidos) | Descartado: dependem de conta em serviço comercial. |
| API oficial da Best Buy | Continua possível pelo PR 83, se a chave sair. Deixou de ser necessária. |

- `coleta/eua.py precos` grava `app/dados/eua/produtos.csv` (cada produto com data, preço, loja e a comparação com o Brasil) e `resumo.json`; `historico` põe a memória de desktop de cada semana desde outubro de 2026 em `precos.csv`, e a página "Importar" passa a ter EUA.
- `coleta/eua.py semanas` grava `app/dados/eua/semanas.csv`, o preço de cada domingo desde outubro de 2026 (uma coluna por semana). A página usa isso para o minigráfico e os avisos "menor preço" e "já custou".
- Roda todo dia no mesmo workflow, porque o preço brasileiro muda todo dia; o americano muda uma vez por semana. Se o Pricify falhar, fica o último preço lido.
- `br_tipo` diz com o que se compara: `igual` (o código do fabricante está no título da KaBuM e o modelo bate), `parecido` (mediana da própria KaBuM para o mesmo chip, processador ou capacidade) ou `media` (média do Pangoly para fonte, HD e placa-mãe). Quando o produto idêntico só existe com vendedor parceiro, mais caro que o parecido, vale o parecido.
- A licença pede crédito com link, que está na página. O coletor para se a licença ou a moeda do arquivo mudar.

Limites: preço de até uma semana e meia atrás; só os 100 mais procurados; o menor preço pode ser de loja física; a exatidão é a que o Pricify declara (96,8% de 158 preços conferidos em dezembro de 2026), sem conferência nossa nas lojas.

## Dados (`app/dados/internacional/`)
| Arquivo | O que guarda |
|---|---|
| `cambio.csv` | PTAX de venda do dólar, dia a dia, desde dez/2022 (SGS série 1). |
| `precos.csv` | Cada preço lido, em US$: data, origem, loja, produto, tipo, GB, fonte e link (da cópia no Arquivo ou do anúncio). |
| `anuncios_ali.csv` | Anúncios vistos na busca do AliExpress; o histórico procura cópias deles no Arquivo. |
| `copias_sem_preco.csv` | Cópias abertas sem preço aproveitável (fora de estoque, sem preço legível), para não abrir de novo. |
| `custos.csv` | Cada leitura em reais: câmbio do dia, regra da época, II, ICMS, total importado e, para os EUA, total comprado lá. |
| `indice.csv` | Mediana mensal de R$/GB por origem, tipo e cenário (mínimo de 3 produtos no mês). |
| `regras.json` | As regras de imposto e IOF usadas, com fontes, e exemplos para a página. |

## A conta
**Importado** (pessoa física, entrega em casa, em SP): valor aduaneiro = preço (sem frete) em US$ × PTAX.
| A partir de | Loja certificada no Remessa Conforme | Fora do programa | ICMS (SP) |
|---|---|---|---|
| antes de 01/08/2023 | 60% | 60% | 18% |
| 01/08/2023 | 0% até US$ 50; 60% acima | 60% | 17% |
| 01/08/2024 | 20% até US$ 50; 60% acima menos US$ 20 | 60% | 17% |
| 01/04/2025 | igual | 60% | 17% (20% em AC, AL, BA, CE, MG, PB, PI, RN, RR, SE) |
| 12/05/2026 | 0% até US$ 50; 60% acima menos US$ 30 (MP 1.357, Portaria MF 1.342) | 60% | igual |

ICMS por dentro: total = (valor + II) / (1 − ICMS). AliExpress cobra em reais e é certificado; Newegg e Micro Center cobram em dólar no cartão (soma o IOF) e são tratados como não certificados.

**Comprado nos EUA** (sem importação): preço + sales tax (0% em estados sem esse imposto; 6,5% em Orlando) × PTAX × (1 + IOF). Cota de bagagem de US$ 1.000 por viajante em voo; pentes de memória cabem nela.

IOF no cartão: 6,38% até 2022, 5,38% em 2023, 4,38% em 2024, 3,38% em 2025 e 3,5% desde o Decreto 12.466 (23/05/2025), com a volta a 3,38% entre a derrubada pelo Congresso e a decisão do STF (27/06 a 16/07/2025).

## Limites conhecidos
- Sem frete, spread do cartão, taxa de despacho dos Correios ou risco de garantia.
- Antes de ago/2023 muita encomenda passava sem cobrança; a conta mostra o que a lei mandava pagar.
- O AliExpress monta a página de produto no navegador e o Arquivo da Internet guarda poucas cópias dele: a série histórica da China tem buracos e cresce dia a dia daqui em diante com a busca ao vivo.
- Anúncios do AliExpress com várias capacidades no título ficam de fora (o preço mostrado é o da variação mais barata).
- Newegg e Micro Center pelo Arquivo da Internet: nenhuma leitura aproveitada até 23/12/2026; o Arquivo favorece produtos populares, e a amostra muda de mês a mês.
