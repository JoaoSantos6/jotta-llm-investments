"""Utilitários comuns dos coletores: download com cache, JSON e tabela de dados no formato do framework."""

import json
import re
import time
import urllib.request
import zipfile
from datetime import date, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SESSAO = RAIZ / "session"
CACHE = SESSAO / "_cache"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def _integro(arq):
    """Zip precisa abrir (downloads cortados pelo proxy chegam sem o índice final)."""
    if arq.suffix.lower() == ".zip":
        return zipfile.is_zipfile(arq)
    return arq.stat().st_size > 0


def baixar(url, max_idade_h=24, nome=None):
    """Baixa para session/_cache/ (reaproveita arquivos recentes e íntegros). Retorna o caminho."""
    CACHE.mkdir(parents=True, exist_ok=True)
    arq = CACHE / (nome or re.sub(r"[^A-Za-z0-9._-]", "_", url)[-150:])
    if arq.is_file() and (time.time() - arq.stat().st_mtime) / 3600 < max_idade_h and _integro(arq):
        return arq
    erro = None
    for tentativa in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=300) as r:
                esperado = int(r.headers.get("Content-Length") or 0)
                dados = r.read()
            if esperado and len(dados) != esperado:
                raise RuntimeError(f"download incompleto ({len(dados)} de {esperado} bytes)")
            arq.write_bytes(dados)
            if not _integro(arq):
                arq.unlink()
                raise RuntimeError("arquivo baixado está corrompido")
            return arq
        except Exception as e:  # noqa: BLE001
            erro = e
            time.sleep(3 * (tentativa + 1))
    raise RuntimeError(f"falha ao baixar {url}: {erro}")


def json_url(url, max_idade_h=1):
    return json.loads(baixar(url, max_idade_h).read_bytes())


def br(v, casas=2):
    """Número no padrão brasileiro: 1.234,56."""
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(v, casas=2):
    return f"{'+' if v > 0 else ''}{br(v, casas)}%"


def d_br(d):
    return d.strftime("%d/%m/%Y")


def hoje_iso():
    return date.today().isoformat()


class Dados:
    """Acumula linhas 'dado | valor | fonte | ref | coleta' e as grava no formato templates/dados-coletados.md."""

    def __init__(self, titulo, classe):
        self.titulo, self.classe = titulo, classe
        self.linhas = []
        self.avisos = []
        self.pendencias = []

    def add(self, dado, valor, fonte, ref, obs=""):
        self.linhas.append((dado, str(valor), fonte, str(ref), obs))

    def aviso(self, texto):
        self.avisos.append(texto)

    def pendente(self, texto):
        self.pendencias.append(texto)

    def tabela(self):
        out = ["| Dado | Valor | Fonte (URL) | Data de referência | Data de coleta | Observação |",
               "| --- | --- | --- | --- | --- | --- |"]
        coleta = hoje_iso()
        for dado, valor, fonte, ref, obs in self.linhas:
            out.append(f"| {dado} | {valor} | {fonte} | {ref} | {coleta} | {obs} |")
        return "\n".join(out)
