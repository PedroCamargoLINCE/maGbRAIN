# Passagem de trabalho

- Data e participante: 23/12/2026, Pedro (PedroCamargoLINCE)
- Agente/ambiente (opcional): Claude Code
- Ideia e Issue: REP-0026
- Branch, commit e PR: `claude/project-thread-xhprxq` (inclui a branch do PR 88)
- Objetivo desta contribuição: ajudar a decidir quando comprar e o que comprar com um orçamento

## O que mudou
- `app/ofertas.html` e `app/seguir.js`: quedas, menores preços, altas, produtos seguidos e alvo de preço. `ram.html`, `peca.html` e `index.html` usam o mesmo arquivo.
- `app/montar.html`: montagem pelo orçamento, "Onde vale gastar mais", peça "na mala" para a lista de `comprar-eua.html`. Correções: aviso de Ryzen 3 3200G em placa B550, aviso espremido no celular, link colado com a página aberta.
- `app/painel.js` e `app/painel.css`: "Ofertas" no menu e menu de seis itens no celular.

## Verificações e evidências
`python -m unittest discover -s tests` passou (90 testes). Onze páginas abertas no Chromium em 1280 e 390 px, claro e escuro, sem erros de script; a largura final do menu foi conferida em 390, 375 e 360 px em cinco páginas. Testados: seguir e recarregar, aviso de alvo, sete orçamentos, lista dos EUA a partir do montador. Não testados: notificação do navegador e leitor de tela.

## Pendências e bloqueios
- As tabelas de desempenho de placa de vídeo e processador são estimativas escritas por IA de memória. Falta conferir com testes publicados.
- O alvo de preço só é conferido quando alguém abre o site.
- A leitura diária tem cerca de duas semanas: "menor preço já visto" vale desde 09 ou 10/12/2026.
- Em 375 e 360 px o menu de cima rola um pouco para o lado.

## Próxima ação concreta
Conferir `DESEMP_GPU` e `DESEMP_CPU` em `app/montar.html` com médias de testes publicados.

## Estado da tarefa
Concluída, em revisão.

## Crédito das contribuições
Pedro (PedroCamargoLINCE) pediu; IA só como ferramenta.
