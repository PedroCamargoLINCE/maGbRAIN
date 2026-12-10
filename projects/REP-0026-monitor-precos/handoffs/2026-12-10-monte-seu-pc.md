# Passagem de trabalho

- Data e participante: 10/12/2026, Pedro (PedroCamargoLINCE)
- Agente/ambiente (opcional): Claude Code (sessão na nuvem)
- Ideia e Issue: REP-0026 (monitor de preços)
- Branch, commit e PR: `claude/project-thread-89wq1p`
- Objetivo desta contribuição: uma aba do site em que dá para montar um PC e ver quanto sairia, bonita e fácil de usar.

## O que mudou
- `app/montar.html` (nova, "Monte seu PC"): estilo e script dentro da própria página, usando `painel.css` e `painel.js`.
  - Oito peças (processador, placa-mãe, memória, placa de vídeo, SSD, fonte, gabinete, cooler) e duas opcionais (monitor, HD).
  - Processador, placa de vídeo, SSD e memória são produtos de verdade da leitura diária da KaBuM (só os vendidos pela própria loja, em estoque, menor preço à vista do dia), com link para o anúncio. Placa-mãe, fonte, gabinete, cooler, monitor e HD usam a média da última semana de cada categoria do Pangoly, com o menor e o maior preço e um link de busca na KaBuM.
  - Quatro PCs prontos (estudo e escritório, jogos em Full HD, jogos em 2K, topo de linha) e "do zero". Os prontos são listas de preferência na constante `PRONTOS`, resolvidas contra o que está à venda no dia; o total de cada um aparece no cartão.
  - Janela de escolha com busca, filtro (AMD/Intel, NVIDIA/AMD, DDR4/DDR5, NVMe/SATA), grupos (encaixe do processador, chip da placa de vídeo, capacidade) e as opções que não combinam no fim, com o motivo.
  - Conferência: soquete do processador e da placa-mãe, DDR4/DDR5, processador sem vídeo integrado sem placa de vídeo, fonte contra o consumo estimado, cooler da caixa, tamanho do gabinete. Quando uma troca quebra o encaixe, a peça dependente é trocada pela parecida mais barata, com aviso e "desfazer".
  - Resumo com total, barra da divisão do preço e conferências; no celular, barra fixa com o total.
  - "Esse PC ficou mais caro?": cada peça segue a variação da categoria dela no Pangoly; mostra antes da alta (jul–ago/2025), há um ano e hoje, gráfico semanal e o que mudou peça por peça.
  - O PC fica no endereço (`#cpu=…&gpu=…`) e no navegador; "Copiar link" compartilha.
- `app/painel.js`: entrada "Monte seu PC" no `MENU`. `app/index.html`: atalho "Quanto sai um PC hoje?".
- `tests/test_monitor_montar.py`: a página está no menu e na visão geral, só lê arquivos que existem, e as categorias dos PCs prontos existem no Pangoly.

## Verificações e evidências
- Chromium (Playwright) em 1280 px e 390 px, claro e escuro: sem erros no console, sem rolagem horizontal.
- Fluxos testados: os quatro PCs prontos (sem nenhuma conferência vermelha), troca do Ryzen 7 5700X (AM4) pelo Ryzen 7 7800X3D (placa-mãe e memória trocadas para AM5 e DDR5), troca para RTX 5090 (fonte trocada para 1200 W), "começar do zero", "desfazer", link reaberto noutra aba com o mesmo total.
- As outras cinco páginas abertas em 390 px com a entrada nova no menu, sem rolagem horizontal.
- `python -m unittest discover -s tests`: 63 testes passam.

## Pendências e bloqueios
- Consumo do processador e da placa de vídeo, cooler na caixa e vídeo integrado vêm de regras pelo nome do modelo (e do título do anúncio, quando diz). São aproximações; a página diz para conferir no anúncio.
- Placa-mãe, fonte, gabinete e cooler são preço médio por categoria, não um produto. Várias categorias do Pangoly têm um anúncio só ou preço parado; a janela de escolha mostra isso.
- O PR 79 (outra frente) põe `?v=` nos links de `painel.css` e `painel.js` das páginas; quando ele entrar, `montar.html` precisa do mesmo valor (ou de um novo, já que `painel.js` mudou aqui).

## Próxima ação concreta
Depois do merge, abrir https://pedrocamargolince.github.io/maGbRAIN/monitor-precos/montar.html e conferir no celular. Para mudar um PC pronto, editar `PRONTOS` em `app/montar.html`.

## Estado da tarefa
Concluída para o que foi pedido, em revisão.

## Crédito das contribuições
Pedro (PedroCamargoLINCE) pediu e conduziu; IA só como ferramenta.
