# Monitor de preços de peças

Objetivo: um dashboard que mostra se o preço das peças de PC está subindo ou caindo, com a tendência geral de cada componente em primeiro lugar e o histórico de cada produto em segundo. Começa pela memória RAM. Ideia em [REP-0026](../../ideas/REP-0026-monitor-precos/IDEA.md).

## O que tem aqui
- `app/index.html`: o início, para quem nunca montou um PC: quanto quer gastar e para quê, se é boa hora de comprar cada peça (em palavras, com a linha de dois anos e a variação de 3 e 12 meses ao lado) e as maiores quedas do dia. Publicado em https://pedrocamargolince.github.io/maGbRAIN/monitor-precos/.
- `app/guia.html`: "Guia do primeiro PC". O que cada peça faz, compra, montagem passo a passo (com marcas guardadas no navegador), primeira vez que liga e glossário. Os textos das peças e do glossário vêm de `EXPLICA` e `GLOSSARIO`, em `painel.js`; o montador usa o mesmo glossário nas palavras sublinhadas.
- `app/montar.html`, quadro "Onde comprar": o mesmo PC no Brasil, nos EUA (na mala ou com entrega), na China e na mistura mais barata, com ou sem o imposto brasileiro; troca de marca do processador e da placa de vídeo; tabela com todas as combinações. A escolha com/sem imposto (`ligarImposto`, em `painel.js`) vale para todas as páginas com preço de fora.
- `app/meu-pc.html` e `app/meupc.js`: "Meu PC". O PC guardado pelo montador, neste navegador: total dia a dia, conselho por peça (comprar, esperar, não demorar), parecida mais barata, peças já compradas (com preço e data), comparação com os últimos 12 meses do tipo da peça, conferência de encaixe com o que já foi comprado, cópia em link, o que trazer dos EUA dentro da cota e o botão do aviso por e-mail.
- `app/tendencias.html`: "Gráficos". Um cartão por tipo de peça (3 meses, 12 meses e desde jul–ago/2025), todos na mesma régua e as categorias que mais mudaram. Era a página inicial até 23/12/2026.
- `app/ofertas.html`, `app/ofertas.xml` e `app/seguir.js`: quedas do dia, produtos seguidos com alvo, e as quedas em RSS (Atom).
- `app/ram.html`: a memória RAM no Brasil (histórico desde 2022, preço de hoje na KaBuM, produto por produto, mercado mundial de chips e notícias).
- `app/internacional.html`: a visão "Trazer de fora" (China e EUA, com impostos). Detalhes em [INTERNACIONAL.md](INTERNACIONAL.md).
- `app/comprar-eua.html`: "Comprar nos EUA". Todas as peças com preço em loja americana, em reais, ao lado do Brasil, com lista de compras e cota de bagagem. Detalhes em [INTERNACIONAL.md](INTERNACIONAL.md).
- `app/peca.html`: uma página para cada uma das outras peças (`?c=gpu`, `cpu`, `ssd`, `hd`, `placa-mae`, `fonte`, `monitor`, `gabinete`, `cooler`). Todas mostram o histórico desde 2022 por categoria (`app/dados/fontes/pangoly/`); todas mostram também a leitura diária da KaBuM (`app/dados/componentes/<peça>/`); placa de vídeo, processador e SSD têm ainda as cópias antigas das lojas.
- `app/montar.html`: "Monte seu PC". Escolhe processador, placa-mãe, memória, placa de vídeo, SSD, fonte, gabinete e cooler (e, se quiser, monitor e HD), soma o total, confere o encaixe e estima quanto as mesmas peças custavam antes da alta. Usa os produtos vendidos pela KaBuM nas pastas da leitura diária para todas as peças; o Pangoly dá o histórico por categoria e entra como preço médio só se a leitura de uma peça falhar. Os PCs prontos ficam na lista `PRONTOS` no começo do script da página.
- `app/fontes.html`: fontes e método. A tabela de cada fonte com a data da última leitura, a comparação entre as fontes da memória e a explicação de cada número.
- `app/componente.html` e `app/historico.html`: só redirecionam os endereços antigos para `peca.html`.
- `app/painel.css` e `app/painel.js`: o visual e o código comuns às páginas (barra de componentes, tema, gráficos em SVG). A lista `PECAS` no começo de `painel.js` define as peças da barra: o tipo no Pangoly (`pg`) e, quando existe, a pasta da leitura diária (`dados`). As páginas chamam os dois com `?v=<data>`: ao mudar um deles, troque esse valor em todas as páginas, senão o navegador de quem já visitou junta a página nova com o arquivo antigo e ela fica em branco.
- `app/fontes/`: as duas fontes da página (Bricolage Grotesque e Figtree, licença SIL OFL), servidas pelo próprio site.
- `app/dados/`: os dados que a página lê (detalhes abaixo).
- `coleta/coletar.py`: o coletor diário, só com a biblioteca padrão do Python.
- `coleta/componentes.py`: leitura diária das outras nove peças. Reconhece grupo, encaixe, formato, potência etc. pelo título do anúncio. `--so placa-mae,fonte` lê só algumas; no Actions, o campo `so` faz o mesmo e não manda avisos.
- `coleta/avisos.py`: avisos por e-mail. A pessoa abre uma Issue pelo botão do site; `confirmar` responde o que entendeu, `conferir` comenta quando o preço chega ao alvo (o GitHub manda o e-mail) e `feed` escreve `app/ofertas.xml`. O que já foi avisado fica em `coleta/avisos_estado.json`. O texto da Issue nunca é repetido no comentário.
- `../../.github/workflows/monitor-precos-avisos.yml`: confirma cada Issue de aviso criada ou editada.
- `coleta/eua.py`: preços das lojas dos EUA pelos dados abertos do Pricify (CC BY 4.0), cruzados com a KaBuM pelo código do fabricante. Grava `app/dados/eua/`.
- `coleta/medir_conselho.js`: mede no histórico desde 2022 o que aconteceu com o preço depois de cada selo do conselho de compra (`node coleta/medir_conselho.js`). Não faz parte da coleta diária.
- `coleta/historico_arquivo.py`: monta o histórico dos últimos dois anos a partir do Arquivo da Internet (web.archive.org). Retoma de onde parou e começa pelos meses mais recentes.
- `coleta/commoncrawl.py` e `coleta/historico_cc.py`: leem as mesmas páginas de loja nas cópias mensais do Common Crawl (data.commoncrawl.org), direto dos arquivos do índice, e gravam no mesmo `arquivo.csv` da memória e de cada peça. Funcionam no GitHub Actions, que o Arquivo da Internet recusa. Retomam de onde pararam.
- `../../.github/workflows/monitor-precos-historico-cc.yml`: roda `historico_cc.py` toda segunda e pelo botão "Run workflow".
- `../../.github/workflows/monitor-precos-historico.yml`: roda o script acima todo domingo e pelo botão "Run workflow" na aba Actions (até 5h20 por rodada).
- `../../.github/workflows/monitor-precos.yml`: roda o coletor todo dia às 7h de Brasília, grava os dados na `main` e republica o mapa.

## Usar
Para ver localmente: `cd app && python -m http.server` e abra http://localhost:8000 (abrir o arquivo direto do disco não funciona, porque a página lê os CSVs).

Para coletar à mão: `python coleta/coletar.py` (ou `--so kabum`, `--so trendforce`, `--data AAAA-MM-DD`). Testes: `python -m unittest discover -s tests -p "test_monitor*.py"` na raiz do repositório.

## Como ler a página
A barra do topo troca de componente (as abas de placa de vídeo, processador e SSD ligam quando houver coleta deles) e o seletor ao lado do título troca entre **No Brasil** e **Trazer de fora**.

1. **A resposta**: uma frase calculada dos dados (nada escrito à mão) e três leituras grandes: preço típico por GB de DDR4 e DDR5 no Brasil e o spot mundial do chip DDR4, cada uma com a variação e a forma da série.
2. **Como o preço chegou até aqui**: o preço típico mês a mês desde dez/2024, em R$/GB ou R$ por produto, com filtro de capacidade e período. Bolinha vazia é mês com amostra pequena (3 ou 4 produtos); linha pontilhada cruza meses sem dados; os triângulos na base são notícias datadas.
3. **Quanto custa um pente hoje**: por capacidade, a faixa onde está metade dos produtos e o preço típico, na leitura diária mais recente.
4. **O mercado mundial de chips**: spot da TrendForce (chip e pente), que costuma virar antes do varejo. Clicar num item da tabela troca a linha do gráfico.
5. **Produto por produto**: cada memória lida, com preço, R$/GB, minigráfico do histórico e variação. Clicar abre o gráfico do produto e a lista das cópias arquivadas, com link.
6. **O que a imprensa registrou** e **De onde vêm os dados** (recolhido; clicar abre cada explicação).

Nas páginas de placa de vídeo, processador e SSD: a frase do topo diz se o componente subiu ou caiu em cerca de 3 meses (mediana da variação entre os grupos com histórico; sem histórico, diz que ainda não dá para saber); o gráfico compara até cinco grupos; a tabela lista cada grupo com preço típico, histórico e variação, e clicar abre os produtos e as cópias arquivadas. Com uma leitura só, o gráfico dá lugar a uma comparação do preço típico do dia.

## Dados e fontes
Cada linha carrega a coluna `fonte`, e a página mostra uma etiqueta para cada número: **arquivo**, **coletor**, **lido à mão** ou **notícia**. Nada é estimado ou simulado.

| Arquivo | O que guarda | Fonte |
|---|---|---|
| `indice.csv` | Por dia, tipo (DDR4/DDR5) e capacidade: quantidade de produtos, mediana, quartis e mediana de R$/GB. Só produtos da própria KaBuM, disponíveis, de desktop. | coletor |
| `precos.csv` | Preço no PIX, preço de oferta e preço cheio de cada produto, gravado só quando muda. | coletor; 5 produtos lidos à mão em 30/11/2026 |
| `produtos.json` | Título, tipo, capacidade, velocidade, link e datas em que o produto foi visto. | coletor |
| `spot.csv` | Preço spot dos chips e pentes de DRAM na TrendForce (US$). | coletor; leitura manual de 30/11/2026; quatro pontos de novembro citados pela Hardware.com.br |
| `contrato.csv` | Preço de contrato da TrendForce (2ª quinzena de setembro e de outubro de 2026). | leitura manual |
| `arquivo.csv` | Cada preço lido numa cópia antiga de página de produto (KaBuM, Pichau, Terabyte), com o link da cópia. | Arquivo da Internet e Common Crawl |
| `indice_arquivo.csv` | Por mês e tipo: mediana do preço e de R$/GB, usando a última leitura do mês de cada produto (mínimo de 3 produtos). | Arquivo da Internet e Common Crawl |
| `contexto.json` | Pontos e fatos datados citados pela imprensa, com link. | notícias |

Fica de fora do índice: memória de notebook (SO-DIMM), de servidor (ECC/RDIMM), DDR3 e anúncios de marketplace (estes aparecem na tabela de produtos).

## Limites conhecidos
- O histórico de dois anos depende do que o Arquivo da Internet e o Common Crawl guardaram: a amostra muda de mês para mês e favorece produtos populares. Zoom, Buscapé e PCPartPicker, que têm histórico pronto, bloqueiam leitura automática.
- A emenda entre as duas fontes é aproximada: os pontos mensais vêm das cópias arquivadas de três lojas (poucos produtos por mês) e o ponto final, da leitura diária do catálogo inteiro da KaBuM. A página avisa isso junto da resposta.
- Em 10/12/2026 o histórico da memória vai de dezembro de 2024 a novembro de 2026, sem mês faltando. Placa de vídeo e SSD têm 22 meses; processador, só 3 (modelos demais para juntar 3 do mesmo no mês). Meses sem dados aparecem com linha tracejada. Boa parte das cópias lidas é de produto sem estoque, com preço antigo na página, e fica fora do índice.
- O Arquivo da Internet recusa conexões dos servidores do GitHub Actions (desde 10/12/2026). No Actions o histórico vem do Common Crawl; para ler o Arquivo, rode `python coleta/historico_arquivo.py --desde AAAA-MM` (memória) ou `python coleta/componentes.py --historico` num computador comum e envie os arquivos de `app/dados/`.
- O Common Crawl faz uma cópia por mês, e o servidor dele às vezes responde 503: a rodada pula a cópia e tenta de novo na semana seguinte.
- A leitura diária usa uma loja só (KaBuM). A mediana de uma loja pode refletir a política de preços dela.
- O leitor de preço das cópias tenta, em ordem, os dados schema.org da página, o JSON da loja e a meta tag de preço. Cópias em que nenhum dos três aparece ficam anotadas em `coleta/arquivo_sem_preco.txt` e não são abertas de novo.
- Se a página da TrendForce mudar de formato, o dia fica sem spot (nada é inventado) e o workflow mostra o erro.
