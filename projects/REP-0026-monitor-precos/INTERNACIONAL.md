# China e EUA: RAM de fora, em reais

Pedido do proponente (09/12/2026): "dados sobre peças chinesas [...] nos últimos 4 anos", "contabilizar as taxas de importação", o mesmo para os EUA e, só para os EUA, "opções de compra lá sem importação".

## O que tem aqui
- `app/internacional.html`: página própria, no visual do painel brasileiro. Na publicação do mapa fica em `monitor-precos/internacional.html`.
- `coleta/impostos.py`: a conta de imposto, época por época, com a fonte de cada regra. Testes em `tests/test_monitor_internacional.py`.
- `coleta/internacional.py`: câmbio do Banco Central, busca do AliExpress, histórico pelo Arquivo da Internet e o cálculo em reais.
- `../../.github/workflows/monitor-precos-internacional.yml`: roda todo dia às 7h20 (câmbio + AliExpress) e, pelo botão "Run workflow", o histórico.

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
- Newegg e Micro Center: o Arquivo favorece produtos populares, e a amostra muda de mês a mês.

## Best Buy (API oficial)
As lojas americanas bloqueiam a leitura a partir dos servidores do GitHub Actions (Newegg, Micro Center, PCPartPicker e camelcamelcamel respondem 403; Amazon 503; Best Buy não responde). A Best Buy tem uma API pública oficial de produtos: com a chave no segredo `BESTBUY_API_KEY` do repositório (Settings → Secrets and variables → Actions), o workflow diário lê os pentes de desktop DDR4 e DDR5 à venda online, com preço em US$. Sem a chave, essa parte é pulada. A Best Buy só dá chave para e-mail que não seja gratuito (Gmail, Yahoo etc.): um e-mail institucional serve. Cadastro em https://developer.bestbuy.com.
