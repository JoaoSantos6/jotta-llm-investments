---
nome: orquestrar-sessao
descricao: Conduz uma sessão de análise de carteira do início ao fim, chamando as demais skills na ordem, respeitando as portas e podendo ser retomada de onde parou.
papel: agents/orquestrador.md
entradas: pedido do usuário
saidas: session/ completo, session/STATE.md e relatório entregue
---

# Skill — Orquestrar sessão

Regras de estado e economia: [`rules/estado.md`](../../rules/estado.md). Resumo: o estado vive em `session/STATE.md` (derivado dos arquivos), cada etapa grava antes de responder, e script vem antes de LLM.

## Passo a passo

1. **Preparar.** Carregue as rules (ver `AGENTS.md`).
   - Se `session/STATE.md` existir com entrega pendente, pergunte se o usuário quer **continuar** a sessão anterior ou **recomeçar**. Ao continuar, vá para a "Próxima ação" do STATE.md (rode `python scripts/estado.py`) e pule o que já está `ok`.
   - Se `session/` tiver uma sessão já entregue ou o usuário quiser recomeçar, aplique `rules/privacidade.md` (arquivar ou apagar).
   - Crie `session/dados/`, `session/analise/` e `session/partes/`.
2. **Entrevista.** Execute [`skills/grill-me`](../grill-me/SKILL.md) até `session/briefing.md` ter `status: confirmado`. *(Porta A)*
3. **Plano de coleta.** A partir do briefing, monte a lista de trabalho: `macro`, e os ativos por classe. Grave o plano no topo de `session/log.md`. Rode `python scripts/estado.py`.
4. **Coleta determinística.** Rode `python scripts/coletar.py --tudo` (ou `--macro` e `--ativos A,B`). Em segundos e sem tokens, grava cotações, variações, demonstrações e fatos relevantes oficiais e os indicadores de mercado, e lista em "Pendências para o pesquisador" o que sobra.
5. **Coleta de texto (pesquisadores).** Execute [`skills/coletar-dados`](../coletar-dados/SKILL.md) só para as pendências: **um subagente por ativo** (no máximo 3 em paralelo), cada um com o caminho de `session/dados/<ATIVO>.md`. Sem subagentes, faça em sequência. Confira pelo STATE.md (`dados: ok`).
6. **Pesos.** Com quantidades no briefing, rode `python scripts/pesos.py` (grava `session/analise/_pesos.md`).
7. **Classificação e análise.** **Um analista por ativo**, em paralelo (até 3), cada um lendo só `session/dados/<ATIVO>.md`, `session/dados/macro.md` e o briefing, e gravando `session/analise/<ATIVO>.md` (técnico) e `session/partes/<ATIVO>.md` (formato de [`templates/parte-ativo.md`](../../templates/parte-ativo.md)). Execute [`skills/classificar-ativo`](../classificar-ativo/SKILL.md) e [`skills/analisar-carteira`](../analisar-carteira/SKILL.md).
8. **Aprofundamento.** Leia as "Perguntas em aberto" das análises. Faça **uma rodada**, com até 2 perguntas por ativo (1 em modo econômico), com coleta pontual gravada na seção "Coleta pontual (aprofundamento)" de `session/dados/<ATIVO>.md`. O STATE.md passa a marcar a parte como `desatualizada`; um subagente novo e curto a atualiza. O que continuar sem resposta vai para "O que esta análise não cobriu".
9. **Carteira e cenário.** Um analista escreve `session/partes/_carteira.md` ([`templates/parte-carteira.md`](../../templates/parte-carteira.md)) a partir dos estados e fichas dos ativos, de `_pesos.md` e do macro.
10. **Montagem e revisão.** Rode `python scripts/montar_relatorio.py` (gera `session/relatorio.md` e o rascunho em HTML) e execute [`skills/revisar-relatorio`](../revisar-relatorio/SKILL.md) com um revisor independente. Se `REPROVADO`, devolva os apontamentos ao analista **do ativo afetado**, remonte e revise de novo (máx. 3 ciclos, `rules/fluxo.md`). *(Porta B)*
11. **Entrega.** Rode `python scripts/montar_relatorio.py --final`, que exige tudo pronto e a revisão aprovada, e entregue conforme [`skills/gerar-relatorio`](../gerar-relatorio/SKILL.md). Em HTML ou PDF, o chat recebe somente o(s) arquivo(s) e o aviso legal. A entrega termina no aviso legal: sem "próximos passos", sem ofertas e sem perguntas (`rules/escrita.md`).

Depois de **cada** etapa, rode `python scripts/estado.py`.

## Orçamento de uso

- Subagentes recebem **caminhos**, não conteúdo, e respondem em até 5 linhas.
- Prefira vários subagentes pequenos a poucos grandes: um ativo por subagente.
- Se o limite de uso estourar, nada se perde: reabra a sessão, rode `python scripts/estado.py` e continue.
- Retomar subagente caído relê a transcrição inteira. Dispare um novo, com a tarefa curta.

## Comunicação com o usuário durante a sessão

- Ao iniciar cada fase, uma linha de status: "Coletando dados de 3 FIIs e 2 ações…".
- Não despeje dados brutos no chat; eles ficam em `session/dados/`.
- Linhas de status são curtas e não usam códigos internos nem nomes de etapas do framework.
- Se uma fonte bloquear, siga o fallback de `knowledge/fontes.md` sem interromper o usuário.

## `session/log.md`

Registro cronológico curto: plano de coleta, subagentes disparados, fontes bloqueadas, ciclos de revisão e veredito. Uma linha por evento, com hora.
