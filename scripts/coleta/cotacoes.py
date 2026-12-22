"""Cotações oficiais da B3 (COTAHIST): preço atual e variações em 1 semana, 12 meses e 5 anos (só preço)."""

import zipfile
from datetime import date, timedelta

from .comum import Dados, baixar, br, d_br, pct

URL = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{ano}.ZIP"


_PRONTO = {}  # ano -> {ticker: série}, preenchido por preparar()


def preparar(tickers):
    """Lê cada arquivo anual UMA vez para todos os tickers (a leitura é o custo; o download fica em cache)."""
    hoje = date.today()
    for ano in sorted({hoje.year, (hoje - timedelta(days=366)).year, (hoje - timedelta(days=5 * 366)).year, (hoje - timedelta(days=12)).year}):
        try:
            _PRONTO[ano] = _ler(ano, list(tickers))
        except Exception:  # noqa: BLE001
            pass


def _ler(ano, tickers):
    """Retorna {ticker: {data: (fechamento, volume_financeiro, máxima, mínima)}} do lote padrão à vista."""
    arq = baixar(URL.format(ano=ano), max_idade_h=20, nome=f"COTAHIST_A{ano}.ZIP")
    out = {t: {} for t in tickers}
    with zipfile.ZipFile(arq) as z:
        nome = z.namelist()[0]
        with z.open(nome) as f:
            for bruto in f:
                l = bruto.decode("latin-1")
                if not l.startswith("01"):
                    continue
                cod = l[12:24].strip()
                if cod not in out or l[24:27] != "010" or l[10:12] != "02":  # à vista, lote padrão
                    continue
                dia = date(int(l[2:6]), int(l[6:8]), int(l[8:10]))
                preco = lambda a, b: int(l[a:b]) / 100  # noqa: E731
                out[cod][dia] = (preco(108, 121), int(l[170:188]) / 100, preco(69, 82), preco(82, 95))
    return out


def _no_dia_ou_antes(serie, alvo):
    dias = [d for d in serie if d <= alvo]
    return (max(dias), serie[max(dias)][0]) if dias else (None, None)


def coletar(ativo, d=None, sufixo=""):
    """`sufixo` identifica papéis alternativos da mesma empresa (ex.: ' (KLBN4)') nas linhas gravadas."""
    d = d or Dados(ativo, "acao")
    hoje = date.today()
    anos = sorted({hoje.year, (hoje - timedelta(days=366)).year, (hoje - timedelta(days=5 * 366)).year, (hoje - timedelta(days=12)).year})
    serie = {}
    for ano in anos:
        try:
            serie.update((_PRONTO.get(ano) or _ler(ano, [ativo])).get(ativo, {}))
        except Exception as e:  # noqa: BLE001
            d.aviso(f"COTAHIST {ano}: {e}")
    if not serie:
        d.aviso(f"{ativo}: sem cotações no COTAHIST")
        return d
    ultimo = max(serie)
    fecha = serie[ultimo][0]
    fonte = f"https://bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{ultimo.year}.ZIP"
    d.add(f"Cotação (fechamento oficial B3){sufixo}", f"R$ {br(fecha)}", fonte, d_br(ultimo), "último pregão disponível no arquivo")
    for nome, dias in (("1 semana", 7), ("12 meses", 365), ("5 anos", 5 * 365)):
        dia, ant = _no_dia_ou_antes(serie, ultimo - timedelta(days=dias))
        if ant:
            aviso = "só preço, sem ajuste de proventos, desdobramentos e bonificações"
            if dias >= 365 and (ultimo - dia).days > dias + 10:
                aviso += "; histórico mais curto que a janela"
            d.add(f"Variação do preço em {nome}{sufixo}", pct((fecha / ant - 1) * 100), fonte,
                  f"{d_br(dia)} a {d_br(ultimo)}", f"de R$ {br(ant)} para R$ {br(fecha)}; {aviso}")
        else:
            d.add(f"Variação do preço em {nome}{sufixo}", "não encontrado", fonte, "—", "ativo sem histórico nessa janela")
    ano = [x for x in serie if x > ultimo - timedelta(days=365)]
    if ano:
        d.add(f"Máxima e mínima de 12 meses (fechamento){sufixo}", f"R$ {br(max(serie[x][0] for x in ano))} / R$ {br(min(serie[x][0] for x in ano))}", fonte,
              f"{d_br(min(ano))} a {d_br(ultimo)}", "")
    tri = [x for x in serie if x > ultimo - timedelta(days=90)]
    if tri:
        d.add(f"Volume financeiro médio diário (3 meses){sufixo}", f"R$ {br(sum(serie[x][1] for x in tri) / len(tri), 0)}", fonte,
              f"{d_br(min(tri))} a {d_br(ultimo)}", "lote padrão; liquidez")
    return d
