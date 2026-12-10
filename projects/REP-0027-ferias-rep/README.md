# Férias da rep

Objetivo: uma planilha interativa para os moradores da rep marcarem os dias em que ficam em casa nas férias (1º de dezembro a 1º de março), com uma visão geral bem visual de quem está em casa em cada dia. Ideia em [REP-0027](../../ideas/REP-0027-ferias-rep/IDEA.md).

## O que tem aqui
- `app/index.html`: o site inteiro, uma página estática sem dependências externas. Na publicação do mapa fica em `ferias-rep/`.

## As abas
- **Visão geral**: placar com ícones (em casa hoje, dias de casa vazia, dia mais cheio, quem falta marcar), o **mapa da casa** (um calendário por mês em que a cor de cada dia mostra quantos estão em casa, vermelho quando ninguém fica), os rostos de quem está em casa no dia tocado e **quem fica quando** (uma barra por pessoa, na cor dela: cheia = em casa, listrada = talvez, linha com ✈️ = fora).
- **Minhas datas**: cada pessoa escolhe o nome, escolhe o pincel (em casa, talvez, fora, apagar) e toca nos dias de um calendário por mês. No computador dá para clicar e arrastar um período. Também há um formulário "de / até" para marcar um período de uma vez.
- **Moradores**: adicionar, editar (nome, bichinho e cor) e remover.
- **Compartilhar**: um botão cria a "casa da rep" e gera o link, com atalho para mandar no WhatsApp; também ajusta o período das férias.

## Onde ficam os dados
Em nenhum lugar deste repositório, e ninguém precisa criar conta ou planilha.
1. **Só neste aparelho**: antes de gerar o link, tudo fica no navegador (localStorage).
2. **Casa da rep**: o botão "Criar e gerar o link" guarda um documento JSON num serviço público gratuito, sem conta: primeiro tenta o jsonblob.com e, se falhar, o mantledb.sh (num espaço de nome aleatório). O endereço vai só no link (`ferias-rep/#casa=jb:...` ou `#casa=md:...`). Cada gravação lê a versão mais nova, aplica só a mudança de quem marcou e grava, para duas pessoas marcando ao mesmo tempo não apagarem uma à outra. A página relê a cada 15 s.

Atalho: `ferias-rep/#moradores=Ana,Bia,Caio` já cadastra os nomes e cria a casa na hora, então os nomes também não entram no código.

Quem tem o link vê e edita as datas, e os serviços são de terceiros sem garantia de prazo: servem para combinar as férias, não para guardar nada importante.

## Usar localmente
`cd app && python -m http.server` e abra http://localhost:8000. Sem planilha, a página entra no modo teste.
