#!/usr/bin/env python3
"""Plano de tarefas da sessão (estilo spec-kit: especificar -> planejar -> tarefas -> implementar), sem LLM.

Uso:
    python scripts/tarefas.py                       # regenera session/TASKS.md e imprime as próximas tarefas
    python scripts/tarefas.py --proximas            # só as próximas tarefas (até 3 em paralelo)
    python scripts/tarefas.py --prompt analisar TAEE3   # imprime o prompt pronto da tarefa, para colar no subagente
    python scripts/tarefas.py --prompt macro            # tarefas sem ativo: macro, carteira, revisar-carteira, corrigir-carteira

Verbos de --prompt: coletar, aprofundar, analisar, atualizar, corrigir, revisar (por ativo); macro, carteira, revisar-carteira,
corrigir-carteira (globais). Os modelos ficam em templates/tarefas/ e já trazem as lições das reprovações anteriores.

O plano é DERIVADO dos arquivos de session/ (como o STATE.md), então nunca desatualiza. A unidade de trabalho é UM ativo
em UMA etapa, e cada ativo tem a sua própria revisão e o seu próprio limite de ciclos: um ativo aprovado fica travado
(session/revisoes/<ATIVO>.md com `veredito: APROVADO`) e não volta a ser revisado, a menos que sua parte seja editada.
"""

import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import estado as E  # noqa: E402

RAIZ = E.RAIZ
LIMITE_CICLOS = 3
PARALELO = 3


def S():
    return E.SESSAO


def mt(p):
    return p.stat().st_mtime if p.is_file() else 0


def extras(chave):
    """Ciclos extras autorizados pelo usuário em session/revisoes/_excecoes.md (linhas 'TODOS: 1' ou 'PETR4: 1')."""
    f = S() / "revisoes" / "_excecoes.md"
    if not f.is_file():
        return 0
    total = 0
    for l in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_-]+)\s*:\s*(\d+)", l)
        if m and m.group(1).upper() in ("TODOS", chave.upper()):
            total += int(m.group(2))
    return total


def revisao(chave, parte):
    """Estado do par parte/revisão: aprovado | revisar | corrigir | limite (com o ciclo seguinte)."""
    rev = S() / "revisoes" / f"{chave}.md"
    if not rev.is_file():
        return "revisar", 1
    fm = E.frontmatter(rev.read_text(encoding="utf-8"))
    try:
        ciclo = int(fm.get("ciclo", "1"))
    except ValueError:
        ciclo = 1
    if fm.get("veredito", "").upper() == "APROVADO":
        return ("aprovado", ciclo) if mt(parte) <= mt(rev) else ("revisar", ciclo + 1)
    if mt(parte) <= mt(rev):  # reprovado e ainda não corrigido
        if ciclo + 1 > LIMITE_CICLOS + extras(chave):
            return "limite", ciclo
        return "corrigir", ciclo + 1
    if ciclo + 1 > LIMITE_CICLOS + extras(chave):
        return "limite", ciclo
    return "revisar", ciclo + 1


def tem_perguntas(a):
    f = S() / "analise" / f"{a}.md"
    if not f.is_file():
        return False
    linhas = f.read_text(encoding="utf-8").splitlines()
    for i, l in enumerate(linhas):
        if re.match(r"^#+\s.*Perguntas em aberto", l):
            for x in linhas[i + 1:i + 14]:
                if re.match(r"^#+\s", x):
                    break
                if re.match(r"^\s*(?:[-*]|\d+[.)])\s+\S", x) and "nenhuma" not in x.lower():
                    return True
    return False


def situacao_ativo(a):
    r = E.estado_ativo(a)
    parte = S() / "partes" / f"{a}.md"
    if r["dados"] == "pendente":
        return {"acao": "coletar", "ciclo": 1, "detalhe": "script", "estado": r["estado"]}
    if r["dados"] == "parcial":
        return {"acao": "coletar", "ciclo": 1, "detalhe": "pendências", "estado": r["estado"]}
    if r["parte"] in ("pendente", "incompleta"):
        return {"acao": "analisar", "ciclo": 1, "detalhe": "", "estado": r["estado"]}
    if r["parte"] == "desatualizada":
        return {"acao": "atualizar", "ciclo": 1, "detalhe": "dados mudaram", "estado": r["estado"]}
    dados = (S() / "dados" / f"{a}.md").read_text(encoding="utf-8")
    if not (S() / "revisoes" / f"{a}.md").is_file() and "Coleta pontual" not in dados and tem_perguntas(a):
        return {"acao": "aprofundar", "ciclo": 1, "detalhe": "perguntas em aberto", "estado": r["estado"]}
    acao, ciclo = revisao(a, parte)
    return {"acao": acao, "ciclo": ciclo, "detalhe": "", "estado": r["estado"]}


def situacao_carteira(ativos):
    pronto = all(situacao_ativo(a)["acao"] in ("revisar", "corrigir", "aprovado", "limite") for a in ativos)
    if not pronto:
        return {"acao": "aguardar", "ciclo": 1, "detalhe": "ativos ainda sem análise"}
    quantidades = "Quantidade" in (S() / "briefing.md").read_text(encoding="utf-8")
    if quantidades and not (S() / "analise" / "_pesos.md").is_file():
        return {"acao": "pesos", "ciclo": 1, "detalhe": "script"}
    parte = S() / "partes" / "_carteira.md"
    if not parte.is_file():
        return {"acao": "carteira", "ciclo": 1, "detalhe": ""}
    acao, ciclo = revisao("_carteira", parte)
    return {"acao": {"revisar": "revisar-carteira", "corrigir": "corrigir-carteira"}.get(acao, acao), "ciclo": ciclo, "detalhe": ""}


def macro_pendente():
    f = S() / "dados" / "macro.md"
    if not f.is_file():
        return "script"
    t = f.read_text(encoding="utf-8")
    return "pendências" if ("<!-- pendencias:" in t and "pendencias: nenhuma" not in t) else None


def plano():
    ativos, alias, _ = E.ler_ativos()
    tarefas, linhas = [], []
    m = macro_pendente()
    if m:
        tarefas.append({"fase": 1, "id": "macro", "verbo": "macro", "alvo": "", "txt": f"macro ({m})", "cmd": "python scripts/coletar.py --macro" if m == "script" else "python scripts/tarefas.py --prompt macro"})
    for a in ativos:
        s = situacao_ativo(a)
        linhas.append((a, s))
        ac = s["acao"]
        if ac == "coletar":
            cmd = f"python scripts/coletar.py --ativos {a}" if s["detalhe"] == "script" else f"python scripts/tarefas.py --prompt coletar {a}"
            tarefas.append({"fase": 1, "id": f"coletar:{a}", "verbo": "coletar", "alvo": a, "txt": f"coletar {a} ({s['detalhe']})", "cmd": cmd})
        elif ac in ("analisar", "atualizar", "aprofundar"):
            tarefas.append({"fase": 2, "id": f"{ac}:{a}", "verbo": ac, "alvo": a, "txt": f"{ac} {a}", "cmd": f"python scripts/tarefas.py --prompt {ac} {a}"})
        elif ac in ("revisar", "corrigir"):
            tarefas.append({"fase": 3, "id": f"{ac}:{a}:c{s['ciclo']}", "verbo": ac, "alvo": a, "txt": f"{ac} {a} (ciclo {s['ciclo']})", "cmd": f"python scripts/tarefas.py --prompt {ac} {a}"})
    c = situacao_carteira(ativos)
    linhas_c = c
    if c["acao"] == "pesos":
        tarefas.append({"fase": 4, "id": "pesos", "verbo": "pesos", "alvo": "", "txt": "pesos da carteira", "cmd": "python scripts/pesos.py"})
    elif c["acao"] in ("carteira", "revisar-carteira", "corrigir-carteira"):
        tarefas.append({"fase": 4, "id": c["acao"], "verbo": c["acao"], "alvo": "", "txt": f"{c['acao']} (ciclo {c['ciclo']})" if "-" in c["acao"] else "carteira e cenário",
                        "cmd": f"python scripts/tarefas.py --prompt {c['acao']}"})
    todos_ok = bool(ativos) and all(s["acao"] == "aprovado" for _, s in linhas) and c["acao"] == "aprovado"
    limites = [a for a, s in linhas if s["acao"] == "limite"] + (["carteira"] if c["acao"] == "limite" else [])
    entregue = any(p for p in S().glob("relatorio-*.html") if "-parcial" not in p.name)
    if todos_ok and not entregue:
        tarefas.append({"fase": 5, "id": "entregar", "verbo": "entregar", "alvo": "", "txt": "montar e entregar", "cmd": "python scripts/montar_relatorio.py --final"})
    return {"ativos": ativos, "alias": alias, "linhas": linhas, "carteira": c, "tarefas": tarefas, "limites": limites, "ok": todos_ok and entregue}


def proximas(n=PARALELO):
    p = plano()
    if p["limites"]:
        return [f"limite de ciclos atingido em {', '.join(p['limites'])}: peça autorização ao usuário (session/revisoes/_excecoes.md) ou entregue só o aprovado (montar_relatorio.py --final --so ...)"] + \
               [f"{t['txt']}: {t['cmd']}" for t in p["tarefas"][:n]]
    if p["ok"]:
        return ["sessão concluída"]
    if not p["tarefas"]:
        return ["nada pendente (aguarde tarefas em andamento)"]
    menor = min(t["fase"] for t in p["tarefas"])
    # tarefas de ativos diferentes são independentes: a fase mais adiantada vai primeiro, mas o lote é de até N em paralelo
    ordem = sorted(p["tarefas"], key=lambda t: (t["fase"] != menor, t["fase"]))
    return [f"{t['txt']}: {t['cmd']}" for t in ordem[:n]]


def escrever():
    p = plano()
    briefing = E.frontmatter((S() / "briefing.md").read_text(encoding="utf-8")) if (S() / "briefing.md").is_file() else {}
    out = ["# Tarefas da sessão", "",
           f"> Gerado por `python scripts/tarefas.py` em {datetime.now().strftime('%Y-%m-%d %H:%M')}, derivado dos arquivos. Não edite à mão.", "",
           f"- Ritmo: `{briefing.get('ritmo', 'contínuo')}` · formato `{briefing.get('formato', '?')}` · limite de {LIMITE_CICLOS} ciclos de revisão por ativo", "",
           "## Próximas tarefas (até 3 em paralelo, um ativo por subagente)", ""]
    out += [f"{i}. {x}" for i, x in enumerate(proximas(), 1)]
    out += ["", "## Por ativo", "", "| Ativo | Etapa atual | Ciclo | Situação | Próxima tarefa |", "| --- | --- | --- | --- | --- |"]
    prox = {t["alvo"]: t for t in p["tarefas"] if t["alvo"]}
    for a, s in p["linhas"]:
        t = prox.get(a)
        out.append(f"| {a} | {s['acao']}{' (' + s['detalhe'] + ')' if s['detalhe'] else ''} | {s['ciclo']} | {s['estado']} | {t['cmd'] if t else '—'} |")
    c = p["carteira"]
    out += ["", "## Carteira e entrega", "",
            f"- Carteira e cenário: {c['acao']}{' (' + c['detalhe'] + ')' if c['detalhe'] else ''}",
            f"- Entrega: {'concluída' if p['ok'] else 'pendente'}", "",
            "## Checkpoints", "",
            "Ao fim de cada tarefa, a parte do relatório do ativo já está gravada em `session/partes/`. Esse é o ponto de corte:",
            "rode `python scripts/estado.py`, e então compacte o contexto (`/compact` no Claude Code) ou abra uma nova sessão e diga \"continuar\".",
            "Nada se perde: o plano acima é derivado dos arquivos.", ""]
    (S() / "TASKS.md").write_text("\n".join(out), encoding="utf-8")
    return p


def prompt(verbo, alvo=None):
    modelos = {"aprofundar": "aprofundar", "coletar": "coletar-pendencias", "macro": "coletar-pendencias", "analisar": "analisar-ativo", "atualizar": "analisar-ativo",
               "corrigir": "corrigir-ativo", "revisar": "revisar-ativo", "carteira": "carteira", "revisar-carteira": "revisar-carteira",
               "corrigir-carteira": "corrigir-carteira"}
    if verbo not in modelos:
        sys.exit(f"verbo desconhecido: {verbo}. Use: {', '.join(modelos)}")
    texto = (RAIZ / "templates" / "tarefas" / f"{modelos[verbo]}.md").read_text(encoding="utf-8")
    texto = re.sub(r"<!--.*?-->\n?", "", texto, flags=re.S)
    if "@@LICOES@@" in texto:
        licoes = (RAIZ / "templates" / "tarefas" / "licoes.md").read_text(encoding="utf-8")
        texto = texto.replace("@@LICOES@@", re.sub(r"<!--.*?-->\n?", "", licoes, flags=re.S).strip())
    if verbo in ("macro",):
        alvo, agente = "macro", "agents/pesquisador-macro.md"
    else:
        agente = "agents/pesquisador-acoes.md"
    if verbo in ("coletar", "aprofundar", "analisar", "atualizar", "corrigir", "revisar") and not alvo:
        sys.exit(f"--prompt {verbo} precisa do ativo (ex.: --prompt {verbo} TAEE3)")
    chave = alvo if alvo else "_carteira"
    if verbo in ("revisar", "corrigir", "carteira", "revisar-carteira", "corrigir-carteira", "atualizar", "analisar"):
        parte = S() / "partes" / f"{chave}.md"
        acao, ciclo = revisao(chave, parte) if (S() / "revisoes" / f"{chave}.md").is_file() else ("revisar", 1)
    else:
        ciclo = 1
    if verbo in ("revisar", "corrigir", "revisar-carteira", "corrigir-carteira") and (S() / "revisoes" / f"{chave}.md").is_file() and acao == "limite":
        ciclo += 1  # ciclo extra autorizado
    ciclo = ciclo if verbo in ("revisar", "corrigir", "revisar-carteira", "corrigir-carteira") else 1
    nota = "ATUALIZAÇÃO: os dados do ativo mudaram depois da parte (seção 'Coleta pontual'); atualize a parte, sem refazer o que não mudou." if verbo == "atualizar" else ""
    for k, v in {"{ATIVO}": alvo or "", "{CICLO}": str(ciclo), "{AGENTE}": agente, "{NOTA}": nota}.items():
        texto = texto.replace(k, v)
    return texto.strip()


def main(argv):
    if "--prompt" in argv:
        i = argv.index("--prompt")
        print(prompt(argv[i + 1], argv[i + 2] if len(argv) > i + 2 else None))
        return 0
    if not (E.SESSAO / "briefing.md").is_file():
        print("session/briefing.md ausente: comece pela entrevista (skills/grill-me).")
        return 1
    if "--proximas" in argv:
        print("\n".join("- " + x for x in proximas()))
        return 0
    escrever()
    print("TASKS.md atualizado. Próximas tarefas:")
    print("\n".join("- " + x for x in proximas()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
