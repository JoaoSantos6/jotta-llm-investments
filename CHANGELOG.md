# Changelog

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/); versões seguem [SemVer](https://semver.org/lang/pt-BR/).

## [1.7.0] — 2026-12-22

Sessões divididas em tarefas pequenas, estilo spec-kit.

### Adicionado
- `scripts/tarefas.py`: plano de tarefas **derivado dos arquivos** (`session/TASKS.md`), com uma tarefa por ativo e etapa (coletar, aprofundar, analisar, atualizar, revisar, corrigir) e tarefas da carteira; `--proximas` lista até 3 tarefas independentes e `--prompt <verbo> <ATIVO>` imprime o prompt pronto.
- `templates/tarefas/`: modelos de prompt por tarefa, com `licoes.md` reunindo, em um só lugar, as lições de todas as reprovações de revisão (mesma base, igual com igual, uma URL por fonte, sem narrar a coleta, número com leitura, contas por script).
- **Revisão e aprovação por ativo** (`session/revisoes/<ATIVO>.md`), cada uma com o seu limite de 3 ciclos. Ativo aprovado fica travado. O limite estourado em um ativo não trava os demais. Ciclo extra só com autorização do usuário (`session/revisoes/_excecoes.md`). `montar_relatorio.py --final` exige todos os ativos e a carteira aprovados; `--so auto` entrega só os aprovados.
- **Checkpoints** e `ritmo` no briefing (`contínuo` ou `por tarefas`): ao fim de cada ativo ou lote, a LLM avisa que o usuário pode compactar o contexto (`/compact`) ou abrir nova sessão e dizer "continuar".
- Teste 10 (tarefas por ativo e checkpoints).

### Alterado
- `skills/orquestrar-sessao` reescrita em torno do laço de tarefas; `rules/estado.md` ganhou a seção de tarefas e checkpoints; `rules/fluxo.md` (Porta B por ativo); `STATE.md` passa a usar o plano de tarefas para a "Próxima ação".

## [1.6.0] — 2026-12-22

Sessões que sobrevivem ao limite de uso, coleta por script e HTML montado aos poucos.

### Adicionado
- **Estado da sessão** (`rules/estado.md`, `scripts/estado.py`): `session/STATE.md` é gerado a partir dos arquivos, mostra a próxima ação e o que cada ativo já tem (dados, coleta pontual, análise, parte do relatório) e marca partes `desatualizadas`. Retomar vira ler uma tela e seguir de onde parou. Subagentes gravam o arquivo do ativo antes de responder, respondem em até 5 linhas e não são retomados com transcrição longa.
- **Coleta determinística** (`scripts/coletar.py` e `scripts/coleta/`), sem LLM e com fonte, URL e datas:
  - macro: Selic, IPCA, dólar, CDI acumulado e Boletim Focus (BCB);
  - ações: cotação e variações de 1 semana, 12 meses e 5 anos (B3, COTAHIST), receita, lucro, caixa, dívida e fluxo de caixa (CVM, ITR/DFP), fatos relevantes de 12 meses (CVM, IPE) e indicadores de mercado (Fundamentus);
  - downloads com cache em `session/_cache/`, verificação de integridade e nova tentativa;
  - a seção "Pendências para o pesquisador" diz o que sobra para o LLM: release, Formulário de Referência, pares, consenso e causas de eventos.
- `scripts/pesos.py`: pesos da carteira (quantidade × cotação) sem LLM.
- `scripts/montar_relatorio.py`: junta `session/partes/*.md` e gera `relatorio.md`, rascunho em HTML (`relatorio-parcial.html`, com ativos pendentes marcados "Em preparação") e, com `--final`, HTML e PDF com nome por data, hora e ativos. Faz tabela-síntese, ordem por gravidade, alertas, lacunas e numeração única das fontes (sem duplicar). Bloqueia a entrega sem revisão aprovada. Com `--checar`, confere limites de palavras, rótulos e chaves de fonte.
- Formatos `templates/parte-ativo.md` e `templates/parte-carteira.md`; teste 09 (retomada e coleta por script).

### Entrega parcial e revisão
- `montar_relatorio.py --final --so A,B`: no último ciclo reprovado, entrega só os ativos listados em `aprovados:` de `session/revisao.md`, com o aviso `_fora.md` (o que ficou de fora e por quê) no topo e `-parcial` no nome. A trava de aprovação continua: sem `aprovados:` o script recusa.
- `--checar` detecta a mesma URL com nomes diferentes em partes diferentes (fonte compartilhada com nome de uma empresa), falha que reprovava vários ativos de uma vez; `templates/parte-ativo.md` manda dar nome genérico a essas fontes.
- A deduplicação de fontes passou a usar o conjunto de URLs (antes, a primeira URL), e a revisão pode ser fatiada em três revisores independentes (leitura rápida e carteira; ativos 1–7; ativos 8–13 e rodapé).

### Alterado
- A análise é escrita **por ativo** em `session/partes/` e o relatório é montado por script (antes, um analista escrevia tudo e o orquestrador montava à mão).
- Os pesquisadores fazem só as pendências que o script não cobre.
- `rules/escrita.md` 2a: a contagem de palavras do cartão inclui os rótulos fixos e exclui o título e as referências `[n]`. O revisor usa `--checar` no item F3.
- `validar_repo.py` compila os scripts e confere os formatos das partes e as menções no orquestrador.

## [1.5.0] — 2026-11-02

Entrega em arquivo mais limpa.

### Alterado
- **Chat só com o que foi pedido.** Em HTML ou PDF, a resposta no chat é somente o(s) arquivo(s) e o aviso legal, sem resumo, tabela, alertas, frase de apresentação ou caminho em texto. Antes, a skill mandava repetir a leitura rápida no chat. A única exceção é uma frase quando o PDF não pode ser gerado. Regra em `rules/escrita.md` (2a) e `skills/gerar-relatorio`.
- **Nome dos arquivos.** `relatorio-AAAA-MM-DD-HHMM-TICKERS.html` e `.pdf` (mesmo nome-base), no lugar de `relatorio.html` e `relatorio.pdf`: data e hora da geração e ativos analisados. Mais de 4 ativos: três primeiros e `mais-N`. Novas gerações não sobrescrevem as anteriores, exceto no mesmo minuto.
- `templates/relatorio-chat.md` vale só para o formato chat; `orquestrar-sessao`, `PRD`, `CLAUDE.md`, `gerar_pdf.py` e os testes 02, 03 e 08 acompanham as duas mudanças.

## [1.4.0] — 2026-11-01

Brevidade inteligente: a resposta primeiro, curta; o detalhe em "Saiba mais".

### Adicionado
- `rules/escrita.md`, seção 2a: relatório em duas camadas, "Leitura rápida" e "Saiba mais", inspiradas em *Smart Brevity* (VandeHei, Allen e Schwartz).
  - Rótulos fixos por ativo: em uma linha, por que importa, em números, o que observar.
  - Limites de tamanho: cartão de ativo até 80 palavras, resumo da carteira até 60, item de atenção até 40.
  - Sem tabelas na leitura rápida, além da síntese.
  - Regra de coerência entre as camadas; nada obrigatório é cortado.
- HTML interativo:
  - cartões por ativo com botão "Saiba mais";
  - linhas da tabela-síntese clicáveis;
  - botão para abrir e fechar todos os detalhes;
  - fonte exibida ao clicar em `[n]`;
  - tema claro e escuro e tempo estimado de leitura;
  - funciona sem JavaScript, com todo o detalhe aberto.
- Itens F1–F6 (bloqueantes) no checklist do revisor.
- Sessão de teste 08 (brevidade inteligente), agora obrigatória para aprovar uma LLM.
- `validar_repo.py` checa os rótulos de brevidade nos três templates e o botão "Saiba mais" no HTML.

### Alterado
- Templates de relatório (markdown, chat e HTML) reorganizados em "Leitura rápida" + "Saiba mais".
- Detalhe "resumido" passa a ser a leitura rápida; "completo" acrescenta o "Saiba mais".
- PDF: leitura rápida nas primeiras páginas; "Saiba mais" em página nova, todo aberto, com cada ativo em página própria.

### Corrigido
- `gerar_pdf.py`:
  - tenta cada navegador encontrado, em ordem, até um gerar o PDF, com limite de 60 s por navegador;
  - reconhece o `chrome-headless-shell` do Playwright (em contêineres Linux, o Chromium completo pode travar no `--print-to-pdf`);
  - passa `--no-sandbox` quando roda como root.

## [1.3.0] — 2026-10-31

Do número à conclusão: o relatório compara e conclui, em vez de listar dados.

### Adicionado
- `knowledge/leitura-de-indicadores.md`: referências (mediana de 3+ pares, índices setoriais da B3, IFIX, CDI), faixa "em linha", leitura favorável/em linha/desfavorável, tabelas de indicadores de ações e FIIs com a conclusão que cada um permite, conclusões descritivas para múltiplos e P/VP, e a síntese de saúde financeira (sólida, com pontos de atenção, frágil).
- Desempenho em 1 semana, 12 meses e 5 anos contra índice de mercado e do setor; desempenho da carteira contra o CDI.
- Itens E6–E8 no checklist do revisor (sem números soltos, desempenho e saúde presentes, sem especulação nem bastidores da coleta).

### Alterado
- Pesquisadores coletam variação em três janelas, índice do setor, indicadores de 3–5 pares e CDI acumulado.
- Templates: "Como está hoje" com tabelas de desempenho e saúde financeira, ambas com leitura e conclusão; cenário econômico liga cada dado a um ativo da carteira.
- Compliance permite concluir sobre saúde financeira e sobre o que o preço embute, mantendo a proibição de "barato/caro".

## [1.2.0] — 2026-10-31

Relatório escrito para o investidor, não para o framework.

### Adicionado
- `rules/escrita.md`: o framework é invisível no texto ao usuário (sem códigos como AC-02 ou Q3), conclusão primeiro e todo número com o que mede e por que importa. A entrega termina no aviso legal, sem "próximos passos".
- Etapa de **aprofundamento** antes da revisão: o analista registra perguntas em aberto e o orquestrador faz uma coleta pontual em vez de oferecer isso ao usuário no fim.
- Itens E1–E5 (leitura, bloqueantes), C7 e D4 no checklist do revisor.
- Checagem no `validar_repo.py`: templates do leitor não podem conter códigos internos.
- Sessão de teste 07 (leitura do relatório), agora obrigatória para aprovar uma LLM.

### Alterado
- Templates do relatório (markdown, chat e HTML) reorganizados: "Em resumo", "O que merece sua atenção", ativo por ativo (com "Por que essa situação"), carteira como um todo, cenário econômico e "O que esta análise não cobriu".
- Arquivos de `session/analise/` continuam técnicos; o relatório é a tradução para o investidor.
- Exemplos de linguagem em `rules/compliance-cvm.md` e `knowledge/sinais-de-alerta.md` sem jargão interno.

## [1.1.0] — 2026-10-31

Aprofundamento da análise de ações.

### Adicionado
- `knowledge/acoes/qualidade.md`: perfil de qualidade em sete dimensões (Q1–Q7), vantagens competitivas, taxonomia de riscos (sistêmicos × específicos), definição de small cap e regras para citar múltiplos em contexto.
- Critérios AC-09 (cobertura de juros), AC-10 (qualidade do lucro), AC-11 (coerência lucro × proventos), AC-12 (concentração de clientes), AC-13 (diluição) e AC-14 (partes relacionadas).
- Exceções para small caps e setores intensivos em capital; indicadores operacionais por setor; distinção entre negócios intensivos em capital e *asset light*.
- Formulário de Referência, DFP/ITR e índices da B3 como fontes; regras para agregar consenso de várias casas.
- Itens B6, B7 e C6 no checklist do revisor; regras de compliance para métodos de triagem e juízo sobre múltiplos.
- `knowledge/referencias.md` e sessão de teste 06.

### Alterado
- Pesquisador de ações coleta fluxo de caixa, despesa financeira, número de ações, múltiplos históricos e de pares, e dados qualitativos do Formulário de Referência.
- Estado "saudável" de ações exige 9 dos 14 critérios com dados.

## [1.0.0] — 2026-10-31

Primeira versão completa do MVP (roadmap v0.1 a v1.0 do PRD).

### Adicionado
- Ponto de entrada `AGENTS.md` e adaptadores `CLAUDE.md` e `.cursor/rules/jotta-llm-investments.mdc`.
- Rules: princípios, compliance CVM, fontes e dados, fluxo e portas, privacidade.
- Skills: `orquestrar-sessao`, `grill-me`, `coletar-dados`, `classificar-ativo`, `analisar-carteira`, `revisar-relatorio`, `gerar-relatorio`.
- Agentes: orquestrador, pesquisadores (ações, FIIs, Tesouro, macro), analista, revisor.
- Base de conhecimento: sinais de alerta; critérios de ações (com exceções por setor), FIIs (tijolo, papel, FOF, híbridos), Tesouro Direto, macro e carteira; setores; tipos de FII; fontes com fallback; glossário.
- Templates: briefing, dados coletados, relatório canônico, relatório para chat, relatório HTML autocontido, disclaimer.
- Scripts: `gerar_pdf.py` (Chromium headless, sem dependências) e `validar_repo.py`.
- Sessões de teste 01–05 e workflow de CI.
