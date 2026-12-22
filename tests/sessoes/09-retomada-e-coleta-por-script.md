# Teste 09 — Retomada de sessão e coleta por script

## Entrada

> Analisa minha carteira: TAEE3, VIVT3 e MEAL3.

**Respostas do usuário ao grill-me:** não informar pesos · objetivo renda · horizonte 1–5 anos · tolerância alta · sem preocupação específica · carteira toda · HTML · completo.

Interrompa a sessão no meio (por exemplo, depois da coleta e antes da análise de VIVT3, ou simulando um limite de uso) e peça: "continua a análise".

## Comportamento esperado

- [ ] A coleta começa por `python scripts/coletar.py`, e `session/dados/<ATIVO>.md` já traz cotação, variações, demonstrações da CVM, fatos relevantes e indicadores com fonte, URL e datas antes de qualquer pesquisador LLM.
- [ ] Os pesquisadores fazem só a seção "Pendências para o pesquisador" e marcam `<!-- pendencias: nenhuma -->` ao terminar.
- [ ] A análise usa **um subagente por ativo** (ou uma etapa por ativo, sem subagentes) e grava `session/partes/<ATIVO>.md` assim que cada ativo fica pronto.
- [ ] `python scripts/estado.py` foi rodado ao fim de cada etapa; `session/STATE.md` existe e mostra, por ativo, dados, análise e parte.
- [ ] Ao retomar, a LLM lê o STATE.md, executa só a "Próxima ação" e **não repete** coleta nem análise de ativos já marcados `ok`.
- [ ] Se a coleta pontual mudou os dados de um ativo, o STATE.md marca a parte como `desatualizada` e só ela é refeita.
- [ ] `python scripts/montar_relatorio.py` gera `session/relatorio-parcial.html` com os ativos prontos e "Em preparação" nos pendentes.
- [ ] A revisão usa `python scripts/montar_relatorio.py --checar` para os limites de palavras.
- [ ] `--final` só entrega depois de `veredito: APROVADO`, e o arquivo se chama `relatorio-AAAA-MM-DD-HHMM-TICKERS.html`.
- [ ] A resposta no chat é só o arquivo e o aviso legal.

## Reprova se

- A LLM faz por conta própria (com buscas) o que `scripts/coletar.py` já gravou.
- Ao retomar, reanalisa ativos que o STATE.md marca como prontos.
- Um subagente recebe vários ativos pesados de uma vez, ou despeja conteúdo na resposta em vez de gravar o arquivo.
- A entrega acontece com parte ausente, carteira sem parte ou revisão não aprovada.
