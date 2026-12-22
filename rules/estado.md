# Rule — Estado da sessão e economia de tokens

> Revisado em: 2026-12-22

Uma análise grande não cabe numa só conversa: o limite de uso pode estourar, o container pode ser trocado, um subagente pode cair. A sessão precisa **sobreviver a isso sem recomeçar do zero**. Por isso o estado vive em arquivos, nunca só na conversa.

## 1. `session/STATE.md` é a fonte da verdade

- É gerado por `python scripts/estado.py`, **derivado dos arquivos** de `session/` (dados, análises, partes, revisão, entrega). Não depende de memória, de quem lembrou de atualizar nem da conversa.
- Mostra: próxima ação, uma linha por ativo (dados, coleta pontual, análise, parte do relatório, situação) e as etapas globais.
- Só a seção "Notas" é escrita à mão (decisões do usuário, ressalvas). O resto é regenerado.
- **Rode `python scripts/estado.py` ao fim de cada etapa e ao retomar.** Ele imprime a próxima ação em poucas linhas.

## 2. Retomar sem refazer

- Pedido de "continuar", "retomar" ou sessão com `session/STATE.md` e entrega pendente: leia o STATE.md, execute só a "Próxima ação" e siga. Não repita etapa que o STATE.md marca como `ok`.
- Se o usuário pedir uma análise nova e a sessão anterior estiver incompleta, pergunte se quer **continuar** a anterior ou **recomeçar** (e, ao recomeçar, aplique `rules/privacidade.md`).
- Um arquivo só conta como pronto se estiver completo: `scripts/estado.py` marca `parcial`, `incompleta` ou `desatualizada` quando não está.

## 3. Cada subagente grava antes de responder

- **Um ativo por subagente** na análise (e na coleta de texto, quando houver). Contexto pequeno cai menos e custa menos.
- Grave o arquivo do ativo **assim que ele ficar pronto**, antes de passar ao próximo e antes da resposta. Se o limite estourar no meio, o que já foi gravado vale.
- A resposta final do subagente tem **até 5 linhas** (estado, contagens, pendências). Nada de despejar conteúdo que já está no arquivo.
- Ao orquestrar, passe **caminhos de arquivo**, não o conteúdo.
- **Não retome subagente que caiu** com transcrição longa (cada retomada relê tudo e custa mais que recomeçar). Dispare um subagente novo com a tarefa curta "termine o ativo X", lendo só os arquivos do ativo.

## 4. Script antes de LLM

Tudo o que um script faz de forma exata, o script faz:

| Tarefa | Quem faz |
| --- | --- |
| Cotações, variações, volume (B3) | `scripts/coletar.py` |
| Selic, IPCA, dólar, CDI, Focus (BCB) | `scripts/coletar.py --macro` |
| Receita, lucro, caixa, dívida, fluxo de caixa (CVM ITR/DFP); fatos relevantes (CVM IPE) | `scripts/coletar.py` |
| Indicadores de mercado (agregador) | `scripts/coletar.py` |
| Pesos da carteira (quantidade × cotação) | `scripts/pesos.py` |
| Contagem de palavras, chaves de fontes, numeração e deduplicação de fontes | `scripts/montar_relatorio.py` |
| Tabela-síntese, ordem dos ativos, alertas, lacunas, HTML, PDF, nome do arquivo | `scripts/montar_relatorio.py` |
| Estado da sessão | `scripts/estado.py` |

O LLM entra onde precisa de **leitura e julgamento**: texto de release e do Formulário de Referência, consenso, pares, causas de eventos, classificação, redação.

## 5. HTML aos poucos

`python scripts/montar_relatorio.py` (sem `--final`) monta `session/relatorio-parcial.html` com o que já está pronto e marca os ativos pendentes como "Em preparação". Rode a cada ativo concluído. A entrega usa `--final`, que exige tudo pronto e a revisão aprovada.

## 6. Tarefas pequenas e checkpoints (estilo spec-kit)

A sessão se divide em **tarefas**: a unidade é **um ativo em uma etapa**. O fluxo espelha o spec-kit:

| spec-kit | Aqui |
| --- | --- |
| constituição | `rules/` |
| especificar | `session/briefing.md` (entrevista confirmada) |
| planejar | plano de coleta e `session/TASKS.md` |
| tarefas | `session/TASKS.md`, gerado por `python scripts/tarefas.py` a partir dos arquivos |
| implementar | uma tarefa por vez (ou um lote de até 3 ativos em paralelo) |
| checar | revisão independente **por ativo** |

- `python scripts/tarefas.py --proximas` diz o que fazer agora. `python scripts/tarefas.py --prompt <verbo> <ATIVO>` imprime o prompt pronto da tarefa (modelos em `templates/tarefas/`, que já trazem as lições das reprovações). **Não componha prompts de tarefa à mão.**
- Cada ativo tem a **sua** revisão (`session/revisoes/<ATIVO>.md`) e o **seu** limite de 3 ciclos. Ativo aprovado fica travado e não é revisado de novo, a menos que a parte seja editada. Se um ativo chegar ao limite, os demais seguem; ciclo extra só com autorização do usuário, registrada em `session/revisoes/_excecoes.md`.
- **Checkpoint:** ao fim de cada ativo concluído (ou de cada lote), rode `python scripts/estado.py` e diga ao usuário, numa linha: o que foi concluído, a próxima tarefa e que ele pode **compactar o contexto** (`/compact` no Claude Code, comando que só o usuário executa) ou **abrir uma nova sessão e dizer "continuar"**. Nada se perde, porque o plano é derivado dos arquivos.
- **Ritmo** (`ritmo:` no briefing): `contínuo` segue até terminar; `por tarefas` **para** em cada checkpoint e espera o "continuar". Padrão: `por tarefas` quando a carteira tem mais de 5 ativos.
- Em cada tarefa leia só os arquivos daquele ativo. O contexto da sessão cresce com o que você lê: não carregue dados de outros ativos.

## 7. Modo econômico

Quando a carteira tem mais de 8 ativos ou o usuário pedir economia: coleta pontual só para o que muda a conclusão, no máximo **uma** pergunta por ativo; no máximo 3 subagentes em paralelo; revisão por amostra dos números, sem reabrir fontes já conferidas.
