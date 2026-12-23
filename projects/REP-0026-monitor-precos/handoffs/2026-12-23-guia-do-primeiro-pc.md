# Passagem: guia do primeiro PC e montador com a resposta primeiro

- Data e participante: 2026-12-23, PedroCamargoLINCE
- Agente/ambiente: Claude Code (nuvem)
- Ideia e Issue: REP-0026
- Branch: `claude/project-thread-evan9i`
- Objetivo desta contribuição: percorrer o site no celular como quem nunca montou um PC e corrigir o que confunde, sem tirar detalhes

## O que mudou
- `app/guia.html` (novo): peças, compra, montagem, primeira vez que liga e glossário.
- `app/painel.js`: `GLOSSARIO`, `comTermos` (palavra que explica ao toque) e `papel` em `EXPLICA`.
- `app/montar.html`: a resposta do orçamento vem primeiro, monitor dentro do valor (`TELA`, `&tela=1`), "O que ainda não está no total".
- `app/index.html`: opção do monitor e entrada para o guia.
- `app/meu-pc.html`: "Copiar lista de compras" e "Antes de pagar".

## Verificações e evidências
`python -m unittest discover -s tests` e percurso no Chromium em 390 px (orçamento, montagem, troca de peça, Meu PC, todas as compras, guia). Não testado: leitor de tela e iPhone de verdade.

## Pendências e bloqueios
- Os arquivos comuns agora usam `?v=2026-12-23e`: ao mudar um deles, troque em todas as páginas.
- As palavras do glossário não funcionam dentro da janela de escolha de peças: a caixa de explicação ficaria atrás dela.
- O guia é texto geral, escrito pela IA e ainda não revisado por quem monta PCs.

## Próxima ação concreta
Pedro ler o guia e corrigir o que não bate com a prática; depois, acrescentar uma segunda loja à leitura diária.

## Estado da tarefa
Concluída com o merge.
