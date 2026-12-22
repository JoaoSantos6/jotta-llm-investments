"""Dados abertos da CVM: ticker -> CNPJ, fatos relevantes (IPE) e linhas-chave das demonstrações (ITR/DFP)."""

import csv
import io
import zipfile
from collections import defaultdict
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

from .comum import Dados, baixar, br, d_br

BASE = "https://dados.cvm.gov.br/dados/CIA_ABERTA"
FCA = BASE + "/DOC/FCA/DADOS/fca_cia_aberta_{ano}.zip"
IPE = BASE + "/DOC/IPE/DADOS/ipe_cia_aberta_{ano}.zip"
CAD = BASE + "/CAD/DADOS/cad_cia_aberta.csv"
DOC = BASE + "/DOC/{tipo}/DADOS/{tipo_min}_cia_aberta_{ano}.zip"


def _csv_do_zip(arq, contem):
    with zipfile.ZipFile(arq) as z:
        for nome in z.namelist():
            if contem in nome:
                with z.open(nome) as f:
                    yield from csv.DictReader(io.TextIOWrapper(f, encoding="latin-1"), delimiter=";")
                return


@lru_cache(maxsize=None)
def _agrupado(arq, contem, campo_cnpj, so_ultimo=False, categoria=None):
    """Lê o CSV uma vez por processo e agrupa por CNPJ (evita reler arquivos grandes a cada ativo)."""
    out = defaultdict(list)
    for r in _csv_do_zip(Path(arq), contem):
        if so_ultimo and not r.get("ORDEM_EXERC", "").startswith("ÚLTIMO"):
            continue
        if categoria and r.get("Categoria") != categoria:
            continue
        out[r[campo_cnpj]].append(r)
    return out


@lru_cache(maxsize=None)
def _fca(ano):
    arq = baixar(FCA.format(ano=ano), max_idade_h=72, nome=f"fca_{ano}.zip")
    return list(_csv_do_zip(arq, "valor_mobiliario"))


def cnpj_do_ticker(ticker):
    """Acha o CNPJ pelo código de negociação no FCA (valores mobiliários). Retorna (cnpj, nome)."""
    for ano in (date.today().year, date.today().year - 1):
        try:
            linhas = _fca(ano)
        except RuntimeError:
            continue
        for r in linhas:
            if ticker in [x.strip() for x in (r.get("Codigo_Negociacao") or "").replace(",", " ").split()]:
                return r["CNPJ_Companhia"], r.get("Nome_Empresarial") or r.get("Nome_Companhia") or ""
    return None, ""


def fatos_relevantes(cnpj, d, meses=12):
    corte = date.today() - timedelta(days=30 * meses)
    achados = []
    for ano in sorted({date.today().year, corte.year}):
        try:
            arq = baixar(IPE.format(ano=ano), max_idade_h=20, nome=f"ipe_{ano}.zip")
        except RuntimeError as e:
            d.aviso(str(e))
            continue
        for r in _agrupado(str(arq), "ipe_cia_aberta", "CNPJ_Companhia", categoria="Fato Relevante").get(cnpj, []):
            dt = date.fromisoformat(r["Data_Entrega"][:10])
            if dt >= corte:
                achados.append((dt, r["Assunto"].strip() or r["Especie"], r["Link_Download"], r["Protocolo_Entrega"]))
    for dt, assunto, link, prot in sorted(set(achados), reverse=True):
        d.add(f"Fato relevante {d_br(dt)}", assunto[:160] or "(sem assunto)", link, d_br(dt), f"protocolo {prot}")
    if not achados:
        d.add("Fatos relevantes (12 meses)", "nenhum no IPE", IPE.format(ano=date.today().year), "—", "")


def _ultimo_periodo(arq, demo, cnpj):
    """Linhas (CD_CONTA, DS_CONTA, VL_CONTA, DT_FIM_EXERC) do período mais recente da empresa, exercício atual, consolidado."""
    linhas = _agrupado(str(arq), demo, "CNPJ_CIA", so_ultimo=True).get(cnpj, [])
    if not linhas:
        return None, []
    fim = max(r["DT_FIM_EXERC"] for r in linhas)
    versao = max(int(r["VERSAO"]) for r in linhas if r["DT_FIM_EXERC"] == fim)
    return fim, [r for r in linhas if r["DT_FIM_EXERC"] == fim and int(r["VERSAO"]) == versao]


def demonstracoes(cnpj, d):
    """Receita, lucro, caixa, dívida e fluxo de caixa operacional do último ITR/DFP (consolidado). Valores em R$ milhões."""
    for tipo in ("ITR", "DFP"):
        for ano in (date.today().year, date.today().year - 1):
            try:
                arq = baixar(DOC.format(tipo=tipo, tipo_min=tipo.lower(), ano=ano), max_idade_h=24, nome=f"{tipo.lower()}_{ano}.zip")
            except RuntimeError:
                continue
            fim, dre = _ultimo_periodo(arq, f"{tipo.lower()}_cia_aberta_DRE_con", cnpj)
            if not dre:
                continue
            fonte = DOC.format(tipo=tipo, tipo_min=tipo.lower(), ano=ano)
            fator = {"MIL": 1e-3, "UNIDADE": 1e-6}.get(dre[0]["ESCALA_MOEDA"], 1)
            v = lambda lin, c: next((float(r["VL_CONTA"]) * fator for r in lin if r["CD_CONTA"] == c), None)  # noqa: E731
            nome = lambda lin, c: next((r["DS_CONTA"] for r in lin if r["CD_CONTA"] == c), "")  # noqa: E731
            _, bpa = _ultimo_periodo(arq, f"{tipo.lower()}_cia_aberta_BPA_con", cnpj)
            _, bpp = _ultimo_periodo(arq, f"{tipo.lower()}_cia_aberta_BPP_con", cnpj)
            _, dfc = _ultimo_periodo(arq, f"{tipo.lower()}_cia_aberta_DFC_MI_con", cnpj)
            ref = f"{tipo} até {fim}"
            if "Intermediação Financeira" in nome(dre, "3.01") or "Prêmios" in nome(dre, "3.01"):
                d.aviso("Empresa financeira/seguradora: contas padrão não se aplicam; leia as demonstrações no release.")
            itens = [("Receita líquida (R$ mi, acumulado do exercício)", v(dre, "3.01")),
                     ("Lucro líquido consolidado (R$ mi, acumulado do exercício)", v(dre, "3.11")),
                     ("Caixa e equivalentes (R$ mi)", v(bpa, "1.01.01")),
                     ("Empréstimos e financiamentos, circulante (R$ mi)", v(bpp, "2.01.04")),
                     ("Empréstimos e financiamentos, não circulante (R$ mi)", v(bpp, "2.02.01")),
                     ("Patrimônio líquido (R$ mi)", v(bpp, "2.03")),
                     ("Fluxo de caixa das operações (R$ mi, acumulado do exercício)", v(dfc, "6.01"))]
            for rot, val in itens:
                d.add(rot, br(val, 1) if val is not None else "não encontrado", fonte, ref,
                      "dados abertos da CVM, demonstração consolidada" if val is not None else "conta padrão ausente")
            return
    d.pendente("Demonstrações (ITR/DFP) não encontradas nos dados abertos: ler o release do RI")
