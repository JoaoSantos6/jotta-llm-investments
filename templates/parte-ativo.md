<!-- Parte de UM ativo, escrita pelo analista em session/partes/<ATIVO>.md. O montador (scripts/montar_relatorio.py)
     junta todas as partes: tabela-síntese, alertas, ordem, numeração das fontes, HTML e PDF.
     Siga rules/escrita.md (seção 2a) e o cartão de templates/relatorio.md.
     Citações usam chaves [TICKER-n] (ex.: [TAEE3-4]); o montador troca por números únicos e junta fontes repetidas.
     Dados macro: [MACRO-n] com a fonte listada em ## FONTES como qualquer outra.
     Cada fonte tem UMA URL. Fonte que traz dados de várias empresas (arquivos da CVM, da B3) leva nome genérico
     (ex.: "CVM — comunicados ao mercado (IPE), arquivo de 2026"), igual em todas as partes, nunca o nome de uma empresa. -->
---
ativo: TICKER
nome: Nome curto
estado: Atenção            # Saudável | Atenção | Em queda | Perigoso
frase: Até 30 palavras para a tabela-síntese, com [TICKER-n].
atencao: Até 40 palavras para "O que merece sua atenção" (ou "nenhum").
gravidade: 3               # 1 a 5, para ordenar os alertas da carteira (5 = mais grave)
---
## CARTAO
### TICKER — Nome · 🟡 Atenção

**Em uma linha.** Até 30 palavras. [TICKER-n]

**Por que importa.** Consequência possível para proventos, preço ou risco.

**Em números.**
- valor [TICKER-n]: o que significa e se é bom ou ruim (até 20 palavras)
- (até 3 itens)

**O que observar.** Evento ou indicador (data) — por que importa.

## SAIBA_MAIS
## Saiba mais: TICKER — Nome · 🟡 Atenção

### Por que essa situação
### Como está hoje
### O que vem pela frente (3–12 meses)
### Setor e cenário
### O que pode mudar o quadro
### Riscos
### O que acompanhar

## LACUNAS
- Dado que faltou e o efeito na leitura. (No máximo uma lacuna com o prefixo "CONCLUSÃO:" para as que mudam a conclusão.)

## FONTES
[TICKER-1] Nome da fonte — URL — ref. AAAA-MM-DD — coletado em AAAA-MM-DD
