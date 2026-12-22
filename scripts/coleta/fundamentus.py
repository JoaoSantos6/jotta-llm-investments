"""Indicadores de mercado do Fundamentus (agregador, nível 2): P/L, P/VP, DY, ROE, margens, dívida/EBITDA etc."""

import html
import re

from .comum import Dados, baixar

URL = "https://www.fundamentus.com.br/detalhes.php?papel={t}"
CAMPOS = ("Valor de mercado", "Nro. Ações", "P/L", "P/VP", "Div. Yield", "ROE", "ROIC", "Marg. Líquida", "Marg. EBIT",
          "EV / EBITDA", "Dív. Líq. / EBITDA", "Dív. Bruta / Patrim.", "Liquidez Corr.",
          "Vol $ méd (2m)", "LPA", "VPA", "Patrim. Líq", "Dív. Líquida", "Dív. Bruta", "Receita Líquida", "Lucro Líquido",
          "Setor", "Subsetor", "Data últ cot")


def coletar(ativo, d):
    url = URL.format(t=ativo)
    try:
        pagina = baixar(url, max_idade_h=12, nome=f"fundamentus_{ativo}.html").read_text(encoding="latin-1")
    except RuntimeError as e:
        d.aviso(str(e))
        return d
    if "Nenhum papel encontrado" in pagina:
        d.aviso(f"{ativo}: Fundamentus não encontrou o papel (confira o ticker).")
        return d
    pares = re.findall(r'<span class="txt">\??\s*([^<]+?)\s*</span>\s*</td>\s*<td[^>]*>\s*<span class="(?:txt|oscil)">(?:<font[^>]*>)?\s*(?:<a[^>]*>)?([^<]*)', pagina, re.S)
    mapa = {}
    for k, v in pares:
        k = html.unescape(k).strip().lstrip("?").strip()
        v = html.unescape(v).strip()
        mapa.setdefault(k, v)
    ref = mapa.get("Data últ cot", "—")
    for c in CAMPOS:
        if c in mapa and mapa[c]:
            d.add(f"Fundamentus: {c}", mapa[c], url, ref, "agregador; conferir contra a fonte primária quando mudar a conclusão")
    if len(mapa) < 10:
        d.aviso("Fundamentus: página lida, mas poucos campos reconhecidos (layout pode ter mudado).")
    return d
