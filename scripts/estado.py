#!/usr/bin/env python3
"""Gera session/STATE.md a partir dos arquivos da sessão (sem LLM, sem rede).

Uso:
    python scripts/estado.py            # regenera session/STATE.md e imprime o resumo
    python scripts/estado.py --proximo  # só a próxima ação, em uma linha por item

O estado é DERIVADO do que existe em session/ (dados, análises, partes, revisão, entrega),
então nunca desatualiza e sobrevive a limite de uso, troca de container ou queda de subagente.
A seção "Notas" do STATE.md é a única escrita à mão e é preservada.
"""

import re
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SESSAO = RAIZ / "session"
INI_NOTAS = "<!-- notas:início -->"
FIM_NOTAS = "<!-- notas:fim -->"


def slug_ativo(nome):
    nome = nome.strip()
    if nome.lower().startswith("tesouro"):
        return "TESOURO-" + re.sub(r"[^A-Z0-9]+", "-", nome.upper().replace("+", "")).replace("TESOURO-", "", 1).strip("-")
    return nome.upper()


def ler_ativos():
    """Lê a tabela de ativos do briefing. Papéis 'mesma empresa que X' viram alias de X."""
    briefing = SESSAO / "briefing.md"
    if not briefing.is_file():
        return [], {}, {}
    ativos, alias, classe = [], {}, {}
    secao = False
    for linha in briefing.read_text(encoding="utf-8").splitlines():
        if linha.startswith("## Ativos"):
            secao = True
            continue
        if secao and linha.startswith("## "):
            break
        if secao and linha.startswith("|") and not linha.startswith("| ---") and not linha.startswith("| Ativo"):
            c = [x.strip() for x in linha.strip().strip("|").split("|")]
            if len(c) < 2 or not c[0]:
                continue
            nome = slug_ativo(c[0])
            m = re.search(r"mesma empresa que ([A-Za-z0-9]+)", " ".join(c[4:]))
            # o papel que vem depois vira alias do que já está na lista (KLBN11 e KLBN4 se citam)
            if m and m.group(1).upper() in ativos:
                alias[nome] = m.group(1).upper()
                continue
            ativos.append(nome)
            classe[nome] = c[1].lower()
    return ativos, alias, classe


def frontmatter(texto):
    m = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
    campos = {}
    if m:
        for linha in m.group(1).splitlines():
            if ":" in linha:
                k, v = linha.split(":", 1)
                campos[k.strip()] = v.strip()
    return campos


def mtime(p):
    return p.stat().st_mtime if p.is_file() else 0


def estado_ativo(a):
    dados = SESSAO / "dados" / f"{a}.md"
    analise = SESSAO / "analise" / f"{a}.md"
    parte = SESSAO / "partes" / f"{a}.md"
    r = {"dados": "pendente", "pontual": "—", "analise": "pendente", "parte": "pendente", "estado": "—", "obs": ""}
    if dados.is_file() and dados.stat().st_size > 400:
        r["dados"] = "ok"
        t = dados.read_text(encoding="utf-8")
        if "Coleta pontual" in t:
            r["pontual"] = "ok"
        if "<!-- pendencias:" in t and "pendencias: nenhuma" not in t:
            r["dados"] = "parcial"
    if analise.is_file():
        r["analise"] = "ok"
    if parte.is_file():
        t = parte.read_text(encoding="utf-8")
        if all(s in t for s in ("## CARTAO", "## SAIBA_MAIS", "## FONTES")):
            r["parte"] = "ok"
            r["estado"] = frontmatter(t).get("estado", "—")
            if mtime(parte) < mtime(dados):
                r["parte"] = "desatualizada"
                r["obs"] = "dados mudaram depois da parte"
        else:
            r["parte"] = "incompleta"
    return r


def proxima_acao(linhas, globais):
    try:  # o plano de tarefas (scripts/tarefas.py) é a fonte das próximas ações, por ativo e etapa
        import tarefas
        return tarefas.proximas()
    except Exception:  # noqa: BLE001
        pass
    acoes = []
    sem_dados = [a for a, r in linhas if r["dados"] in ("pendente", "parcial")]
    if globais["macro"] != "ok":
        acoes.append("coletar macro: `python scripts/coletar.py --macro` e completar pendências")
    if sem_dados:
        acoes.append("coletar dados: " + ", ".join(sem_dados))
    sem_parte = [a for a, r in linhas if r["dados"] == "ok" and r["parte"] in ("pendente", "incompleta")]
    if sem_parte:
        acoes.append("analisar (1 subagente por ativo): " + ", ".join(sem_parte))
    desatual = [a for a, r in linhas if r["parte"] == "desatualizada"]
    if desatual:
        acoes.append("atualizar parte com a coleta pontual: " + ", ".join(desatual))
    if not acoes:
        if globais["carteira"] != "ok":
            acoes.append("montar carteira e cenário (session/partes/_carteira.md)")
        elif globais["veredito"] != "APROVADO":
            acoes.append("revisar: `python scripts/montar_relatorio.py` e depois o revisor independente"
                         + (f" (último veredito: {globais['veredito']}, ciclo {globais['ciclo']})" if globais["veredito"] != "—" else ""))
        elif globais["entrega"] == "pendente":
            acoes.append("entregar: `python scripts/montar_relatorio.py --final` e enviar só o(s) arquivo(s) + aviso legal")
        else:
            acoes.append("sessão concluída")
    return acoes


def main(argv):
    ativos, alias, classe = ler_ativos()
    if not ativos:
        print("session/briefing.md ausente ou sem ativos: comece pela entrevista (skills/grill-me).")
        return 1
    briefing = frontmatter((SESSAO / "briefing.md").read_text(encoding="utf-8"))
    linhas = [(a, estado_ativo(a)) for a in ativos]
    revisao = SESSAO / "revisao.md"
    fm = frontmatter(revisao.read_text(encoding="utf-8")) if revisao.is_file() else {}
    entregues = sorted(p.name for p in SESSAO.glob("relatorio-*.html")) + sorted(p.name for p in SESSAO.glob("relatorio-*.pdf"))
    globais = {
        "macro": "ok" if (SESSAO / "dados" / "macro.md").is_file() else "pendente",
        "carteira": "ok" if (SESSAO / "partes" / "_carteira.md").is_file() else "pendente",
        "relatorio": "ok" if (SESSAO / "relatorio.md").is_file() else "pendente",
        "veredito": fm.get("veredito", "—"),
        "ciclo": fm.get("ciclo", "—"),
        "entrega": "ok" if entregues else "pendente",
    }
    acoes = proxima_acao(linhas, globais)
    if "--proximo" in argv:
        print("\n".join("- " + a for a in acoes))
        return 0

    notas = ""
    destino = SESSAO / "STATE.md"
    if destino.is_file():
        t = destino.read_text(encoding="utf-8")
        if INI_NOTAS in t and FIM_NOTAS in t:
            notas = t.split(INI_NOTAS, 1)[1].split(FIM_NOTAS, 1)[0].strip()

    out = [
        "# Estado da sessão",
        "",
        f"> Gerado por `python scripts/estado.py` em {datetime.now().strftime('%Y-%m-%d %H:%M')}. Não edite fora de \"Notas\": o resto é derivado dos arquivos.",
        "",
        f"- Briefing: `{briefing.get('status', '?')}` · foco `{briefing.get('foco', '?')}` · formato `{briefing.get('formato', '?')}` · detalhe `{briefing.get('detalhe', '?')}`",
        "",
        "## Próxima ação",
        "",
        *[f"{i}. {a}" for i, a in enumerate(acoes, 1)],
        "",
        "## Ativos",
        "",
        "| Ativo | Dados | Coleta pontual | Análise | Parte do relatório | Situação | Obs. |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for a, r in linhas:
        extra = ", ".join(k for k, v in alias.items() if v == a)
        nome = a + (f" (+{extra})" if extra else "")
        out.append(f"| {nome} | {r['dados']} | {r['pontual']} | {r['analise']} | {r['parte']} | {r['estado']} | {r['obs']} |")
    out += [
        "",
        "## Etapas globais",
        "",
        f"- Macro: {globais['macro']}",
        f"- Carteira e cenário (`partes/_carteira.md`): {globais['carteira']}",
        f"- Relatório montado (`relatorio.md`): {globais['relatorio']}",
        f"- Revisão: veredito {globais['veredito']} (ciclo {globais['ciclo']})",
        f"- Entrega: {', '.join(entregues) if entregues else 'pendente'}",
        "",
        "## Como retomar",
        "",
        "1. Leia este arquivo (e só ele) para saber onde parou.",
        "2. Execute a \"Próxima ação\". Um subagente por ativo, com contexto mínimo: o caminho dos arquivos, não o conteúdo.",
        "3. Ao fim de cada passo, rode `python scripts/estado.py` de novo.",
        "",
        "## Notas",
        "",
        INI_NOTAS,
        notas or "(sem notas)",
        FIM_NOTAS,
        "",
    ]
    destino.write_text("\n".join(out), encoding="utf-8")
    try:
        import tarefas
        tarefas.escrever()
    except Exception:  # noqa: BLE001
        pass
    print(f"STATE.md atualizado ({len(ativos)} ativos). Próxima ação:")
    print("\n".join("- " + a for a in acoes))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
