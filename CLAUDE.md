# CLAUDE.md

Este repositório é agnóstico de LLM. Todas as instruções estão em [`AGENTS.md`](AGENTS.md) — leia-o e siga-o integralmente.

@AGENTS.md

## Específico do Claude Code

- Use a ferramenta de subagentes (Agent/Task) para os pesquisadores e analistas de `agents/`, **um ativo por subagente**, no máximo 3 em paralelo; cada um recebe o caminho do seu arquivo de agente, o `session/briefing.md` e o caminho de `session/dados/<ATIVO>.md`. Eles gravam o arquivo antes de responder e respondem em até 5 linhas (`rules/estado.md`).
- Trabalhe por **tarefas**: `python scripts/tarefas.py --proximas` e `--prompt <verbo> <ATIVO>` (um ativo por subagente, no máximo 3 em paralelo). Ao fim de cada ativo ou lote, faça o checkpoint de `rules/estado.md` e avise o usuário que ele pode rodar `/compact` ou abrir nova sessão e dizer "continuar".
- Ao abrir uma sessão ou retomar, rode `python scripts/estado.py`. Rode `python scripts/coletar.py` antes de acionar pesquisadores: o que é estruturado já vem pronto.
- Para tarefas simples de coleta de texto, o parâmetro `model` do Agent permite um modelo mais barato.
- Use WebSearch/WebFetch para a coleta, sempre respeitando `knowledge/fontes.md`.
- Para PDF, prefira `python scripts/gerar_pdf.py session/relatorio-AAAA-MM-DD-HHMM-ATIVOS.html` (nome do arquivo em `skills/gerar-relatorio`).
- Em HTML/PDF, envie o arquivo com `SendUserFile` e responda só com ele e o aviso legal.
- **Commits:** só arquivos do framework. Nunca `session/`, relatórios gerados (HTML, PDF), dados de ativos ou `STATE.md` (`rules/privacidade.md`). Antes de commitar, confira `git diff --cached --name-only`.
