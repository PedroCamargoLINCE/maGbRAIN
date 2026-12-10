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
