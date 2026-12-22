# Tarefa: analisar {ATIVO}

Papel: `agents/analista.md`. Uma tarefa é UM ativo. Grave os dois arquivos antes de responder.
{NOTA}

**Leia:** `AGENTS.md`; `rules/compliance-cvm.md`, `rules/escrita.md` (seção 2a), `rules/fontes-e-dados.md`; `skills/classificar-ativo/SKILL.md`; `skills/analisar-carteira/SKILL.md`; `templates/parte-ativo.md`; `knowledge/` da classe do ativo (critérios, qualidade, setores, `leitura-de-indicadores.md`, `sinais-de-alerta.md`); `session/briefing.md`; `session/dados/{ATIVO}.md`; `session/dados/macro.md`. Não leia dados de outros ativos.

**Escreva:**
- `session/analise/{ATIVO}.md`: técnico (classificação com critérios, perfil de qualidade, 8 seções, perguntas em aberto) com `## Ficha da carteira` no topo.
- `session/partes/{ATIVO}.md`: texto do leitor, no formato de `templates/parte-ativo.md`.

**Regras que já reprovaram relatórios (cumpra desde já):**
@@LICOES@@

**Pronto quando:** `python scripts/montar_relatorio.py --checar | grep {ATIVO}` não acusa PROBLEMA. Responda em até 3 linhas: estado e pendências.
