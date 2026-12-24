# China e EUA: RAM de fora, em reais

Pedido do proponente (09/12/2026): "dados sobre peças chinesas [...] nos últimos 4 anos", "contabilizar as taxas de importação", o mesmo para os EUA e, só para os EUA, "opções de compra lá sem importação".

## O que tem aqui
- `app/internacional.html`: página própria, no visual do painel brasileiro. Na publicação do mapa fica em `monitor-precos/internacional.html`.
- `coleta/impostos.py`: a conta de imposto, época por época, com a fonte de cada regra. Testes em `tests/test_monitor_internacional.py`.
- `coleta/internacional.py`: câmbio do Banco Central, histórico pelo Arquivo da Internet e o cálculo em reais.
- `../../.github/workflows/monitor-precos-internacional.yml`: roda todo dia às 7h20 (câmbio + preços dos EUA) e, pelo botão "Run workflow", o histórico.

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

## Preço de loja na China
Pedro pediu, em 24/12/2026, um "Pricify chinês" antes de fazer o cadastro na API do AliExpress. O que foi olhado:

| Fonte | Resultado |
|---|---|
| [frocloud-DIYPCmarket](https://github.com/x1shang/frocloud-DIYPCmarket) (x1shang) | **Usada.** Menor preço de peça nova nas lojas da China, por mês, de janeiro de 2025 a outubro de 2026: processador, placa de vídeo, memória e SSD. CC BY 4.0. Lida da cópia em JSON do [tubatools](https://github.com/royluobox/tubatools-pc-price-data). |
| [computer-price](https://github.com/alston147258-byte/computer-price) | Diária, com preços do JD vistos no site smzdm. Sem licença de reuso. |
| [Xianka Ribao](https://github.com/royluobox/tubatools-zhishi-price-data) (tabela diária de um canal do Bilibili) | Diária e completa, mas liberada só para pesquisa pessoal. |
| [hardware-price-watch](https://github.com/Neonfpin/hardware-price-watch), [jd-cpu-prices](https://github.com/fork-svg/jd-cpu-prices), [pc-price-tracker](https://github.com/sgbd0/pc-price-tracker) | Poucos modelos ou preço de tabela do ZOL e do JD, sem licença à vista. |
| Coletores pagos do AliExpress (Apify, Bright Data, Oxylabs) | Raspam o site, o que os termos do AliExpress proíbem. |

- `coleta/china.py` grava `app/dados/china/referencia.json` no workflow diário, com o yuan do boletim de fechamento do Banco Central. Para se a licença mudar.
- É preço de dentro da China: a loja não entrega no Brasil. O montador usa a regra de imposto de loja fora do Remessa Conforme, avisa que faltam frete e agente e não põe esse preço na mistura.
- A pesquisa vale por cerca de três meses no montador. A de outubro de 2026 sai no fim de janeiro de 2027 se não vier outra. O autor não prometeu continuar, e não consegui abrir o repositório original para conferir: a licença foi lida na cópia.

## API oficial do AliExpress (esperando a chave)
- `coleta/aliexpress_api.py` busca pela API de afiliados (`aliexpress.affiliate.product.query`) cada modelo de memória, SSD, processador e placa de vídeo à venda na KaBuM. Fica de fora o título com dois modelos ou duas capacidades e o preço abaixo de metade da mediana do modelo.
- Chaves: segredos `ALIEXPRESS_APP_KEY` e `ALIEXPRESS_APP_SECRET` do repositório, da conta do Pedro. Nunca em arquivo.
- Para testar: Actions, "Monitor de preços (conferir a API do AliExpress)", Run workflow. Mostra só contagens e não grava nada.
- O [contrato da API](https://terms.alicdn.com/legal-agreement/terms/suit_bu1_aliexpress/suit_bu1_aliexpress202201220006_10755.html) restringe copiar informação da plataforma e deixá-la acessível a terceiros (7.3.2) e pode exigir apagar tudo no fim do contrato (13.2.2). Por isso os anúncios não vão para o repositório. O plano é buscar o preço do dia ao publicar o site, sem histórico.
- Falta, com a chave: conferir a resposta real, ajustar o filtro de títulos e ligar os preços ao montador.

## Dados (`app/dados/internacional/`)
| Arquivo | O que guarda |
|---|---|
| `cambio.csv` | PTAX de venda do dólar, dia a dia, desde dez/2022 (SGS série 1). |
| `precos.csv` | Cada preço lido, em US$: data, origem, loja, produto, tipo, GB, fonte e link (da cópia no Arquivo ou do anúncio). |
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

**Comprado nos EUA** (sem importação): preço + sales tax (0% em estados sem esse imposto; 6,5% em Orlando, na tabela da memória) × PTAX × (1 + IOF). Cota de bagagem de US$ 1.000 por viajante em voo; pentes de memória cabem nela.

Em `comprar-eua.html`, `meu-pc.html` e `montar.html`, quem visita escolhe o destino (`DESTINOS` em `app/painel.js`), e a escolha vale nas três páginas. Sem escolha, vale New Jersey. Alíquotas totais lidas em 23/12/2026; confira de novo a cada semestre:

| Destino | Alíquota | Fonte |
|---|---|---|
| New Jersey | 6,625% | [NJ Division of Taxation, SU-4](https://nj.gov/treasury/taxation/pdf/pubs/sales/su4.pdf) |
| Nova York (cidade) | 8,875% | [NYC Department of Finance](https://www.nyc.gov/site/finance/business/business-nys-sales-tax.page) |
| Filadélfia | 8% (6% + 2%) | [Pennsylvania Department of Revenue](https://pa.gov/agencies/revenue/resources/tax-types-and-information/sales-use-and-hotel-occupancy-tax.html) |
| Boston | 6,25% | [Massachusetts](https://www.mass.gov/guides/sales-and-use-tax) |
| Orlando, Miami | 6,5% e 7% (6% do estado + condado) | [Florida Department of Revenue, DR-15DSS de 2027](https://www.floridarevenue.com/Forms_library/current/dr15dss_27.pdf) |
| Houston | 8,25% | [cidade de Houston](https://houstontx.gov/finance/rev_part1.pdf) e [teto estadual](https://comptroller.texas.gov/taxes/sales/faq/local.php) |
| Los Angeles, São Francisco | 10,25% e 8,625% | [CDTFA, em vigor desde 01/10/2026](https://cdtfa.ca.gov/taxes-and-fees/rates.aspx?os=os) |
| Delaware, Oregon, New Hampshire, Montana | 0% | Tax Foundation, 2026 |

Outra cidade entra como "Outro lugar", com o imposto digitado. A página avisa quando o menor preço é de balcão na Micro Center ou na Central Computers e a rede não tem loja perto do destino. As lojas da Best Buy não entram nesse aviso.

IOF no cartão: 6,38% até 2022, 5,38% em 2023, 4,38% em 2024, 3,38% em 2025 e 3,5% desde o Decreto 12.466 (23/05/2025), com a volta a 3,38% entre a derrubada pelo Congresso e a decisão do STF (27/06 a 16/07/2025).

## Limites conhecidos
- Sem frete, spread do cartão, taxa de despacho dos Correios ou risco de garantia.
- Antes de ago/2023 muita encomenda passava sem cobrança; a conta mostra o que a lei mandava pagar.
- China: só há leituras de memória, de 09 a 23/12/2026. O montador não usa leitura com mais de 14 dias.
- Os [termos de uso do AliExpress](https://terms.alicdn.com/legal-agreement/terms/suit_bu1_aliexpress/suit_bu1_aliexpress202204182115_66077.html) (cláusula 3.2) proíbem coleta sistemática de anúncios sem autorização. Por isso a leitura foi desligada em 24/12/2026. O caminho é a API oficial de afiliados, com chave própria.
- `indice.csv` tem três cenários: `importado` (com imposto), `sem imposto` (só o preço da loja em reais, com IOF quando ela cobra em dólar) e `comprado nos EUA`.
- Anúncios do AliExpress com várias capacidades no título ficam de fora (o preço mostrado é o da variação mais barata).
- Newegg e Micro Center pelo Arquivo da Internet: nenhuma leitura aproveitada até 23/12/2026; o Arquivo favorece produtos populares, e a amostra muda de mês a mês.
