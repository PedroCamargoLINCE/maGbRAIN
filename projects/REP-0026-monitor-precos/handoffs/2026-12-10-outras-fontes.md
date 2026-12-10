# Passagem de trabalho

- Data e participante: 10/12/2026, Pedro (PedroCamargoLINCE)
- Agente/ambiente (opcional): Claude Code (sessão na nuvem, com o navegador do computador do Pedro para ler as fontes)
- Ideia e Issue: REP-0026 (monitor de preços)
- Branch, commit e PR: `claude/project-thread-8iyfkn`
- Objetivo desta contribuição: achar fontes de histórico de preço melhores que as cópias do Arquivo da Internet e pôr no monitor.

## O que mudou
- `coleta/outras_fontes.py` com quatro partes: `comex` (API do Comex Stat, NCMs 8473.30.42 pentes, 8542.32.29 chips DRAM, 8542.32.21 flash, 8473.30.41 placa-mãe), `zoom` (histórico de 12 meses de cada produto de `zoom_produtos.csv`, guarda a mediana mensal e não apaga meses antigos), `pcpartpicker` (lê a linha de preço médio nos PNG da página salva) e `pangoly` (lê os JSON baixados à mão) e `indice` (índice comum, jul–ago/2025 = 100).
- Dados em `app/dados/fontes/`: `comex.csv`, `zoom_produtos.csv`, `zoom_mensal.csv`, `pcpartpicker_memoria.csv`, `pangoly.csv`, `indice.csv`.
- Seção nova `#outras` em `app/index.html` (gráfico DDR4/DDR5 e tabela de variação em 3 e 12 meses) e textos novos em "De onde vêm os dados".
- Workflow mensal `.github/workflows/monitor-precos-fontes.yml` (dia 12) e testes em `tests/test_monitor_fontes.py`.

## Verificações e evidências
- Comex Stat lido em 10/12/2026 pela API pública (navegador do Pedro): 2019-01 a 2026-11. Pente importado: cerca de US$ 30 em jul/2025, US$ 199 em abr/2026, US$ 241 em nov/2026 (mês a mês); na janela de 3 meses, pico em mai/2026 e queda até out/2026.
- Zoom: 42 produtos do catálogo de memória, 19 DDR4 usados; histórico diário de dez/2025 a 10/12/2026.
- PCPartPicker: 13 gráficos salvos por Pedro em 10/12/2026; escala conferida à mão pelos rótulos do eixo; leitura confere com o gráfico (DDR5-6000 2x16GB: ~US$ 120 em jul/2025, ~US$ 680 em dez/2026).
- Pangoly: 5 arquivos (8/16/32 GB DDR4, 16/32 GB DDR5) baixados por Pedro em 10/12/2026 pelo console do navegador, de 11/07/2022 a 09/12/2026. DDR4 em dez/2026: R$ 79/GB mediano, perto dos R$ 85/GB da coleta diária da KaBuM.
- `python -m unittest discover -s tests`: 51 testes passam.
- Página no Chromium (Playwright) em 1280 px claro e 390 px escuro: sem erro no console, sem rolagem horizontal.
- Não verificado: as partes `comex` e `zoom` rodando no GitHub Actions.

## Pendências e bloqueios
- Gráficos de CPU, placa de vídeo e SSD do PCPartPicker também foram salvos, mas não foram lidos (cada página tem a sua lista de escalas).
- Buscapé não foi testado.

## Próxima ação concreta
1. Depois do merge, rodar "Monitor de preços (Comex Stat e Zoom)" à mão e conferir se o Actions alcança as duas APIs.
2. Para atualizar o Pangoly (a cada poucos meses): abrir pangoly.com/en/price-trends/ram/8gb-ddr4 no navegador, F12 > Console e rodar
   `(async()=>{for(const c of ['8gb-ddr4','16gb-ddr4','32gb-ddr4','16gb-ddr5','32gb-ddr5']){const t=await $.ajax({url:'/en/price-trends/data/ram/'+c,dataType:'text'});const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t]));a.download='pangoly-'+c+'.json';a.click();await new Promise(r=>setTimeout(r,1000))}})()`
   (precisa ser `$.ajax`, da própria página; `fetch` simples recebe a página inicial). Depois `python coleta/outras_fontes.py pangoly --pasta <Downloads> indice`.
3. A cada 6 meses, salvar de novo a página de memória do PCPartPicker e rodar
   `python coleta/outras_fontes.py pcpartpicker --pasta "<pasta _files>" --data AAAA-MM-DD --topos <rótulos> indice`.

## Estado da tarefa
Parcial: quatro fontes no ar para memória; CPU, placa de vídeo e SSD pendentes.

## Crédito das contribuições
Pedro (PedroCamargoLINCE) pediu e conduziu; IA só como ferramenta.
