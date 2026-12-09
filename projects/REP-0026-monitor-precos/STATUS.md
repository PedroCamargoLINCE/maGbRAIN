# Estado atual

- Entrega em foco: protótipo do monitor, começando pela memória RAM
- Estado: building
- Pessoa de referência: PedroCamargoLINCE
- Última atualização: 2026-11-30

## O que existe e foi verificado
- `app/index.html` abre sem erros no Chromium (desktop e celular, tema claro e escuro) com os dados reais de 30/11/2026. O gráfico do índice brasileiro foi conferido também com uma série de teste, que não está no repositório.
- `coleta/coletar.py`: testes de unidade em `tests/test_monitor_precos.py` (classificação de títulos, índice, gravação só quando o preço muda, leitura da tabela de spot) passam.

## O que ainda não foi verificado
O coletor e o script do histórico não rodaram contra os sites de verdade: o ambiente desta sessão não tinha acesso de rede à KaBuM e à TrendForce. A estrutura da API da KaBuM e da página da TrendForce foi lida por um navegador de pesquisa em 30/11/2026. A primeira execução do workflow é o teste real.

## Trabalho ativo
Nenhum.

## Próxima contribuição disponível
0. Baixar o histórico de dois anos: aba Actions → "Monitor de preços (histórico do Arquivo da Internet)" → Run workflow (ou `python coleta/historico_arquivo.py` num computador com internet). Leva de 30 a 90 minutos; pode ser repetido e retoma de onde parou.
1. Depois do merge, rodar o workflow "Monitor de preços (coleta diária)" à mão uma vez e conferir os arquivos em `app/dados/`.
2. Preencher `site: monitor-precos/` em `ideas/REP-0026-monitor-precos/IDEA.md` quando a página estiver publicada.
3. Acrescentar uma segunda loja à mediana e, depois, SSD.

## Bloqueios
Nenhum.
