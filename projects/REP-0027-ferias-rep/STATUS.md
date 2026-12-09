# Estado atual

- Entrega em foco: primeiro protótipo da planilha de férias
- Estado: building
- Pessoa de referência: PedroCamargoLINCE
- Última atualização: 2026-12-09 (## O que existe e foi verificado
- `app/index.html` sem erros no Chromium (desktop e iPhone 13 emulado), com Playwright: link `#moradores=` cria a casa com os 9 nomes, outra pessoa abre o link no celular e marca, as duas marcações ficam no documento sem uma apagar a outra; quando o primeiro serviço falha, a casa é criada no segundo.
- Os dois serviços foram imitados no teste. O ambiente da sessão não conseguiu falar com eles de verdade.

## O que ainda não foi verificado
Se jsonblob.com e mantledb.sh respondem de verdade ao navegador (CORS e cabeçalhos). O primeiro teste real é abrir o link com `#moradores=` depois da publicação.

## Trabalho ativo
Nenhum.

## Próxima contribuição disponível
1. Conferir no celular que o botão gera o link e que outra pessoa vê as marcações.
2. Ideias para depois: lembrete de quem ainda não marcou, observação por dia ("chego à noite"), exportar uma imagem para o grupo.

agem e mandar no grupo.

## Bloqueios
Nenhum.
