"""Macro: Selic, IPCA, dólar, CDI acumulado e Boletim Focus (BCB), tudo por API oficial."""

from datetime import date, datetime, timedelta

from .comum import Dados, br, d_br, json_url, pct

SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{n}/dados?formato=json&dataInicial={i}&dataFinal={f}"
OLINDA = ("https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/ExpectativasMercadoAnuais"
          "?$filter=Indicador%20eq%20'{ind}'%20and%20DataReferencia%20eq%20'{ano}'%20and%20baseCalculo%20eq%200"
          "&$orderby=Data%20desc&$top=1&$format=json")


def serie(n, inicio, fim=None):
    fim = fim or date.today()
    url = SGS.format(n=n, i=inicio.strftime("%d/%m/%Y"), f=fim.strftime("%d/%m/%Y"))
    linhas = json_url(url)
    pts = [(datetime.strptime(x["data"], "%d/%m/%Y").date(), float(x["valor"])) for x in linhas]
    return url, [p for p in pts if p[0] <= date.today()]  # a série 432 traz datas futuras de reuniões do Copom


def acumulado(pts, dias):
    """Produto (1 + taxa diária/100) nos últimos `dias` corridos. Retorna (%, n pregões, data inicial, data final)."""
    fim = pts[-1][0]
    corte = fim - timedelta(days=dias)
    janela = [v for d, v in pts if d > corte]
    prod = 1.0
    for v in janela:
        prod *= 1 + v / 100
    return (prod - 1) * 100, len(janela), janela and [d for d, _ in pts if d > corte][0], fim


def coletar():
    d = Dados("macro", "macro")
    hoje = date.today()
    url, pts = serie(432, hoje - timedelta(days=60))
    d.add("Selic meta (% a.a.)", br(pts[-1][1]), url, d_br(pts[-1][0]), "série SGS 432; datas futuras da série descartadas")
    url, pts = serie(13522, hoje - timedelta(days=120))
    d.add("IPCA acumulado em 12 meses (%)", br(pts[-1][1]), url, pts[-1][0].strftime("%m/%Y"), "SGS 13522 (IBGE)")
    url, pts = serie(1, hoje - timedelta(days=20))
    d.add("Dólar comercial, venda (R$)", br(pts[-1][1], 4), url, d_br(pts[-1][0]), "SGS 1 (PTAX de fechamento)")
    url12, pts = serie(12, hoje - timedelta(days=5 * 366 + 10))
    for nome, dias in (("12 meses", 365), ("5 anos", 5 * 365)):
        v, n, ini, fim = acumulado(pts, dias)
        d.add(f"CDI acumulado em {nome}", pct(v), url12, f"{d_br(ini)} a {d_br(fim)}",
              f"conta: produto de (1+taxa diária) em {n} pregões; SGS 12")
    for ind, rot in (("Selic", "Selic"), ("IPCA", "IPCA"), ("PIB Total", "PIB"), ("Câmbio", "Câmbio")):
        for ano in (hoje.year, hoje.year + 1):
            try:
                u = OLINDA.format(ind=ind.replace(" ", "%20"), ano=ano)
                r = json_url(u)["value"]
                if r:
                    d.add(f"Focus: {rot} esperada para {ano} (mediana)", br(r[0]["Mediana"]), u, r[0]["Data"], "Boletim Focus, base de cálculo: últimos 30 dias")
            except Exception as e:  # noqa: BLE001
                d.aviso(f"Focus {rot} {ano}: {e}")
    for item in ("Ibovespa e IFIX em 1 semana, 12 meses e 5 anos (fonte: B3, agregador datado)",
                 "Comunicado e data do Copom (leitura do texto)",
                 "Curva de juros (ANBIMA ETTJ, vértices 1, 3 e 10 anos)",
                 "Fatos recentes do mercado nas últimas 3 semanas, com fonte lida"):
        d.pendente(item)
    return d
