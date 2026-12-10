# Estado atual

- Entrega em foco: protótipo do monitor, começando pela memória RAM
- Estado: review
- Pessoa de referência: PedroCamargoLINCE
- Última atualização: 2026-12-10

## O que existe e foi verificado
- Página publicada em https://pedrocamargolince.github.io/maGbRAIN/monitor-precos/ (HTTP 200 em 09/12/2026, ainda com a versão anterior; a nova entra com o merge).
- Coleta diária rodou no GitHub Actions em 09/12/2026 (run 48290670316): mediana DDR4 R$ 85,00/GB (56 produtos), DDR5 R$ 174,69/GB (52 produtos), spot DDR4 8Gb 3200 US$ 40,696.
- Histórico do Arquivo da Internet: rodadas no Actions em 09/12/2026 (runs 48290670268 e 48327779926). `arquivo.csv` tem 486 leituras (KaBuM 168, Pichau 164, Terabyte 154) de 240 páginas; 250 em estoque, 236 sem estoque. `indice_arquivo.csv` cobre dezembro de 2024 a agosto de 2026.
- Ordem de grandeza conferida: DDR4 ficou entre R$ 16 e R$ 22/GB de dez/2024 a out/2025 e passou de R$ 70/GB em 2026; DDR5 foi de cerca de R$ 30/GB para mais de R$ 100/GB.
- `python -m unittest discover -s tests` passa (13 testes do monitor).
- `app/index.html` aberto no Chromium (Playwright) em 1280 px e 390 px, claro e escuro, sem erros no console e sem rolagem horizontal; filtros, ordenação, busca, "mostrar mais" e detalhe do produto testados.
- Repaginada de 10/12/2026 (em revisão): painel por componente, com `app/painel.css` e `app/painel.js` comuns a `index.html` e `internacional.html`. As duas páginas foram abertas no Chromium (Playwright) em 1280 px e 390 px, claro e escuro, sem erros no console e sem rolagem horizontal; filtros, troca de tipo, detalhe do produto, "mostrar mais", marcadores de notícia e troca de tema testados. `python -m unittest discover -s tests` passa (43 testes).

## O que ainda não foi verificado
- Meses sem 3 produtos em estoque nas cópias: janeiro de 2026 e setembro a novembro de 2026. Uma rodada extra (run 48382108816, desde 2026-08, até 200 páginas por loja) estava em andamento quando o PR abriu; se achar dados, grava na mesma branch.
- A comparação entre o último ponto (catálogo inteiro da KaBuM) e os meses anteriores (poucos produtos de três lojas) é aproximada.

## Trabalho ativo
Revisão do PR da repaginada visual. O histórico dos últimos meses está sendo rodado de novo em outra frente.

## Próxima contribuição disponível
1. Depois do merge, rodar "Monitor de preços (coleta diária)" à mão uma vez e conferir a página publicada.
2. Rodar o histórico com `max_produtos` maior (Run workflow) para encher os meses com poucos produtos.
3. Acrescentar uma segunda loja à leitura diária.
4. Coletar placa de vídeo, processador e SSD: cada um precisa de coleta própria e de uma medida de preço típico (R$/GB não serve para placa de vídeo nem processador). Quando houver dados, dar `href` ao componente em `COMPONENTES` (`app/painel.js`).

## Bloqueios
Nenhum.
