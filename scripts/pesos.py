#!/usr/bin/env python3
"""Calcula os pesos da carteira (quantidade x cotação) sem LLM. Grava session/analise/_pesos.md.

Uso:  python scripts/pesos.py

Lê as quantidades de session/briefing.md e a última cotação de session/dados/<ATIVO>.md (linha
"Cotação (fechamento oficial B3)", gravada por scripts/coletar.py). Papéis alternativos da mesma empresa
(ex.: KLBN4) usam a linha "Cotação ... (KLBN4)". As quantidades e os pesos ficam só em session/ (privacidade).
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estado import SESSAO, slug_ativo  # noqa: E402


def num(s):
    return float(s.replace(".", "").replace(",", "."))


def brl(v):
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def br_pct(v):
    return f"{v:.1f}".replace(".", ",") + "%"


def papeis():
    t = (SESSAO / "briefing.md").read_text(encoding="utf-8")
    out = []
    sec = False
    for l in t.splitlines():
        if l.startswith("## Ativos"):
            sec = True
        elif sec and l.startswith("## "):
            break
        elif sec and l.startswith("|") and not l.startswith("| ---") and not l.startswith("| Ativo"):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            q = re.sub(r"[^\d,.]", "", c[2]) if len(c) > 2 else ""
            m = re.search(r"mesma empresa que ([A-Za-z0-9]+)", " ".join(c[4:]))
            out.append((slug_ativo(c[0]), c[1], num(q) if q else None, m.group(1).upper() if m else None))
    return out


def preco(principal, papel):
    """Última cotação de fechamento do papel no arquivo de dados (formato do script ou de pesquisador)."""
    f = SESSAO / "dados" / f"{principal}.md"
    if not f.is_file():
        return None, None
    for linha in f.read_text(encoding="utf-8").splitlines():
        if not linha.startswith("|"):
            continue
        c = [x.strip() for x in linha.strip().strip("|").split("|")]
        if len(c) < 4 or not c[0].lower().startswith("cotação") or "fechamento" not in c[0].lower():
            continue
        tickers = re.findall(r"\b[A-Z]{4}\d{1,2}\b", c[0])
        if tickers and papel not in tickers:
            continue
        m = re.search(r"R\$\s*([\d.]+,\d+)", c[1])
        if m:
            return num(m.group(1)), c[3]
    return None, None


def setor(principal):
    f = SESSAO / "dados" / f"{principal}.md"
    m = re.search(r"\| Fundamentus: Setor \| ([^|]+) \|", f.read_text(encoding="utf-8")) if f.is_file() else None
    return m.group(1).strip() if m else "—"


def main():
    linhas, faltam = [], []
    for papel, classe, q, alvo in papeis():
        principal = alvo or papel
        if alvo is None:
            principal = papel
        # papel que cita outro como "mesma empresa" e vem depois usa o arquivo do principal
        arq_principal = principal if (SESSAO / "dados" / f"{principal}.md").is_file() else papel
        p, ref = preco(arq_principal, papel)
        if q is None or p is None:
            faltam.append(papel)
            continue
        linhas.append((papel, arq_principal, q, p, ref, q * p))
    total = sum(l[5] for l in linhas)
    out = ["# Pesos da carteira (calculado por scripts/pesos.py; não versionar)", "",
           "| Papel | Quantidade | Cotação (R$) | Data | Valor (R$) | Peso |", "| --- | --- | --- | --- | --- | --- |"]
    for papel, _, q, p, ref, v in sorted(linhas, key=lambda x: -x[5]):
        out.append(f"| {papel} | {q:g} | {brl(p)} | {ref} | {brl(v)} | {br_pct(v / total * 100)} |")
    out += ["", f"Total: R$ {brl(total)}", ""]
    por_setor = {}
    for papel, principal, q, p, ref, v in linhas:
        por_setor[setor(principal)] = por_setor.get(setor(principal), 0) + v
    if set(por_setor) != {"—"}:
        out += ["## Por setor (Fundamentus)", "", "| Setor | Peso |", "| --- | --- |"]
        for s, v in sorted(por_setor.items(), key=lambda x: -x[1]):
            out.append(f"| {s} | {br_pct(v / total * 100)} |")
    if faltam:
        out += ["", "Sem peso (faltam quantidade ou cotação): " + ", ".join(faltam)]
    (SESSAO / "analise").mkdir(exist_ok=True)
    (SESSAO / "analise" / "_pesos.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[:4 + len(linhas)]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
