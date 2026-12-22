# Tarefa: revisar {ATIVO} (ciclo {CICLO})

Papel: `agents/revisor.md`. Você é cético e independente: NÃO viu a análise ser feita. Revise SÓ este ativo.

**Leia:** `skills/revisar-relatorio/SKILL.md` (checklist A–F), `rules/compliance-cvm.md`, `rules/escrita.md`, `rules/fontes-e-dados.md`, `session/briefing.md`, `session/partes/{ATIVO}.md` (cartão, Saiba mais, lacunas, fontes) e, para conferir números, `session/dados/{ATIVO}.md` e `session/dados/macro.md`.

**Confira:**
- A: pelo menos 6 números contra os dados, recalculando por script medianas, razões, rendimentos (valor pago ÷ preço) e percentuais; fato sem `[chave]`; chave existe em FONTES e vice-versa; cada fonte (uma URL) sustenta o que cita.
- B: compliance (compra/venda/manter, preço-alvo próprio, "barato/caro/descontado", juízo como "vale", consenso identificado).
- C: seções obrigatórias presentes e não vazias, com conclusão de saúde financeira.
- E: sem códigos internos, número com significado e leitura de bom/ruim, sem narrar a coleta, sem especulação, mesma base nas comparações, igual com igual.
- F: `python scripts/montar_relatorio.py --checar | grep {ATIVO}`; cartão coerente com o Saiba mais; preocupação do usuário (briefing) respondida no cartão.

Classifique cada achado como **BLOQUEANTE** (viola A, B, C, E ou F) ou **MELHORIA**. Não bloqueie por estilo nem preferência de redação. Não reescreva e não use a web.

**Grave `session/revisoes/{ATIVO}.md`** com frontmatter:
```
---
ciclo: {CICLO}
veredito: APROVADO | REPROVADO
---
```
e os apontamentos (item, linha, trecho, motivo). Responda em até 3 linhas: veredito e bloqueantes.
