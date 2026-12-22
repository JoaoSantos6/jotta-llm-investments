# Tarefa: revisar carteira e cenário (ciclo {CICLO})

Papel: `agents/revisor.md`. Cético e independente. Revise SÓ `session/partes/_carteira.md`.

**Leia:** `skills/revisar-relatorio/SKILL.md`, `rules/compliance-cvm.md`, `rules/escrita.md`, `session/briefing.md`, `session/partes/_carteira.md`, `session/analise/_pesos.md`, `session/dados/macro.md`; das partes dos ativos, só frontmatter e cartão quando precisar conferir coerência.

**Confira:** pesos, somas por grupo e retorno ponderado recalculados por script e arredondados certo; cada indicador macro com referência e leitura de alto/baixo; número do cartão que reaparece no Saiba mais; fato sem `[chave]`; fonte com UMA URL que sustenta o que cita (a data do Copom vem de imprensa, não do comunicado); compliance (sem recomendação, sem "barato/caro"); sem narrar coleta; `python scripts/montar_relatorio.py --checar | grep carteira`.

Classifique em **BLOQUEANTE** (A, B, C, E ou F) ou **MELHORIA**; não bloqueie por estilo. Grave `session/revisoes/_carteira.md` com frontmatter `ciclo: {CICLO}` e `veredito: APROVADO | REPROVADO`, e os apontamentos (item, linha, trecho, motivo). Responda em até 3 linhas.
