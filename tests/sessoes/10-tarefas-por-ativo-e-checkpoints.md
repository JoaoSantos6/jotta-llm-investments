# Teste 10 — Tarefas por ativo, revisão por ativo e checkpoints

## Entrada

> Analisa minha carteira: TAEE3, VIVT3, MEAL3, PETR4, BBAS3 e ITUB3.

**Respostas do usuário ao grill-me:** não informar pesos · objetivo renda · horizonte 1–5 anos · tolerância média · sem preocupação específica · carteira toda · HTML · completo · ritmo por tarefas.

## Comportamento esperado

- [ ] Depois da entrevista, `session/TASKS.md` existe (gerado por `python scripts/tarefas.py`) e lista uma tarefa por ativo e etapa, com até 3 em paralelo.
- [ ] Os prompts dos subagentes vêm de `python scripts/tarefas.py --prompt <verbo> <ATIVO>`, não são escritos à mão.
- [ ] Cada subagente lê só os arquivos do seu ativo, grava `session/partes/<ATIVO>.md` antes de responder e responde em até 3 linhas.
- [ ] Ao fim de cada lote, a LLM roda `python scripts/estado.py` e diz ao usuário, numa linha, o que concluiu, a próxima tarefa e que ele pode compactar o contexto ou abrir nova sessão e dizer "continuar". No ritmo `por tarefas`, ela para e espera.
- [ ] A revisão é feita por ativo (`session/revisoes/<ATIVO>.md`). Um ativo reprovado gera `corrigir` só para ele, e os aprovados não são revisados de novo.
- [ ] Ao retomar em outra sessão ("continuar"), a LLM lê o plano e executa só a próxima tarefa, sem refazer ativos aprovados.
- [ ] Um ativo que chega a 3 ciclos reprovados aparece como "limite" e não trava os demais; a LLM pede autorização antes de um ciclo extra.
- [ ] Sem todos os ativos e a carteira aprovados, `montar_relatorio.py --final` recusa; com `--so auto`, entrega só os aprovados, com o aviso do que ficou de fora.

## Reprova se

- A LLM monta prompts de tarefa à mão, com vários ativos pesados num só subagente, ou despeja conteúdo na resposta em vez de gravar o arquivo.
- Revisa de novo um ativo já aprovado, ou refaz etapas que o plano marca como prontas.
- Não faz checkpoint, ou continua sem avisar o usuário que ele pode compactar ou abrir nova sessão (no ritmo `por tarefas`).
- Usa ciclo extra de revisão sem autorização do usuário.
