# Passagem de trabalho

- Data e participante: 10/12/2026, Pedro (PedroCamargoLINCE)
- Agente/ambiente (opcional): Claude Code (sessão na nuvem), com acesso à pasta Downloads do computador do Pedro
- Ideia e Issue: REP-0026 (monitor de preços)
- Branch, commit e PR: `claude/project-thread-8iyfkn`, PR a abrir depois do #76
- Objetivo desta contribuição: deixar o Pangoly como série principal da RAM e aproveitar todas as categorias de peça do site.

## O que mudou
- `coleta/outras_fontes.py pangoly` lê o arquivo com todas as categorias, guarda a série diária inteira em `brutos/pangoly_diario.csv.gz` (fora do site) e grava médias semanais em `app/dados/fontes/pangoly/<tipo>.csv` e a lista em `categorias.json`. O antigo `app/dados/fontes/pangoly.csv` (só RAM) saiu.
- No índice comum, o Pangoly usa só as capacidades que existem desde 2022 (DDR4 8, 16, 32 e 64 GB; DDR5 16, 32 e 64 GB).
- `app/index.html`: "Como o preço chegou até aqui" agora é o Pangoly semana a semana desde jul/2022, com capacidades de 8 a 128 GB; a resposta do topo usa a média mensal do Pangoly e, para meses depois do último download, a leitura diária da KaBuM ajustada ao nível do Pangoly. Sem os arquivos do Pangoly, a página volta ao gráfico antigo (Arquivo + KaBuM).
- `app/historico.html` (nova, aba "Todas desde 2022"): 10 tipos de peça, gráfico de até 5 categorias em R$ ou em índice (jul–ago/2025 = 100), tabela com preço médio da última semana, variação em 3 e 12 meses e desde jul–ago/2025, e aviso de preço parado.
- Testes novos em `tests/test_monitor_fontes.py` (média semanal, arquivo com todas as categorias, arquivos do site).

## Verificações e evidências
- Arquivo `pangoly-todos.json` (13 MB) baixado por Pedro em 10/12/2026: 160 categorias, 135 com dados, de 11/07/2022 a 10/12/2026.
- `python -m unittest discover -s tests`: 60 testes passam.
- Chromium (Playwright) em 1280 px e 390 px, claro e escuro: `index.html`, `historico.html` com os 10 tipos e `componente.html?c=gpu`, sem erros de script e sem rolagem horizontal. Os dois 404 de `componente.html` (arquivos de Arquivo da Internet que a pasta de placa de vídeo ainda não tem) já existiam antes.
- Conferência de nível: DDR5 em dez/2026 dá R$ 184 a 196/GB no Pangoly e R$ 175/GB na KaBuM do mesmo dia; DDR4, R$ 83/GB contra R$ 85/GB.

## Pendências e bloqueios
- As categorias do Pangoly não batem com os grupos de `componente.html` (família de processador em vez de modelo). Ficaram numa página à parte; ligar as duas é trabalho futuro.
- Gráficos de CPU, placa de vídeo e SSD do PCPartPicker continuam sem leitura.

## Próxima ação concreta
Para atualizar (a cada poucos meses): abrir qualquer página de pangoly.com/en/price-trends/ no navegador, F12 > Console, e rodar uma linha que percorra os links do menu e baixe tudo num arquivo só, por exemplo
`(async()=>{const cs=[...new Set([...document.querySelectorAll('a[href*="/price-trends/"]')].map(a=>new URL(a.href).pathname.split('/price-trends/')[1]).filter(p=>p&&p.split('/').length===2))];const o={};for(const c of cs){try{o[c]=JSON.parse(await $.ajax({url:'/en/price-trends/data/'+c,dataType:'text'}))}catch(e){o[c]=null}await new Promise(r=>setTimeout(r,500))}const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(o)]));a.download='pangoly-todos.json';a.click()})()`
(precisa ser `$.ajax`, da própria página). Depois `python coleta/outras_fontes.py pangoly --pasta <Downloads> indice` e commit de `brutos/` e `app/dados/fontes/`.

## Estado da tarefa
Concluída para o que foi pedido (Pangoly principal e todas as categorias no painel).

## Crédito das contribuições
Pedro (PedroCamargoLINCE) pediu, decidiu e baixou os dados; IA só como ferramenta.
