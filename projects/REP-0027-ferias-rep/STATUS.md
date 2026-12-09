# Estado atual

- Entrega em foco: primeiro protótipo da planilha de férias
- Estado: building
- Pessoa de referência: PedroCamargoLINCE
- Última atualização: 2026-12-09

## O que existe e foi verificado
- `app/index.html` abre sem erros no Chromium (desktop 1280 px e iPhone 13 emulado). Verificado com Playwright: cadastro de 4 moradores, arrastar para marcar um período, marcar por "de / até", tocar num dia no celular, troca do modo teste para a planilha e envio do que estava no modo teste.
- O caminho da planilha foi testado contra uma imitação do App da Web (mesmas operações e mesmo formato de resposta), não contra o Google de verdade.

## O que ainda não foi verificado
`app/planilha.gs` não rodou num Apps Script real. O primeiro teste real é criar a planilha seguindo a aba "Planilha" do site.

## Trabalho ativo
PR deste protótipo.

## Próxima contribuição disponível
1. Depois do merge, conferir que `https://pedrocamargolince.github.io/maGbRAIN/ferias-rep/` abre (o campo `site` já aponta para lá).
2. Criar a planilha da rep, conectar e mandar o link no grupo; anotar aqui qualquer passo do Google que tenha mudado.
3. Ideias para depois: lembrete de quem ainda não marcou, campo de observação por dia ("chego à noite"), exportar para imagem e mandar no grupo.

## Bloqueios
Nenhum.
