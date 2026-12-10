# Decisões

| Data | Decisão | Motivo |
|---|---|---|
| 2026-11-30 | Começar pela memória RAM, com a tendência geral acima do histórico por produto. | Pedido do proponente. |
| 2026-11-30 | Nenhum dado de exemplo: cada número tem fonte e etiqueta (coletor, lido à mão, notícia). | O proponente quer responder uma pergunta real sobre preços. |
| 2026-11-30 | (Sugestão da IA, a confirmar) Brasil e KaBuM como primeira fonte; mediana de R$/GB como medida da tendência. | KaBuM tem API pública de catálogo; mediana resiste a anúncios absurdos; R$/GB compara capacidades diferentes. |
| 2026-11-30 | (Sugestão da IA, a confirmar) Coleta diária por GitHub Actions gravando direto na `main`. | Sem servidor nem custo; o mapa já é publicado a partir da `main`. Custo: um commit automático por dia. |
| 2026-12-09 | Histórico de dois anos a partir de cópias do Arquivo da Internet (KaBuM, Pichau, Terabyte), com link de cada cópia. | O proponente pediu dois anos de histórico; nenhuma fonte aberta tem histórico pronto de preço de RAM no Brasil. |
| 2026-12-09 | Coleta e histórico rodam no GitHub Actions, inclusive o histórico toda semana. | Pedido do proponente (internet instável no local dele); o ambiente das sessões não alcança as lojas. |
| 2026-12-09 | A resposta do topo ("a RAM baixou?") é calculada dos dados toda vez que a página abre. | Evita texto desatualizado quando os preços mudam. |
| 2026-12-09 | Cópias de produto sem estoque e anúncios de PC montado ou kit ficam fora do índice mensal (continuam em `arquivo.csv` com `disponivel=0`). | Página sem estoque mantém o último preço, às vezes de meses antes; isso puxava outubro de 2026 para baixo. |
| 2026-12-10 | Painel reorganizado por componente (barra no topo) com duas visões da RAM, "No Brasil" e "Trazer de fora"; explicações longas ficam recolhidas e os números viram gráfico. | O proponente achou o site denso e difícil de entender e quer acompanhar placa de vídeo, processador e outros componentes no mesmo painel. |
| 2026-12-10 | (Sugestão da IA, a confirmar) Placa de vídeo, processador e SSD aparecem na barra como "em breve" até existir preço coletado; a aba liga sozinha quando os dados chegam. Nesses componentes a medida é o preço típico por chip, por modelo ou por faixa de capacidade (no SSD, também R$ por TB). | Mostra para onde o painel vai sem inventar número; R$/GB não serve para placa de vídeo nem processador. |
| 2026-12-10 | Fontes novas de histórico além do Arquivo da Internet: Comex Stat (importações por NCM), Zoom (12 meses por produto), Pangoly (média em reais desde 2022) e PCPartPicker (EUA, lido das imagens dos gráficos), postas num índice comum com julho e agosto de 2025 = 100. | O proponente achou o histórico do Arquivo ralo e ruidoso e aprovou a proposta em 10/12/2026. |
| 2026-12-10 | (Sugestão da IA, a confirmar) Comex em janela de 3 meses; Zoom encadeado por média geométrica das variações e preso ao nível do Arquivo em dez/2025. | Mês a mês a importação pula com a mistura de produtos; a maioria dos anúncios do Zoom fica parada e a mediana das variações daria 1. |
| 2026-12-10 | Páginas atrás de verificação anti-robô (PCPartPicker, Pangoly) entram só quando uma pessoa salva a página no próprio navegador; o monitor não tenta passar pela verificação. | Limite de uso das fontes; não dá para automatizar sem burlar a verificação. |
