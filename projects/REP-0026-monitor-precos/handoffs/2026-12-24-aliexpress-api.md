# Passagem: preços da China pela API oficial do AliExpress

- Data e participante: 2026-12-24, PedroCamargoLINCE
- Agente/ambiente: Claude Code (nuvem)
- Ideia e Issue: REP-0026
- Branch: `claude/project-thread-evan9i`
- Objetivo desta contribuição: parar a leitura automática do site do AliExpress e deixar pronta a leitura pela API oficial

## O que mudou
- `coleta/internacional.py`: saíram a busca do AliExpress e a leitura de cópias antigas dos anúncios. As leituras de 09 a 23/12/2026 continuam em `precos.csv`.
- `app/montar.html`: leitura da China com mais de 14 dias não entra na conta (`VALE_CHINA`), e os textos avisam quando não há leitura recente.
- `coleta/aliexpress_api.py` e o workflow manual `monitor-precos-aliexpress.yml`: cliente da API oficial, que só roda com a chave do Pedro.

## Verificações e evidências
`python -m unittest discover -s tests` (novo: `tests/test_monitor_aliexpress_api.py`, com respostas inventadas). A API real não foi chamada: não há chave. Os nomes dos campos vêm de bibliotecas de terceiros, porque a referência oficial não abriu sem navegador.

## Pendências e bloqueios
- Cadastro do Pedro no AliExpress e os dois segredos no GitHub.
- Os anúncios não podem ir para o repositório público (contrato da API, cláusula 7.3.2).

## Próxima ação concreta
Com os segredos criados, rodar "Monitor de preços (conferir a API do AliExpress)" e, se a contagem fizer sentido, buscar o preço do dia em `pages.yml` e ligar ao `precoLa` do montador.

## Estado da tarefa
Esperando a chave.
