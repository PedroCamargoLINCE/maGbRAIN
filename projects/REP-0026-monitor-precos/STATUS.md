# Estado atual

- Entrega em foco: protótipo do monitor, começando pela memória RAM
- Estado: review
- Pessoa de referência: PedroCamargoLINCE
- Última atualização: 2026-12-10 (PCPartPicker de todas as peças, comparação Brasil e EUA; aba Monte seu PC)

## O que existe e foi verificado
- Página publicada em https://pedrocamargolince.github.io/maGbRAIN/monitor-precos/ (HTTP 200 em 09/12/2026, ainda com a versão anterior; a nova entra com o merge).
- Coleta diária rodou no GitHub Actions em 09/12/2026 (run 48290670316): mediana DDR4 R$ 85,00/GB (56 produtos), DDR5 R$ 174,69/GB (52 produtos), spot DDR4 8Gb 3200 US$ 40,696.
- Histórico do Arquivo da Internet: rodadas no Actions em 09/12/2026 (runs 48290670268 e 48327779926). Em 10/12/2026 mais uma rodada, pelo computador do Pedro. `arquivo.csv` tem 661 leituras de 414 páginas, 278 em estoque. `indice_arquivo.csv` cobre dezembro de 2024 a outubro de 2026; outubro de 2026 tem 12 produtos de cada tipo (DDR4 R$ 68,71/GB, DDR5 R$ 156,25/GB).
- Ordem de grandeza conferida: DDR4 ficou entre R$ 16 e R$ 22/GB de dez/2024 a out/2025 e passou de R$ 70/GB em 2026; DDR5 foi de cerca de R$ 30/GB para mais de R$ 100/GB.
- `python -m unittest discover -s tests` passa (13 testes do monitor).
- `app/index.html` aberto no Chromium (Playwright) em 1280 px e 390 px, claro e escuro, sem erros no console e sem rolagem horizontal; filtros, ordenação, busca, "mostrar mais" e detalhe do produto testados.
- Repaginada de 10/12/2026 (em revisão): painel por componente, com `app/painel.css` e `app/painel.js` comuns a `index.html` e `internacional.html`. As duas páginas foram abertas no Chromium (Playwright) em 1280 px e 390 px, claro e escuro, sem erros no console e sem rolagem horizontal; filtros, troca de tipo, detalhe do produto, "mostrar mais", marcadores de notícia e troca de tema testados. `python -m unittest discover -s tests` passa (43 testes).
- `app/componente.html` (placa de vídeo, processador e SSD) aberta no Chromium em 1280 px e 390 px com dados de ensaio gerados pelas funções do coletor do PR 75, em três situações: sem dados, com uma leitura só e com histórico. Sem erros nem rolagem horizontal; seleção de séries, filtros, ordenação, busca e detalhe testados.

- Seção "Outras fontes contam a mesma história?" (`#outras`) com índice comum (jul–ago/2025 = 100) em `app/dados/fontes/indice.csv`: Comex Stat de 2019 a nov/2026 (lido pela API pública em 10/12/2026), Zoom de dez/2025 a dez/2026 (19 memórias DDR4, lidas em 10/12/2026), PCPartPicker de jun/2025 a 10/12/2026 (13 kits, lidos das imagens salvas por Pedro), Pangoly de jul/2022 a 09/12/2026 (5 capacidades, em reais, arquivos baixados por Pedro). Página aberta no Chromium em 1280 px e 390 px sem erros no console nem rolagem horizontal.

- Pangoly como série principal (10/12/2026): Pedro baixou o arquivo com todas as categorias (`pangoly-todos.json`, 160 categorias do menu, 135 com dados) de jul/2022 a 10/12/2026. Série diária em `brutos/pangoly_diario.csv.gz`; médias semanais em `app/dados/fontes/pangoly/<tipo>.csv`. Gráfico da RAM e resposta do topo usam o Pangoly (DDR4 R$ 83/GB e DDR5 R$ 196/GB na média de dezembro, mediana de 4 e 3 capacidades). Página nova `app/historico.html` ("Todas desde 2022") com as 10 categorias de peça. `index.html`, `historico.html` (todos os 10 tipos) e `componente.html` abertos no Chromium em 1280 px e 390 px, claro e escuro, sem erros de script nem rolagem horizontal. `python -m unittest discover -s tests` passa (60 testes).

- Reorganização do site (10/12/2026, em revisão): `index.html` virou a visão geral das 10 peças; a memória foi para `ram.html`; `peca.html` junta o histórico desde 2022 e a leitura diária de cada uma das outras 9 peças; `fontes.html` reúne as fontes e o método. `componente.html` e `historico.html` redirecionam. As seis páginas e os dois redirecionamentos foram abertos no Chromium (Playwright) em 1280 px e 390 px, claro e escuro, sem erros de script nem rolagem horizontal; testados a troca de referência (3 meses, 1 ano, antes da alta), a seleção de peças e categorias nos gráficos, a ordem da tabela, o detalhe de chip e de produto, a busca e os links com âncora de `fontes.html`. `python -m unittest discover -s tests` passa (60 testes; nenhum dado nem coletor mudou).

- Monte seu PC (10/12/2026, em revisão): `app/montar.html`, com entrada "Monte seu PC" no menu e atalho na visão geral. Quatro PCs prontos (estudo, Full HD, 2K, topo de linha), troca de peça numa janela com busca e filtros, conferência de encaixe (soquete, DDR4/DDR5, vídeo integrado, fonte, cooler da caixa) com troca automática e "desfazer", link que reabre o mesmo PC e a estimativa do custo das mesmas peças desde 2025 pelo Pangoly. Aberta no Chromium (Playwright) em 1280 px e 390 px, claro e escuro, sem erros no console e sem rolagem horizontal; testados os quatro PCs prontos, a troca de processador AM4 para AM5 (placa-mãe e memória trocadas junto), a troca para RTX 5090 (fonte trocada junto), "começar do zero" e o link. Cada peça tem "Comprar fora ou já tem?": China, EUA com entrega, EUA na mala (cota de US$ 1.000), EUA na mala sem imposto e "já tenho", com a conta do imposto pelas regras de `dados/internacional/regras.json`; memórias da China entram na lista com imposto. As outras cinco páginas continuam sem rolagem horizontal em 390 px com a entrada nova no menu. `python -m unittest discover -s tests` passa (63 testes).
- Depois do merge da reorganização (PR 78), as páginas de placa de vídeo, processador e SSD apareceram vazias para Pedro. A `main` montada com `scripts/build_site.py` mostra as três com o histórico do Pangoly; com o `painel.js` anterior no lugar do novo (o que o navegador faz quando ainda tem o arquivo antigo guardado), a página fica em branco. Correção: `painel.css` e `painel.js` passam a ser chamados com `?v=2026-12-10b` (`2026-12-10c` desde o Monte seu PC, que mudou o `painel.js`).
- PCPartPicker para todas as peças (10/12/2026): Pedro salvou as 6 páginas de tendência (memória, processador, placa de vídeo, armazenamento, fonte, monitor). 113 gráficos lidos, 110 categorias com preço (3 gráficos de monitor e fonte sem nenhum preço no período), de jun/2025 a 10/12/2026. Série diária em `brutos/pcpartpicker_diario.csv.gz`, médias semanais em `app/dados/fontes/pcpartpicker/<tipo>.csv`. O topo do eixo foi lido da própria imagem e bateu com os 13 topos digitados antes para memória (diferença zero em 7.007 dias-kit). Seção "Brasil e Estados Unidos" em `peca.html` (placa de vídeo, processador, SSD, HD, fonte e monitor), aberta no Chromium em 1280 px e 390 px, claro e escuro, sem erros de script nem rolagem horizontal. `python -m unittest discover -s tests` passa (63 testes).

## O que ainda não foi verificado
- A página publicada depois da reorganização (só muda com o merge) e leitores de tela.
- O número de cada peça na visão geral é a mediana entre as categorias do Pangoly, não um preço: a memória aparece como 3,2× em 12 meses ali e, na página dela, em R$/GB por tipo. As duas contas estão explicadas em `fontes.html`.
- `coleta/outras_fontes.py comex zoom` e o workflow `monitor-precos-fontes.yml` não rodaram no GitHub Actions: os dados de 10/12/2026 foram lidos pelo navegador do computador do Pedro, com as mesmas consultas. O ambiente das sessões não alcança essas APIs.
- O Zoom só tem 19 memórias DDR4 no catálogo (nenhuma DDR5) e muitas são genéricas de notebook; o índice dele sobe mais que o das lojas.
- Meses sem 3 produtos em estoque nas cópias: janeiro, setembro e novembro de 2026. Em 10/12/2026 o Arquivo da Internet recusava conexões dos servidores do GitHub Actions (runs 48382108816, 48429820612 e 48463275753 sem leituras novas); a rodada desde 2026-08 com até 200 páginas por loja foi feita no computador do Pedro e trouxe 175 leituras novas (agosto e outubro de 2026).
- A comparação entre o último ponto (catálogo inteiro da KaBuM) e os meses anteriores (poucos produtos de três lojas) é aproximada.

- A média do Pangoly muda quando produtos entram ou saem da categoria, não só quando o preço muda. Várias categorias antigas (RTX 3070, 3080, 4080, Core 8ª geração) têm o mesmo preço há meses, provavelmente um só anúncio; a página avisa.
- O Pangoly só atualiza quando alguém baixa o arquivo de novo (o site bloqueia leitura automática).

## Trabalho ativo
Revisão do PR da reorganização do site. O histórico de dois anos de placa de vídeo, processador e SSD está sendo rodado em outra frente; quando entrar, o quadro "Hoje na loja" de `peca.html` vira linha do tempo sozinho.

## Próxima contribuição disponível
1. Depois do merge, rodar "Monitor de preços (coleta diária)" à mão uma vez e conferir a página publicada.
2. Rodar o histórico com `max_produtos` maior (Run workflow) para encher os meses com poucos produtos.
3. Acrescentar uma segunda loja à leitura diária.
4. Depois que a coleta de placa de vídeo, processador e SSD entrar (PR 75) e rodar uma vez, conferir `componente.html?c=gpu`, `?c=cpu` e `?c=ssd` com os dados reais: a página foi testada só com dados de ensaio no formato do coletor (não incluídos).

## Bloqueios
Nenhum.
