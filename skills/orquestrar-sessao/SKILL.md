---
nome: orquestrar-sessao
descricao: Conduz uma sessão de análise de carteira por tarefas pequenas (um ativo por etapa), com checkpoints, podendo ser retomada de onde parou.
papel: agents/orquestrador.md
entradas: pedido do usuário
saidas: session/ completo, session/STATE.md, session/TASKS.md e relatório entregue
---

# Skill — Orquestrar sessão

Regras de estado, tarefas e economia: [`rules/estado.md`](../../rules/estado.md). Resumo: o plano de trabalho vive em `session/TASKS.md` (derivado dos arquivos), a unidade é **um ativo em uma etapa**, cada ativo tem a sua revisão e o seu limite de ciclos, e o fluxo para em checkpoints onde o usuário pode compactar o contexto ou abrir uma nova sessão.

## Passo a passo

1. **Preparar.** Carregue as rules (ver `AGENTS.md`).
   - `session/STATE.md` com entrega pendente: pergunte se o usuário quer **continuar** ou **recomeçar**. Ao continuar, rode `python scripts/tarefas.py` e siga a "Próxima tarefa".
   - Sessão já entregue, ou usuário quer recomeçar: aplique `rules/privacidade.md` (arquivar ou apagar).
   - Crie `session/dados/`, `session/analise/`, `session/partes/` e `session/revisoes/`.
2. **Entrevista.** Execute [`skills/grill-me`](../grill-me/SKILL.md) até `session/briefing.md` ter `status: confirmado` (inclui o `ritmo`). *(Porta A)*
3. **Plano.** Grave o plano de coleta no topo de `session/log.md` e rode `python scripts/tarefas.py` (gera `session/TASKS.md`).
4. **Coleta determinística.** `python scripts/coletar.py --tudo` (cotações, demonstrações, fatos relevantes, indicadores e macro, sem tokens).
5. **Laço de tarefas.** Repita até não haver tarefa pendente:
   1. `python scripts/tarefas.py --proximas` lista até 3 tarefas independentes (um ativo cada).
   2. Para cada tarefa, imprima o prompt com `python scripts/tarefas.py --prompt <verbo> <ATIVO>` e entregue-o a **um subagente** (ou execute você mesmo, em sequência, se não houver subagentes). Tarefas de script (`coletar.py`, `pesos.py`) rodam direto.
   3. Verbos: `coletar` (pendências de texto), `analisar`, `aprofundar` (uma rodada de coleta pontual), `atualizar` (a parte depois da coleta pontual), `revisar`, `corrigir`; e, para a carteira, `carteira`, `revisar-carteira`, `corrigir-carteira`.
   4. **Checkpoint** (`rules/estado.md`, seção 6): `python scripts/estado.py`, uma linha ao usuário e, no ritmo `por tarefas`, parar e esperar "continuar".
6. **Revisão por ativo.** A revisão é uma tarefa como as outras: um revisor independente por ativo, gravando `session/revisoes/<ATIVO>.md` (`ciclo`, `veredito`). `REPROVADO` gera a tarefa `corrigir` do **mesmo ativo**. O limite é de 3 ciclos por ativo; ao atingir, o plano mostra "limite" e é preciso a autorização do usuário (`session/revisoes/_excecoes.md`) ou a entrega parcial. *(Porta B, por ativo)*
7. **Carteira e cenário.** Com todos os ativos analisados: `python scripts/pesos.py`, tarefa `carteira`, depois `revisar-carteira` (e `corrigir-carteira`).
8. **Entrega.** Com todos os ativos e a carteira aprovados, `python scripts/montar_relatorio.py --final`. No limite de ciclos, `--final --so auto` entrega só os ativos aprovados, com `session/partes/_fora.md` explicando o que ficou de fora (`skills/gerar-relatorio`). Em HTML ou PDF, o chat recebe somente o(s) arquivo(s) e o aviso legal (`rules/escrita.md`).

O HTML pode ser montado a qualquer momento com `python scripts/montar_relatorio.py` (rascunho `relatorio-parcial.html`).

## Orçamento de uso

- Subagentes recebem **o prompt da tarefa** (gerado) e respondem em até 3 linhas. Prefira tarefas pequenas a lotes grandes.
- Retomar subagente caído relê a transcrição inteira: dispare um novo com o mesmo prompt (os arquivos já gravados valem).
- Quanto mais ativos, mais importante o checkpoint: compactar o contexto depois de cada ativo ou lote mantém a sessão curta.

## Comunicação com o usuário durante a sessão

- Ao iniciar cada fase, uma linha de status curta ("Analisando TAEE3, VIVT3 e ITSA4…"), sem códigos internos nem nomes de etapas do framework.
- Não despeje dados brutos no chat; eles ficam em `session/dados/`.
- Se uma fonte bloquear, siga o fallback de `knowledge/fontes.md` sem interromper o usuário.

## `session/log.md`

Registro cronológico curto: plano de coleta, subagentes disparados, fontes bloqueadas, ciclos de revisão e veredito, autorizações do usuário. Uma linha por evento, com hora.
