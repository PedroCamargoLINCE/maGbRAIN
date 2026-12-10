# Decisões

## 2026-12-09: dados numa planilha do Google da rep (sugestão da IA, a confirmar pela rep)
O site é estático (GitHub Pages) e precisa de um lugar compartilhado para as datas. Opções pensadas: Firebase/Supabase (exigem conta e projeto novos), um serviço público de JSON (dados de terceiros sem dono), artefato do Claude (cada morador precisaria de conta). Escolhido: planilha do Google com Apps Script, porque é de graça, fica na conta de alguém da rep, combina com a ideia de "planilha" e não põe dados pessoais no repositório público. O endereço do App da Web vai no link compartilhado, não no código.

## 2026-12-09: três estados por dia
"Em casa", "talvez" e "fora", mais "não marcou". O "talvez" não conta como casa ocupada na contagem, mas tira o dia da lista de casa vazia.

## 2026-12-09: troca da planilha do Google por um serviço sem conta (decisão de PedroCamargoLINCE)
Pedro recusou a configuração da planilha do Google: o site existe justamente para ninguém precisar montar planilha antes. Agora um toque cria a casa da rep num serviço público gratuito de JSON, sem conta (jsonblob.com, com mantledb.sh de reserva), e gera o link. A decisão anterior fica substituída. Custo aceito: os dados ficam num serviço de terceiros sem dono e sem prazo garantido.
