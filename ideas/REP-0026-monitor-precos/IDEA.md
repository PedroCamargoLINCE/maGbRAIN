---
id: REP-0026
title: "Monitor de preços de peças de computador"
status: building
owner: PedroCamargoLINCE
site: monitor-precos/
---

# Monitor de preços de peças de computador

## Registro
Um site estilo dashboard que acompanha o **preço médio das peças de computador desktop** ao longo do tempo, para decidir o momento certo de montar o PC. O mais importante é a **tendência geral de cada componente** (por exemplo, o preço típico da memória RAM mês a mês); o histórico produto por produto também entra, em segundo plano. Começa pela memória RAM, que subiu muito de preço: a pergunta que motiva tudo é "a RAM baixou mesmo agora, como andam dizendo?".

Primeiro protótipo: preços da KaBuM coletados todo dia (mediana por tipo e capacidade, e cada produto), o preço spot dos chips de DRAM na TrendForce como termômetro mundial e uma linha do tempo com os números citados pela imprensa, sempre com a fonte de cada valor. Em 09/12/2026 ganhou dois anos de histórico, tirados de cópias antigas das páginas de produto guardadas no Arquivo da Internet.

## Relato original
> Adicione uma ideia nova no MagBrain e já inicie uma thread para realmente criar essa ideia. Já quero o protótipo dela. Será um monitor, né? um site que vai fazer o monitoramento do preço médio de peças de computador, desktops. Isso surge de uma ideia que, já que a RAM e a memória RAM subiram o preço absurdamente nos últimos tempos, eu estou esperando um momento oportuno para montar meu computador. Algumas pessoas me disseram que agora, nesse momento, as memórias abaixaram um pouco o preço, mas eu não sei se isso é verdade de fato. Então eu quero um site meio dashboard, onde eu consiga ver o histórico do preço dessas memórias e etc. Produto por produto também, mas é importante ver a tendência geral daquele componente. Então eu quero um site para poder ver esse tipo de coisa, por favor.

## Origem e autoria
Proposta trazida ao mapa em 30/11/2026, numa sessão com Claude Code, já com o pedido do protótipo. Crédito: **PedroCamargoLINCE**, mesma identidade confirmada em 18/11/2026 (ver contributions/2026-11-18-ideias-docker-rag.json); ficha desta entrega em contributions/2026-11-30-monitor-precos.json.

## Sugestões da IA (opcional)
Sugestões, não decisões humanas:
- Usar Brasil e reais como leitura principal (inferência: o proponente compra aqui) e a KaBuM como primeira loja, porque ela tem uma API pública de catálogo. Pichau, Terabyte e Mercado Livre podem entrar depois para a mediana não depender de uma loja só.
- Medir a tendência pela **mediana de R$/GB** por tipo (DDR4, DDR5), que compara pentes de capacidades diferentes e não se mexe por um anúncio absurdo.
- Depois da RAM, as próximas peças naturais são SSD (que também subiu com a crise de memória), placa de vídeo e processador.

## Próxima contribuição (opcional)
Protótipo publicado em `monitor-precos/` (ver [projects/REP-0026-monitor-precos](../../projects/REP-0026-monitor-precos/README.md)), com dois anos de histórico tirados de cópias do Arquivo da Internet e coleta diária da KaBuM e da TrendForce. Próximos passos: uma segunda loja na leitura diária, para a mediana não depender só da KaBuM, e depois SSD.
