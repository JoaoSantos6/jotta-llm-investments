# Rule — Privacidade

> Revisado em: 2026-12-22

- A carteira do usuário só é gravada em `session/`, que está no `.gitignore`. **Nunca** escreva dados da carteira em outro lugar do repositório.
- Nunca faça commit, push ou upload de qualquer arquivo de `session/`.
- **O que nunca é versionado:** tudo que nasce da análise de uma carteira. Isso inclui `session/` inteiro (briefing, dados, análises, partes, revisões, log, `STATE.md`, pesos, cache), os relatórios gerados (`relatorio-*.html`, `relatorio-*.pdf`, `relatorio.md` da sessão, `relatorio-parcial.html`) e qualquer PDF. O repositório versiona só o framework: `rules/`, `skills/`, `agents/`, `knowledge/`, `templates/`, `scripts/`, `tests/`, `docs/` e a documentação.
- **Antes de cada commit:** rode `git status --short` e `git diff --cached --name-only` e confirme que só há arquivos do framework. Prefira `git add <caminhos do projeto>` a `git add -A`. Se aparecer arquivo de sessão, retire-o do índice (`git restore --staged <arquivo>`) e não commite.
- Não envie a carteira (tickers + quantidades) em consultas de busca. Busque cada ativo isoladamente, sem quantidades ou valores do usuário.
- Não peça dados pessoais (nome, CPF, corretora, patrimônio total). Quantidades e percentuais são opcionais.
- Ao iniciar uma sessão com `session/` já preenchido, pergunte se o usuário quer arquivar a sessão anterior em `session/_arquivo/AAAA-MM-DD/` (local) ou apagá-la.
