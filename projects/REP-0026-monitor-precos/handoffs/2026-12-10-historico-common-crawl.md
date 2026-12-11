# Histórico pelo Common Crawl (10/12/2026)

## O que mudou
- `coleta/commoncrawl.py`: lê o `cluster.idx` de cada cópia mensal do Common Crawl em data.commoncrawl.org, baixa só os blocos do índice das lojas (KaBuM, Pichau, Terabyte) e, de cada página, só o registro WARC dela (pedidos com `Range`). Não usa index.commoncrawl.org, que vive respondendo 503.
- `coleta/historico_cc.py`: reconhece a peça pelo título (memória, placa de vídeo, processador, SSD), lê o preço com `historico_arquivo.ler_preco` e grava nos mesmos `arquivo.csv`/`indice_arquivo.csv`. Pula cópias já lidas e anota em `app/dados/commoncrawl_sem_preco.txt` as que não têm preço.
- Workflow `monitor-precos-historico-cc.yml`: toda segunda às 4h de Brasília e pelo botão "Run workflow" (campo `desde`).

## Resultado da primeira rodada
Run 48620151835 (2h04): 22 de 24 cópias de dez/2024 a nov/2026; 4.044 leituras novas de memória, 4.971 de placa de vídeo, 1.205 de processador e 2.642 de SSD. A memória passa a ter índice em todos os meses.

## Pendências
- CC-MAIN-2026-12 e CC-MAIN-2025-47 deram 503 no índice: a rodada de segunda tenta de novo.
- Processador tem só 3 meses no índice (modelos demais). Ideia: índice por família e geração.
- O Arquivo da Internet recusa o Actions; `historico_arquivo.py` e `componentes.py --historico` continuam úteis num computador comum.
