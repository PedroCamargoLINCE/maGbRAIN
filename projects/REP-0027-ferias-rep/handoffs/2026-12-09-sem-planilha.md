# Passagem de trabalho

- Data e participante: 09/12/2026, PedroCamargoLINCE
- Agente/ambiente (opcional): Claude Code (sessão na nuvem)
- Ideia e Issue: REP-0027; sem Issue
- Branch, commit e PR: `claude/project-thread-s74zpo`
- Objetivo desta contribuição: tirar a etapa de criar planilha do Google; gerar o link da rep com um toque

## O que mudou
- Sai `app/planilha.gs` e a aba "Planilha". Entra a aba "Compartilhar": botão "Criar e gerar o link", atalho para o WhatsApp e período das férias.
- Armazenamento sem conta: jsonblob.com, com mantledb.sh de reserva; endereço só no link (`#casa=...`).
- `#moradores=...` cadastra os nomes e já cria a casa.

## Verificações e evidências
Playwright com os dois serviços imitados: criação com os 9 nomes, duas pessoas marcando em aparelhos diferentes sem uma apagar a outra, troca automática para o segundo serviço quando o primeiro falha. Sem erros no console.

## Pendências e bloqueios
Os serviços reais não foram alcançados desta sessão; o primeiro teste real é no celular depois da publicação.

## Próxima ação concreta
Abrir `ferias-rep/#moradores=...`, conferir o link gerado e abrir em outro aparelho.

## Estado da tarefa
Parcial: falta o teste com os serviços reais.
