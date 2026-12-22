# Tarefa: carteira e cenário

Papel: `agents/analista.md`. Escreva SOMENTE `session/partes/_carteira.md` no formato de `templates/parte-carteira.md`. Grave antes de responder.

**Leia:** `rules/compliance-cvm.md`, `rules/escrita.md` (seção 2a), `session/briefing.md`, `session/analise/_pesos.md` (pesos já calculados por script; não recalcule à mão), `session/dados/macro.md`. Dos ativos NÃO leia os arquivos inteiros: de cada `session/analise/<ATIVO>.md` só o bloco `## Ficha da carteira` (sed/grep), e de cada `session/partes/<ATIVO>.md` só o frontmatter e `## CARTAO`.

**Conteúdo:** RESUMO (≤ 60 palavras, resposta direta: a carteira está bem? qual a ameaça principal? cite ativos em queda ou perigosos), ATENCAO (até 2 itens, `- [gravidade 1-5] texto ≤ 40 palavras`), CARTEIRA_BREVE (≤ 60 palavras com rótulos), LIMITES (até 3), SAIBA_CARTEIRA (concentração por ativo, setor e classe com os pesos; juros, inflação e câmbio: quem ganha ou perde e em que direção; riscos em comum; seu perfil, descritivo), SAIBA_CENARIO (cada dado macro com o ativo que afeta, a direção, a referência e a leitura de alto/baixo; desempenho contra o CDI com a ressalva de preço sem proventos), FONTES (`[CARTEIRA-n]`, `[MACRO-n]`, uma URL cada).

**Regras que já reprovaram relatórios:**
@@LICOES@@
- Todo número do cartão da carteira reaparece no Saiba mais (ex.: "sem provento declarado" com a mesma soma e critério).
- Somas e retornos ponderados por script, arredondamento conferido.

**Pronto quando:** `python scripts/montar_relatorio.py --checar | grep carteira` não acusa PROBLEMA. Responda em até 3 linhas.
