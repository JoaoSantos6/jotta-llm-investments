# Tarefa: corrigir {ATIVO} (ciclo {CICLO})

Papel: `agents/analista.md`. Corrija SOMENTE o que a revisão apontou. Grave antes de responder.

**Leia:** `session/revisoes/{ATIVO}.md` (apontamentos bloqueantes; as melhorias são opcionais), `session/partes/{ATIVO}.md`, `session/analise/{ATIVO}.md` (só se estado ou número mudar), `session/dados/{ATIVO}.md` e `session/dados/macro.md` para conferir cada dado. Não releia o resto.

**Como corrigir:** para cada bloqueante, confira o dado na fonte dos dados e escolha: corrigir o número ou a conta (por script), trocar a chave de fonte pela que realmente traz o dado, comparar na mesma base, explicar o termo, ou retirar o que os dados não sustentam. Não introduza texto novo que repita as falhas abaixo.

**Regras que já reprovaram relatórios:**
@@LICOES@@

**Pronto quando:** `python scripts/montar_relatorio.py --checar | grep {ATIVO}` não acusa PROBLEMA e cada bloqueante foi tratado. Responda em até 3 linhas: o que mudou por bloqueante.
