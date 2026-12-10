# Passagem de trabalho

- Data e participante: 10/12/2026, Pedro (PedroCamargoLINCE)
- Agente/ambiente (opcional): Claude Code (sessão na nuvem), com acesso à pasta Downloads do computador do Pedro
- Ideia e Issue: REP-0026 (monitor de preços)
- Branch, commit e PR: `claude/project-thread-8iyfkn`, PR depois do #78
- Objetivo desta contribuição: ler o PCPartPicker de todas as peças, como foi feito com o Pangoly.

## O que mudou
- `coleta/outras_fontes.py pcpartpicker --pasta <pasta>`: lê todos os gráficos `*.usd.*.png` das páginas salvas (todas as subpastas `_files`). O dia sai do nome do arquivo e o valor do topo do eixo, do desenho do rótulo, comparado com `coleta/pcpartpicker_rotulos.json` (35 rótulos conhecidos). `--data` saiu; `--topos serie=valor` só é preciso para um rótulo novo, e o script diz qual.
- Quando o traço preto cobre a linha de $0 (meses sem oferta), o zero passa a ser 400 px abaixo do topo, a geometria comum dos 113 gráficos.
- Série diária em `brutos/pcpartpicker_diario.csv.gz` (fora do site); médias semanais em `app/dados/fontes/pcpartpicker/<tipo>.csv` com os mesmos tipos do Pangoly (cpu, vga, ram, ssd, hdd, psu, monitor). `app/dados/fontes/pcpartpicker_memoria.csv` saiu (o índice de memória agora lê o arquivo diário).
- `app/peca.html`: seção "Brasil e Estados Unidos", com o índice do Pangoly e o do PCPartPicker (jul–ago/2025 = 100) e a tabela das categorias dos EUA. `app/painel.js`: `pangolyTipo` aceita a fonte e `nomePcpp` dá nome às categorias. `app/fontes.html`: texto e tabela do PCPartPicker.

## Verificações e evidências
- 113 de 113 gráficos lidos; 110 categorias com preço.
- Topos automáticos de memória iguais aos digitados antes: os 7.007 valores diários de `pcpartpicker_memoria.csv` saíram idênticos.
- Conferência visual: SSD NVMe 2 TB de ~US$ 170 (jun/2025) a ~US$ 420 (dez/2026); RTX 5070 de ~US$ 780 a ~US$ 1.026, como nas imagens.
- `python -m unittest discover -s tests`: 63 testes passam.
- Chromium (Playwright) em 1280 px e 390 px, claro e escuro: `peca.html` (placa de vídeo, processador, SSD, HD, fonte, monitor, placa-mãe), `index.html`, `ram.html` e `fontes.html`, sem erros de script nem rolagem horizontal. Os dois 404 de `peca.html?c=gpu|cpu|ssd` já existiam.

## Pendências e bloqueios
- Placa-mãe, gabinete e cooler não têm página de tendência no PCPartPicker.
- As categorias do PCPartPicker e do Pangoly são recortes diferentes; a comparação é de direção.

## Próxima ação concreta
A cada 6 meses (cada gráfico cobre 18 meses): abrir no Chrome pcpartpicker.com/trends/price/memory/, /cpu/, /video-card/, /internal-hard-drive/, /power-supply/ e /monitor/, salvar cada uma com Ctrl+S ("Página da Web, completa") e rodar `python coleta/outras_fontes.py pcpartpicker --pasta <Downloads> indice`. Commit de `brutos/` e `app/dados/fontes/`.

## Estado da tarefa
Concluída para o que foi pedido.

## Crédito das contribuições
Pedro (PedroCamargoLINCE) pediu e salvou as páginas; IA só como ferramenta.
