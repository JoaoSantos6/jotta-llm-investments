#!/usr/bin/env python3
"""Coleta determinística (sem LLM) dos dados que dependem só de fontes oficiais estruturadas.

Uso:
    python scripts/coletar.py --macro
    python scripts/coletar.py --ativos TAEE3,VIVT3
    python scripts/coletar.py --tudo              # macro + todos os ativos do session/briefing.md

Grava session/dados/<ATIVO>.md (e macro.md) no formato do framework, com fonte, data de referência e data de coleta.
Preenche só o bloco entre <!-- auto:inicio --> e <!-- auto:fim -->; o resto do arquivo (escrito pelo pesquisador)
é preservado. A lista "Pendências para o pesquisador" diz o que um script não consegue obter (leitura de texto,
consenso, pares, eventos): o pesquisador (LLM) faz só isso, em vez de refazer a coleta inteira.

O que o script cobre hoje:
    macro   Selic, IPCA, dólar, CDI acumulado, Focus (BCB)
    ações   cotação e variações 1s/12m/5a (B3 COTAHIST), receita/lucro/caixa/dívida/FCO (CVM ITR/DFP),
            fatos relevantes de 12 meses (CVM IPE), indicadores de mercado (Fundamentus, agregador)
"""

import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coleta import cotacoes, cvm, fundamentus, macro  # noqa: E402
from coleta.comum import SESSAO, Dados, hoje_iso  # noqa: E402
from estado import ler_ativos  # noqa: E402

ALIAS = {}  # papel alternativo -> ativo principal (preenchido em main)

INI, FIM = "<!-- auto:inicio -->", "<!-- auto:fim -->"
PENDENCIAS_ACAO = [
    "Resultado do último trimestre no release do RI: EBITDA, margens, itens não recorrentes e indicadores operacionais do setor (2–3)",
    "Proventos dos últimos 12 meses (valores por ação e datas) e payout, na fonte da companhia",
    "3 a 5 pares do setor e seus indicadores (P/L, P/VP, DY, ROE, margem, dívida/EBITDA) na mesma base",
    "Variação do índice do setor (IEE, IFNC, IMAT, UTIL, ICON...) e do Ibovespa nas mesmas janelas",
    "Formulário de Referência: controle, governança (conselheiros independentes, tag along), partes relacionadas, riscos",
    "Dívida líquida/EBITDA e cobertura de juros na base da companhia e na base dos pares (mostrar a base)",
    "Consenso de analistas, se público (quem, quando, onde)",
    "Eventos dos últimos 12 meses que a lista de fatos relevantes não explica, com fonte lida",
]


def escrever(caminho, frontmatter, bloco_auto, pendencias):
    pend = "\n".join(f"- [ ] {p}" for p in pendencias) or "- nenhuma"
    marca = f"<!-- pendencias: {len(pendencias) or 'nenhuma'} -->" if pendencias else "<!-- pendencias: nenhuma -->"
    novo = f"{INI}\n{bloco_auto}\n{FIM}"
    if caminho.is_file():
        t = caminho.read_text(encoding="utf-8")
        if INI in t and FIM in t:
            t = re.sub(re.escape(INI) + r".*?" + re.escape(FIM), lambda m: novo, t, flags=re.S)
            caminho.write_text(t, encoding="utf-8")
            return "atualizado (bloco automático)"
        t = t.rstrip() + "\n\n" + novo + "\n"
        caminho.write_text(t, encoding="utf-8")
        return "bloco automático acrescentado ao arquivo existente"
    corpo = (f"---\n{frontmatter}\n---\n\n# Dados coletados — {caminho.stem}\n\n{novo}\n\n"
             f"## Pendências para o pesquisador\n\n{marca}\n{pend}\n\n## Lacunas e divergências\n\n(preencher)\n")
    caminho.write_text(corpo, encoding="utf-8")
    return "criado"


def bloco(d):
    partes = ["## Dados coletados por script", "", d.tabela()]
    if d.avisos:
        partes += ["", "### Avisos do coletor", ""] + [f"- {a}" for a in d.avisos]
    return "\n".join(partes)


def coletar_macro():
    d = macro.coletar()
    fm = f"ativo: macro\nclasse: macro\npesquisador: scripts/coletar.py\ncoletado_em: {hoje_iso()}"
    r = escrever(SESSAO / "dados" / "macro.md", fm, bloco(d), d.pendencias)
    print(f"macro: {r} ({len(d.linhas)} dados, {len(d.pendencias)} pendências)")


def coletar_ativo(a):
    d = Dados(a, "acao")
    cotacoes.coletar(a, d)
    for alt, principal in ALIAS.items():
        if principal == a:
            cotacoes.coletar(alt, d, sufixo=f" ({alt})")
    cnpj, nome = cvm.cnpj_do_ticker(a)
    if cnpj:
        d.add("Empresa (CVM)", f"{nome} — CNPJ {cnpj}", "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/FCA/DADOS/", hoje_iso(), "cadastro FCA")
        cvm.demonstracoes(cnpj, d)
        cvm.fatos_relevantes(cnpj, d)
    else:
        d.aviso("CNPJ não encontrado pelo ticker no FCA da CVM: demonstrações e fatos relevantes ficam para o pesquisador.")
        d.pendente("Demonstrações e fatos relevantes (CNPJ não encontrado pelo script)")
    fundamentus.coletar(a, d)
    fm = f"ativo: {a}\nclasse: acao\npesquisador: scripts/coletar.py\ncoletado_em: {hoje_iso()}"
    r = escrever(SESSAO / "dados" / f"{a}.md", fm, bloco(d), PENDENCIAS_ACAO + d.pendencias)
    print(f"{a}: {r} ({len(d.linhas)} dados; avisos: {len(d.avisos)})")


def main(argv):
    (SESSAO / "dados").mkdir(parents=True, exist_ok=True)
    if "--macro" in argv or "--tudo" in argv:
        coletar_macro()
    alvos = []
    if "--ativos" in argv:
        alvos = [x.strip().upper() for x in argv[argv.index("--ativos") + 1].split(",") if x.strip()]
    elif "--tudo" in argv:
        alvos = ler_ativos()[0]
    ativos_br, alias, _ = ler_ativos()
    ALIAS.update(alias)
    if alvos:
        cotacoes.preparar(alvos + [x for x in alias if alias[x] in alvos])
    for a in alvos:
        try:
            coletar_ativo(a)
        except Exception as e:  # noqa: BLE001
            print(f"{a}: ERRO {e}")
    if not ("--macro" in argv or "--tudo" in argv or alvos):
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
