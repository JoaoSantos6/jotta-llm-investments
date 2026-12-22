# Tarefa: coletar pendências de {ATIVO}

Papel: `{AGENTE}`. Os dados estruturados já foram gravados por `python scripts/coletar.py` em `session/dados/{ATIVO}.md`. Você faz SÓ a seção **"Pendências para o pesquisador"** daquele arquivo.

**Leia:** `skills/coletar-dados/SKILL.md`, `rules/fontes-e-dados.md`, `rules/privacidade.md` (sem quantidades nem dados do usuário em consultas), `knowledge/fontes.md`, `session/dados/{ATIVO}.md`.

**Faça:** para cada pendência, busque na fonte de maior nível, leia a página (trecho de buscador não é fonte) e acrescente ao fim do arquivo, fora do bloco `<!-- auto:... -->`, linhas com valor, URL exata, data de referência e data de coleta. Ausente = "não encontrado" com as fontes tentadas. Sem memória de treino. No máximo ~6 páginas. Dicas: Status Invest e Investing dão 403; funcionam Investidor10, Fundamentus, Dados de Mercado, RI das empresas, dados abertos da CVM e RAD por protocolo; se o WebFetch falhar, use curl com User-Agent de navegador.

**Pronto quando:** troque `<!-- pendencias: N -->` por `<!-- pendencias: nenhuma -->`. Responda em até 3 linhas: lacunas e bloqueios.
