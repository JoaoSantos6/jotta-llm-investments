#!/usr/bin/env python3
"""Monta o relatório (markdown, HTML e PDF) a partir das "partes" da sessão, sem LLM.

Uso:
    python scripts/montar_relatorio.py            # rascunho: relatorio.md + relatorio-parcial.html (aceita partes faltando)
    python scripts/montar_relatorio.py --final    # entrega: exige tudo pronto e revisão APROVADA; gera HTML e PDF com o nome final
    python scripts/montar_relatorio.py --final --sem-pdf
    python scripts/montar_relatorio.py --final --so CXSE3,SAPR11   # entrega parcial: só ativos aprovados na revisão
    python scripts/montar_relatorio.py --checar   # só confere limites de palavras, rótulos e chaves de fonte (item F do revisor)

Entradas (em session/):
    briefing.md                 perfil e lista de ativos
    partes/<ATIVO>.md           cartão, "Saiba mais", lacunas e fontes de cada ativo (formato em templates/parte-ativo.md)
    partes/_carteira.md         resumo, carteira e cenário, limites, fontes (formato em templates/parte-carteira.md)
    revisao.md                  veredito (só no --final)

O que o script faz sozinho: tabela-síntese, alertas ordenados por gravidade, ordem dos ativos, numeração única das
fontes (por ordem de aparição, sem duplicar), lacunas agrupadas, HTML interativo (templates/relatorio.html), PDF
e nome do arquivo com data, hora e ativos. Ele roda em segundos e pode rodar a cada ativo que fica pronto, então o
HTML vai sendo montado aos poucos.
"""

import html as H
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SESSAO = RAIZ / "session"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from estado import ler_ativos, frontmatter  # noqa: E402

CHAVE = re.compile(r"\[([A-Z][A-Z0-9]*-\d+)\]")
EMOJI = (("🟢", "saudavel", "Saudável"), ("🟡", "atencao", "Atenção"), ("🟠", "queda", "Em queda"), ("🔴", "perigoso", "Perigoso"))
PESO_ESTADO = {"Perigoso": 4, "Em queda": 3, "Atenção": 2, "Saudável": 1}


# ---------------------------------------------------------------- leitura das partes
def secoes(texto, nomes):
    """Divide em seções '## NOME' (nomes em maiúsculas); ignora '## ' com outro texto."""
    padrao = re.compile(r"(?m)^## (" + "|".join(nomes) + r")\s*$")
    achados = list(padrao.finditer(texto))
    out = {}
    for i, m in enumerate(achados):
        fim = achados[i + 1].start() if i + 1 < len(achados) else len(texto)
        out[m.group(1)] = texto[m.end():fim].strip("\n")
    return out


def fontes_da_parte(bloco):
    return {k: v.strip() for k, v in re.findall(r"(?m)^\[([A-Z][A-Z0-9]*-\d+)\]\s+(.+)$", bloco or "")}


def carregar_parte(ativo):
    p = SESSAO / "partes" / f"{ativo}.md"
    if not p.is_file():
        return None
    t = p.read_text(encoding="utf-8")
    s = secoes(t, ["CARTAO", "SAIBA_MAIS", "LACUNAS", "FONTES"])
    if not all(k in s for k in ("CARTAO", "SAIBA_MAIS", "FONTES")):
        return None
    fm = frontmatter(t)
    try:
        grav = int(re.sub(r"\D", "", fm.get("gravidade", "0")) or 0)
    except ValueError:
        grav = 0
    return {
        "ativo": ativo, "nome": fm.get("nome", ativo), "estado": fm.get("estado", "Atenção"),
        "frase": fm.get("frase", ""), "atencao": fm.get("atencao", ""), "gravidade": grav,
        "cartao": s["CARTAO"], "saiba": s["SAIBA_MAIS"], "lacunas": s.get("LACUNAS", ""),
        "fontes": fontes_da_parte(s["FONTES"]),
    }


def carregar_carteira():
    p = SESSAO / "partes" / "_carteira.md"
    if not p.is_file():
        return None
    t = p.read_text(encoding="utf-8")
    s = secoes(t, ["RESUMO", "ATENCAO", "CARTEIRA_BREVE", "LIMITES", "SAIBA_CARTEIRA", "SAIBA_CENARIO", "FONTES"])
    if "RESUMO" not in s or "FONTES" not in s:
        return None
    s["fontes_map"] = fontes_da_parte(s["FONTES"])
    return s


def perfil():
    t = (SESSAO / "briefing.md").read_text(encoding="utf-8")
    def campo(nome):
        m = re.search(r"\*\*" + nome + r":\*\*\s*(.+)", t)
        return m.group(1).strip() if m else "—"
    return campo("Objetivo"), campo("Horizonte"), campo("Tolerância a risco")


def data_coleta():
    datas = []
    for p in (SESSAO / "dados").glob("*.md"):
        m = re.search(r"(?m)^coletado_em:\s*(\d{4}-\d{2}-\d{2})", p.read_text(encoding="utf-8")[:600])
        if m:
            datas.append(m.group(1))
    return max(datas) if datas else datetime.now().strftime("%Y-%m-%d")


def disclaimer():
    t = (RAIZ / "templates" / "disclaimer.md").read_text(encoding="utf-8")
    return re.sub(r"<!--.*?-->", "", t, flags=re.S).strip()


# ---------------------------------------------------------------- numeração única das fontes
def chave_dedupe(texto):
    """Mesmo conjunto de URLs = mesma fonte (a data de referência não cria fonte nova; fontes com URLs diferentes não se fundem)."""
    urls = sorted({u.rstrip(".,;)") for u in re.findall(r"https?://\S+", texto)})
    return "|".join(urls) if urls else texto.lower()


# Fontes conhecidas que servem a várias empresas ou páginas: nome genérico canônico (nunca o nome de uma empresa)
CANONICOS = [
    (r"COTAHIST", lambda m: "B3 — Séries históricas de cotações (COTAHIST)"),
    (r"dados\.cvm\.gov\.br/.*/ITR/", lambda m: "CVM — Dados abertos: Informações Trimestrais (ITR)"),
    (r"dados\.cvm\.gov\.br/.*/DFP/", lambda m: "CVM — Dados abertos: Demonstrações Financeiras Padronizadas (DFP)"),
    (r"dados\.cvm\.gov\.br/.*/IPE/", lambda m: "CVM — Dados abertos: comunicados ao mercado e fatos relevantes (IPE)"),
    (r"dados\.cvm\.gov\.br/.*/FRE/", lambda m: "CVM — Dados abertos: Formulário de Referência (FRE)"),
    (r"investidor10\.com\.br/indices/(\w+)/", lambda m: f"Investidor10 — índice {m.group(1).upper()}"),
    (r"bcb\.gov\.br/content/focus", lambda m: "Banco Central do Brasil — Boletim Focus"),
    (r"copom/comunicados_detalhes", lambda m: "Banco Central do Brasil — Comunicado do Copom"),
    (r"bcdata\.sgs\.12/", lambda m: "Banco Central do Brasil — CDI diário (SGS 12)"),
    (r"olinda\.bcb\.gov\.br/.*PTAX", lambda m: "Banco Central do Brasil — PTAX (dólar)"),
    (r"investnews\.com\.br", lambda m: "InvestNews — Calendário do Copom 2027 (imprensa)"),
]


def nome_canonico(urls):
    for padrao, f in CANONICOS:
        m = re.search(padrao, urls[0] if urls else "")
        if m:
            return f(m)
    return None


def mesclar(a, b):
    """Duas descrições da mesma fonte (mesmas URLs): nome canônico quando há regra, e as datas mais recentes."""
    nome_a, nome_b = a.split(" — http")[0].strip(), b.split(" — http")[0].strip()
    urls = sorted({u.rstrip(".,;)") for u in re.findall(r"https?://\S+", a)})
    nome = (nome_canonico(urls) or nome_a) if nome_a != nome_b else nome_a
    resto = a[len(a.split(" — http")[0]):]
    for rot in (r"ref\. ", r"coletado em "):
        da = re.search(rot + r"(\d{4}-\d{2}-\d{2})", a)
        db = re.search(rot + r"(\d{4}-\d{2}-\d{2})", b)
        if da and db and db.group(1) > da.group(1):
            resto = resto.replace(rot.replace("\\", "") + da.group(1), rot.replace("\\", "") + db.group(1))
    return nome + resto


class Numerador:
    def __init__(self, mapas):
        self.mapas = mapas          # chave -> texto, uma por parte (chaves podem repetir entre partes)
        self.local = {}             # (parte, chave) -> número
        self.textos = {}            # número -> texto
        self.por_dedupe = {}
        self.faltando = set()

    def numero(self, parte, chave):
        k = (parte, chave)
        if k in self.local:
            return self.local[k]
        texto = self.mapas.get(parte, {}).get(chave)
        if texto is None:
            self.faltando.add(f"{parte}:{chave}")
            return None
        d = chave_dedupe(texto)
        if d not in self.por_dedupe:
            n = len(self.por_dedupe) + 1
            self.por_dedupe[d] = n
            self.textos[n] = texto
        elif self.textos[self.por_dedupe[d]] != texto:
            self.textos[self.por_dedupe[d]] = mesclar(self.textos[self.por_dedupe[d]], texto)
        self.local[k] = self.por_dedupe[d]
        return self.local[k]

    def aplicar(self, parte, texto):
        def sub(m):
            n = self.numero(parte, m.group(1))
            return f"[{n}]" if n else m.group(0)
        return CHAVE.sub(sub, texto)


# ---------------------------------------------------------------- markdown -> HTML (mínimo, sem dependências)
def inline(t):
    t = H.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<em>\1</em>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', t)
    return t


def md_para_html(texto):
    texto = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
    return "\n".join(_blocos(texto.split("\n")))


MARCA = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def _recuo(linha):
    return len(linha) - len(linha.lstrip(" "))


def _blocos(linhas):
    out, i, n = [], 0, len(linhas)
    while i < n:
        linha = linhas[i]
        if not linha.strip():
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", linha)
        if m:
            nivel = len(m.group(1))
            out.append(f"<h{nivel}>{inline(m.group(2))}</h{nivel}>")
            i += 1
            continue
        if linha.lstrip().startswith("|"):
            j = i
            while j < n and linhas[j].lstrip().startswith("|"):
                j += 1
            out.append(_tabela(linhas[i:j]))
            i = j
            continue
        if MARCA.match(linha):
            i = _lista(linhas, i, out)
            continue
        j = i
        while j < n and linhas[j].strip() and not re.match(r"^#{1,6}\s", linhas[j]) \
                and not linhas[j].lstrip().startswith("|") and not (j > i and MARCA.match(linhas[j])):
            j += 1
        out.append("<p>" + inline(" ".join(x.strip() for x in linhas[i:j])) + "</p>")
        i = j
    return out


def _tabela(linhas):
    def celulas(l):
        return [c.strip() for c in l.strip().strip("|").split("|")]
    cab = celulas(linhas[0])
    corpo = [celulas(l) for l in linhas[2:]] if len(linhas) > 1 else []
    h = "<div class=\"tabela\"><table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cab) + "</tr></thead><tbody>"
    for r in corpo:
        h += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
    return h + "</tbody></table></div>"


def _lista(linhas, i, out):
    n = len(linhas)
    m0 = MARCA.match(linhas[i])
    base = len(m0.group(1))
    ordenada = m0.group(2)[0].isdigit()
    itens = []
    while i < n:
        m = MARCA.match(linhas[i])
        if not m or len(m.group(1)) != base:
            break
        primeira = [m.group(3)]
        corpo = []
        i += 1
        while i < n:
            l = linhas[i]
            if not l.strip():
                k = i
                while k < n and not linhas[k].strip():
                    k += 1
                if k < n and (_recuo(linhas[k]) > base or (MARCA.match(linhas[k]) and len(MARCA.match(linhas[k]).group(1)) > base)):
                    corpo.append("")
                    i += 1
                    continue
                break
            if _recuo(l) > base:
                corpo.append(l)
                i += 1
            elif MARCA.match(l):
                break
            elif not corpo:
                primeira.append(l.strip())
                i += 1
            else:
                break
        h = inline(" ".join(primeira))
        if corpo:
            recuo = min((_recuo(x) for x in corpo if x.strip()), default=0)
            h += "\n" + "\n".join(_blocos([x[recuo:] if x.strip() else "" for x in corpo]))
        itens.append(f"<li>{h}</li>")
        # pula linhas em branco entre itens da mesma lista
        k = i
        while k < n and not linhas[k].strip():
            k += 1
        if k < n and MARCA.match(linhas[k]) and len(MARCA.match(linhas[k]).group(1)) == base:
            i = k
    tag = "ol" if ordenada else "ul"
    out.append(f"<{tag}>" + "".join(itens) + f"</{tag}>")
    return i


# ---------------------------------------------------------------- checagem de brevidade (itens F do revisor)
def palavras(texto):
    """Conta palavras sem as referências [n] / [TICKER-n], sem marcadores de markdown e sem o título (###)."""
    texto = re.sub(r"(?m)^#{1,6}\s.*$", "", texto)
    texto = re.sub(r"\[(?:[A-Z][A-Z0-9]*-)?\d+\]", " ", texto)
    return sum(1 for w in texto.split() if re.search(r"\w", w))


ROTULOS = ["Em uma linha.", "Por que importa.", "Em números.", "O que observar."]

# Classes de falha que se repetiam nas revisões e que um script pega sem LLM (texto do leitor, fora de LACUNAS):
NARRACAO = re.compile(
    r"não (?:foi |foram )?encontrad|nos dados\b|a fonte não informa|dados lidos|ver lacunas|ferramenta automática|resumo automático|"
    r"não encontramos|nas fontes lidas|não consta nas fontes|\blido em\b|foi lido\b|não li\b|não consegui|"
    r"segundo o agregador, mas|divergência entre fontes|fontes divergem", re.I)
JUIZO = re.compile(
    r"\bbarat[oa]s?\b|\bcar[oa]s?\b|descontad[oa]|o mercado desconta|esticad[oa]|vale a pena|oportunidade|\bcompre\b|"
    r"\bmantenha\b|aproveite|o preço já incorpora|o mercado já reflete|vale menos que as partes|vale o recorrente", re.I)


def checar():
    ativos, _, _ = ler_ativos()
    problemas, linhas, avisos = [], [], []
    for a in ativos:
        p = carregar_parte(a)
        if not p:
            problemas.append(f"{a}: parte ausente ou incompleta")
            continue
        c = p["cartao"]
        pos = [c.find("**" + r[:-1] + ".**") for r in ROTULOS]
        if min(pos) < 0 or pos != sorted(pos):
            problemas.append(f"{a}: rótulos do cartão ausentes ou fora de ordem ({', '.join(ROTULOS)})")
        n = palavras(c)
        uma = re.search(r"\*\*Em uma linha\.\*\*\s*(.+)", c)
        nu = palavras(uma.group(1)) if uma else 0
        itens = len(re.findall(r"(?m)^\s*-\s+", c.split("**Em números.**")[-1].split("**O que observar.**")[0])) if "**Em números.**" in c else 0
        fr, at = palavras(p["frase"]), palavras(p["atencao"]) if p["atencao"].lower() != "nenhum" else 0
        linhas.append(f"{a}: cartão {n}/80, em uma linha {nu}/30, números {itens}/3, frase {fr}/30, atenção {at}/40")
        if n > 80: problemas.append(f"{a}: cartão com {n} palavras (limite 80, contando rótulos, sem [n] e sem o título)")
        if nu > 30: problemas.append(f"{a}: 'Em uma linha' com {nu} palavras (limite 30)")
        if itens > 3: problemas.append(f"{a}: 'Em números' com {itens} itens (limite 3)")
        if fr > 30: problemas.append(f"{a}: frase da tabela com {fr} palavras (limite 30)")
        if at > 40: problemas.append(f"{a}: texto de atenção com {at} palavras (limite 40)")
        if re.search(r"(?m)^\s*\|", c):
            problemas.append(f"{a}: tabela no cartão (a leitura rápida não tem tabelas)")
        for nome, texto in (("cartão", p["cartao"]), ("Saiba mais", p["saiba"]), ("frase", p["frase"]), ("atenção", p["atencao"])):
            for i, linha in enumerate(texto.splitlines(), 1):
                for m in NARRACAO.finditer(linha):
                    problemas.append(f"{a} ({nome}, linha {i}): narração da coleta ou divergência de fontes no texto do leitor: '{m.group(0)}'")
                for m in JUIZO.finditer(linha):
                    problemas.append(f"{a} ({nome}, linha {i}): juízo de valor ou linguagem proibida: '{m.group(0)}'")
        usadas = set(CHAVE.findall(" ".join([p["cartao"], p["saiba"], p["frase"], p["atencao"]])))
        for k in sorted(usadas - set(p["fontes"])):
            problemas.append(f"{a}: chave [{k}] usada e não definida em FONTES")
        for k in sorted(set(p["fontes"]) - usadas):
            problemas.append(f"{a}: fonte [{k}] listada e não usada")
    # a mesma URL em partes diferentes precisa ter o mesmo nome (a fonte é uma só); nome de uma empresa só vale para fonte só dela
    por_url = {}
    for a in ativos:
        p = carregar_parte(a)
        for k, texto in (p["fontes"].items() if p else []):
            urls = tuple(sorted({u.rstrip(".,;)") for u in re.findall(r"https?://\S+", texto)}))
            if urls:
                por_url.setdefault(urls, {}).setdefault(texto.split(" — http")[0].strip(), []).append(f"{a}:{k}")
    for urls, nomes in por_url.items():
        if len(nomes) > 1 and not nome_canonico(list(urls)):  # com regra canônica, o montador resolve sozinho
            avisos.append("fonte com nomes diferentes em partes diferentes (o montador mantém o primeiro; prefira nome genérico): " + urls[0][:70] + " → " + "; ".join(f"'{n[:40]}' ({', '.join(v)})" for n, v in nomes.items()))
    cart = carregar_carteira()
    if cart:
        resumo = palavras(cart["RESUMO"])
        breve = palavras(cart.get("CARTEIRA_BREVE", ""))
        linhas.append(f"carteira: resumo {resumo}/60, carteira e cenário {breve}/60")
        if resumo > 60: problemas.append(f"carteira: resumo com {resumo} palavras (limite 60)")
        if breve > 60: problemas.append(f"carteira: 'Carteira e cenário' com {breve} palavras (limite 60)")
        for k in ("RESUMO", "CARTEIRA_BREVE", "SAIBA_CARTEIRA", "SAIBA_CENARIO"):
            for i, linha in enumerate(cart.get(k, "").splitlines(), 1):
                for m in list(NARRACAO.finditer(linha)) + list(JUIZO.finditer(linha)):
                    problemas.append(f"carteira ({k}, linha {i}): '{m.group(0)}'")
        usadas = set(CHAVE.findall(" ".join(v for k, v in cart.items() if k != "fontes_map" and isinstance(v, str))))
        for k in sorted(usadas - set(cart["fontes_map"])):
            problemas.append(f"carteira: chave [{k}] usada e não definida em FONTES")
    print("\n".join(linhas))
    if avisos:
        print("\n".join("AVISO: " + x for x in avisos))
    print("\n".join("PROBLEMA: " + x for x in problemas) if problemas else "Sem problemas de brevidade, rótulos ou fontes.")
    return 1 if problemas else 0


# ---------------------------------------------------------------- montagem
def estado_info(estado):
    for e, c, l in EMOJI:
        if l == estado or e in estado:
            return c, l
    return "atencao", estado or "Atenção"


def limpar_emoji(s):
    return re.sub(r"\s*[🟢🟡🟠🔴]\s*", " ", s).strip()


def aprovados_por_ativo():
    """Ativos (e '_carteira') com revisão APROVADA em session/revisoes/<X>.md e parte não editada depois. None = sem revisões por ativo."""
    d = SESSAO / "revisoes"
    if not d.is_dir():
        return None
    out = set()
    for f in d.glob("*.md"):
        if f.name.startswith("_") and f.stem != "_carteira":
            continue
        if frontmatter(f.read_text(encoding="utf-8")).get("veredito", "").upper() == "APROVADO":
            parte = SESSAO / "partes" / f.name
            if parte.is_file() and parte.stat().st_mtime <= f.stat().st_mtime:
                out.add(f.stem)
    return out


def _rel(p):
    try:
        return str(p.relative_to(RAIZ))
    except ValueError:
        return str(p)


def montar(final):
    ativos, alias, _ = ler_ativos()
    if not ativos:
        sys.exit("session/briefing.md sem ativos.")
    subset = None
    apv = aprovados_por_ativo()
    if "--so" in sys.argv and sys.argv[sys.argv.index("--so") + 1].lower() == "auto":
        if not apv:
            sys.exit("--so auto: nenhum ativo aprovado em session/revisoes/")
        sys.argv[sys.argv.index("--so") + 1] = ",".join(a for a in ativos if a in apv)
    if "--so" in sys.argv:  # entrega parcial (rules/fluxo.md: no último ciclo reprovado, só o que foi aprovado)
        subset = [x.strip().upper() for x in sys.argv[sys.argv.index("--so") + 1].split(",") if x.strip()]
        desconhecidos = [x for x in subset if x not in ativos]
        if desconhecidos:
            sys.exit("--so com ativo fora do briefing: " + ", ".join(desconhecidos))
        ativos = [a for a in ativos if a in subset]
    partes = {a: carregar_parte(a) for a in ativos}
    prontas = [a for a in ativos if partes[a]]
    faltam = [a for a in ativos if not partes[a]]
    cart = None if subset else carregar_carteira()
    fm_rev = frontmatter((SESSAO / "revisao.md").read_text(encoding="utf-8")) if (SESSAO / "revisao.md").is_file() else {}
    veredito = fm_rev.get("veredito", "")
    fora_md = ""
    if subset and (SESSAO / "partes" / "_fora.md").is_file():
        fora_md = (SESSAO / "partes" / "_fora.md").read_text(encoding="utf-8").strip()
    if final:
        erros = []
        if faltam:
            erros.append("partes faltando: " + ", ".join(faltam))
        if subset:
            aprovados = [x.strip().upper() for x in fm_rev.get("aprovados", "").split(",") if x.strip()] + [x.upper() for x in (apv or [])]
            fora_da_lista = [a for a in subset if a not in aprovados]
            if fora_da_lista:
                erros.append("ativos sem aprovação registrada em session/revisao.md ('aprovados:'): " + ", ".join(fora_da_lista))
            if not fora_md:
                erros.append("falta session/partes/_fora.md (o que ficou de fora e por quê)")
        else:
            if not cart:
                erros.append("falta session/partes/_carteira.md")
            if apv is not None:  # revisão por ativo: todos os ativos e a carteira precisam estar aprovados
                faltam_apv = [a for a in ativos if a not in apv] + ([] if "_carteira" in apv else ["_carteira"])
                if faltam_apv:
                    erros.append("sem revisão aprovada em session/revisoes/: " + ", ".join(faltam_apv))
            elif veredito != "APROVADO":
                erros.append(f"revisão não aprovada (veredito: {veredito or 'ausente'})")
        if erros:
            sys.exit("Entrega bloqueada: " + "; ".join(erros))
    if not prontas:
        sys.exit("Nenhuma parte pronta em session/partes/.")

    ordem = sorted(prontas, key=lambda a: (-PESO_ESTADO.get(partes[a]["estado"], 0), -partes[a]["gravidade"], ativos.index(a)))
    objetivo, horizonte, risco = perfil()
    coleta = data_coleta()
    hoje = datetime.now()
    titulo = f"Sua carteira em {hoje.strftime('%d/%m/%Y')}"
    meta = f"Objetivo: {objetivo} · Horizonte: {horizonte} · Tolerância a risco: {risco} · Dados coletados em {coleta[8:]}/{coleta[5:7]}/{coleta[:4]}"

    # peças em ordem de aparição (cada uma com o nome da parte dona das chaves)
    P = []   # (parte, id, texto)
    def add(parte, id_, texto):
        P.append((parte, id_, texto))
    if cart:
        add("_carteira", "resumo", cart["RESUMO"])
    for a in ordem:
        add(a, "frase", partes[a]["frase"])
    for a in ordem:
        if partes[a]["atencao"] and partes[a]["atencao"].lower() != "nenhum":
            add(a, "atencao", partes[a]["atencao"])
    if cart and cart.get("ATENCAO"):
        add("_carteira", "atencao", cart["ATENCAO"])
    for a in ordem:
        add(a, "cartao", partes[a]["cartao"])
    if cart:
        add("_carteira", "breve", cart.get("CARTEIRA_BREVE", ""))
        add("_carteira", "limites", cart.get("LIMITES", ""))
    for a in ordem:
        add(a, "saiba", partes[a]["saiba"])
    if cart:
        add("_carteira", "s_cart", cart.get("SAIBA_CARTEIRA", ""))
        add("_carteira", "s_cen", cart.get("SAIBA_CENARIO", ""))
    for a in ordem:
        add(a, "lacunas", partes[a]["lacunas"])

    mapas = {a: partes[a]["fontes"] for a in prontas}
    if cart:
        mapas["_carteira"] = cart["fontes_map"]
    num = Numerador(mapas)
    T = {}
    for parte, id_, texto in P:
        T[(parte, id_)] = num.aplicar(parte, texto)
    if final and num.faltando:
        sys.exit("Chaves de fonte sem definição: " + ", ".join(sorted(num.faltando)))

    # ---- itens de atenção (até 5, mais graves primeiro)
    itens = []
    for a in ordem:
        if partes[a]["atencao"] and partes[a]["atencao"].lower() != "nenhum":
            itens.append((partes[a]["gravidade"], PESO_ESTADO.get(partes[a]["estado"], 0), a, T[(a, "atencao")]))
    itens.sort(key=lambda x: (-x[0], -x[1]))
    itens = itens[:5]
    extra_cart = []
    if cart and cart.get("ATENCAO"):
        for l in T[("_carteira", "atencao")].splitlines():
            m = re.match(r"^\s*-\s*\[(\d)\]\s*(.+)$", l)
            if m:
                extra_cart.append((int(m.group(1)), 9, "carteira", m.group(2)))
        itens = sorted(itens + extra_cart, key=lambda x: (-x[0], -x[1]))[:5]

    def rotulo_atencao(item):
        g, _, a, texto = item
        return texto if a == "carteira" else texto

    # ---- relatório canônico (markdown)
    md = []
    md.append(f"# {titulo}\n")
    md.append(f"*{meta}*\n")
    if faltam:
        md.append(f"> **Relatório parcial.** Ativos ainda em preparação: {', '.join(faltam)}.\n")
    md.append("# Leitura rápida\n")
    md.append("## Em resumo\n")
    if fora_md:
        md.append(fora_md + "\n")
    if cart:
        md.append(T[("_carteira", "resumo")] + "\n")
    md.append("| Ativo | Situação | Em uma frase |\n| --- | --- | --- |")
    for a in ordem:
        p = partes[a]
        md.append(f"| {a} | {p['estado']} | {T[(a, 'frase')]} |")
    md.append("\n## O que merece sua atenção\n")
    for k, it in enumerate(itens, 1):
        md.append(f"{k}. {rotulo_atencao(it)}")
    md.append("\n## Ativo por ativo\n")
    for a in ordem:
        md.append(T[(a, "cartao")].strip() + "\n")
    if cart:
        md.append("## Carteira e cenário\n")
        md.append(T[("_carteira", "breve")].strip() + "\n")
        md.append("## Limites desta leitura\n")
        md.append(T[("_carteira", "limites")].strip() + "\n")
    md.append("# Saiba mais\n")
    for a in ordem:
        md.append(T[(a, "saiba")].strip() + "\n")
    if cart:
        md.append("## Saiba mais: a carteira como um todo\n")
        md.append(T[("_carteira", "s_cart")].strip() + "\n")
        md.append("## Saiba mais: cenário econômico\n")
        md.append(T[("_carteira", "s_cen")].strip() + "\n")
    md.append("## Saiba mais: o que esta análise não cobriu\n")
    lac_md = []
    for a in ordem:
        linhas = [l for l in T[(a, "lacunas")].splitlines() if l.strip().startswith("-")]
        if linhas:
            lac_md.append(f"**{a}**")
            lac_md += [re.sub(r"^(\s*-\s*)CONCLUSÃO:\s*", r"\1", l) for l in linhas]
    md.append("\n".join(lac_md) + "\n")
    md.append("## Fontes\n")
    md.append("\n".join(f"[{n}] {t}" for n, t in sorted(num.textos.items())))
    md.append("\n---\n")
    md.append(disclaimer() + "\n")
    texto_md = "\n".join(md)
    SESSAO.joinpath("relatorio.md").write_text(texto_md, encoding="utf-8")

    # ---- HTML
    tpl = re.sub(r"<!--.*?-->", "", (RAIZ / "templates" / "relatorio.html").read_text(encoding="utf-8"), flags=re.S)

    def refs(h):
        return re.sub(r"\[(\d+)\]", lambda m: f'<a class="ref" href="#f{m.group(1)}" data-n="{m.group(1)}">[{m.group(1)}]</a>'
                      if int(m.group(1)) in num.textos else m.group(0), h)

    def fmt(s):
        h = refs(md_para_html(s))
        for e, c, l in EMOJI:
            h = h.replace(f"{e} {l}", f'<span class="estado e-{c}">{l}</span>')
        return re.sub(r"[🟢🟡🟠🔴]\s*", "", h)

    linhas_sint = ""
    for a in ordem:
        c, l = estado_info(partes[a]["estado"])
        linhas_sint += (f'<tr data-alvo="d-{a}"><td>{a}</td><td><span class="estado e-{c}">{l}</span></td>'
                        f"<td>{refs(inline(T[(a, 'frase')]))}</td></tr>\n")
    for a in faltam:
        linhas_sint += f'<tr><td>{a}</td><td><span class="estado">Em preparação</span></td><td>Análise ainda não concluída.</td></tr>\n'
    alertas = "".join(f"<li>{refs(inline(rotulo_atencao(it)))}</li>" for it in itens)
    cartoes = ""
    for a in ordem:
        p = partes[a]
        c, l = estado_info(p["estado"])
        corpo = re.sub(r"(?m)^###\s.*$", "", T[(a, "cartao")], count=1).strip()
        cartoes += (f'<article class="cartao e-{c}" id="c-{a}"><h3>{H.escape(a)} — {H.escape(p["nome"])} '
                    f'<span class="estado e-{c}">{l}</span></h3>{refs(md_para_html(corpo))}'
                    f'<button class="saiba" type="button" aria-expanded="false" aria-controls="d-{a}">Saiba mais sobre {a}</button></article>\n')
    for a in faltam:
        cartoes += f'<article class="cartao"><h3>{a} <span class="estado">Em preparação</span></h3><p>Análise ainda não concluída.</p></article>\n'
    secoes_ativos = ""
    for a in ordem:
        p = partes[a]
        c, l = estado_info(p["estado"])
        saiba = T[(a, "saiba")].strip()
        saiba = re.sub(r"(?m)^##\s+Saiba mais:.*\n", "", saiba, count=1)
        partes_h = re.split(r"(?m)^###\s+", saiba)
        intro, blocos = partes_h[0], partes_h[1:]
        inner = fmt(intro) if intro.strip() else ""
        for b in blocos:
            tit, corpo = (b.split("\n", 1) + [""])[:2]
            inner += f"<h4>{inline(tit)}</h4>\n{fmt(corpo)}\n"
        secoes_ativos += (f'<section class="detalhe" id="d-{a}"><h3>Saiba mais: {H.escape(a)} — {H.escape(p["nome"])} '
                          f'<span class="estado e-{c}">{l}</span></h3>\n{inner}'
                          f'<p><a class="voltar" href="#c-{a}">↑ Voltar à leitura rápida</a></p></section>\n')
    fontes_html = "\n".join(
        f'<li id="f{n}" value="{n}">' + re.sub(r"(https?://[^\s,;)]+)", lambda m: f'<a href="{m.group(1)}" target="_blank" rel="noopener noreferrer">{m.group(1)}</a>', H.escape(t)) + "</li>"
        for n, t in sorted(num.textos.items()))
    lac_html = ""
    for a in ordem:
        ls = [re.sub(r"^\s*-\s*(CONCLUSÃO:\s*)?", "", l) for l in T[(a, "lacunas")].splitlines() if l.strip().startswith("-")]
        if ls:
            lac_html += f"<li><strong>{a}</strong><ul>" + "".join(f"<li>{refs(inline(x))}</li>" for x in ls) + "</ul></li>\n"
    resumo_html = fmt(T[("_carteira", "resumo")]) if cart else ("" if subset else "<p>Resumo da carteira em preparação.</p>")
    if fora_md:
        resumo_html = '<div class="nota">' + md_para_html(fora_md) + "</div>" + resumo_html
    if faltam:
        resumo_html = f'<p class="nota"><strong>Relatório parcial.</strong> Em preparação: {", ".join(faltam)}.</p>' + resumo_html
    rep = {
        "TITULO": H.escape(titulo), "META": H.escape(meta), "RESUMO": resumo_html, "SINTESE_LINHAS": linhas_sint,
        "ALERTAS": alertas, "CARTOES": cartoes,
        "CARTEIRA_BREVE": fmt(T[("_carteira", "breve")]) if cart else ("<p>Não incluída nesta entrega parcial.</p>" if subset else "<p>Em preparação.</p>"),
        "LIMITES": re.sub(r"</?ul>", "", fmt(T[("_carteira", "limites")])) if cart else ("<li>A visão da carteira e do cenário não foi incluída nesta entrega parcial.</li>" if subset else "<li>Em preparação.</li>"),
        "ATIVOS": secoes_ativos,
        "CONSOLIDADA": fmt(T[("_carteira", "s_cart")]) if cart else ("<p>Não incluída nesta entrega parcial.</p>" if subset else "<p>Em preparação.</p>"),
        "MACRO": fmt(T[("_carteira", "s_cen")]) if cart else ("<p>Não incluído nesta entrega parcial.</p>" if subset else "<p>Em preparação.</p>"),
        "LACUNAS": lac_html, "FONTES": fontes_html,
        "DISCLAIMER": re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", H.escape(disclaimer())),
    }
    for k, v in rep.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    if "{{" in tpl:
        sys.exit("Marcador {{...}} sem preencher no HTML: " + ", ".join(sorted(set(re.findall(r"\{\{(\w+)\}\}", tpl)))))

    if not final:
        destino = SESSAO / "relatorio-parcial.html"
        destino.write_text(tpl, encoding="utf-8")
        print(f"Rascunho: {_rel(destino)} e session/relatorio.md ({len(prontas)}/{len(ativos)} ativos; {len(num.textos)} fontes).")
        if faltam:
            print("Faltam: " + ", ".join(faltam))
        if num.faltando:
            print("Atenção, chaves de fonte sem definição: " + ", ".join(sorted(num.faltando)))
        return 0

    tickers = "-".join(ativos) if len(ativos) <= 4 else "-".join(ativos[:3]) + f"-mais-{len(ativos) - 3}"
    base = f"relatorio-{hoje.strftime('%Y-%m-%d-%H%M')}-{tickers}" + ("-parcial" if subset else "")
    destino = SESSAO / f"{base}.html"
    destino.write_text(tpl, encoding="utf-8")
    print(f"HTML: {_rel(destino)}")
    if "--sem-pdf" not in sys.argv:
        r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "gerar_pdf.py"), str(destino)], capture_output=True, text=True)
        print((r.stdout or r.stderr).strip())
        return r.returncode
    return 0


if __name__ == "__main__":
    sys.exit(checar() if "--checar" in sys.argv else montar("--final" in sys.argv))
