"""Geração do PDF do relatório.

O modelo de cada versão fica em relatorios/pdf/<versao>/. Um relatório guarda a versão
com que foi gerado; mudar o modelo no futuro (nova pasta) não muda relatórios antigos,
que continuam com o PDF original guardado.

O mesmo relatório gerado de novo com as mesmas entradas sai igual: os dados vêm da
cópia congelada no banco e a data de criação do PDF é fixa (a data de geração original).
"""
import datetime as dt
import mimetypes
import os
from pathlib import Path

from django.core.files.storage import default_storage
from django.template import Context, Engine
from django.utils import timezone

from .planilha import campos_cabecalho, montar_blocos

PASTA_PDF = Path(__file__).resolve().parent.parent / "pdf"
VERSAO_ATUAL = "v1"

# As fontes embutidas levam uma data; fixa para o mesmo relatório sair sempre igual.
os.environ.setdefault("SOURCE_DATE_EPOCH", "1767225600")
TITULO_ARQUIVO = "RELATÓRIO DE EVOLUÇÃO DE OBRA"


def nome_arquivo(relatorio):
    """Mesmo padrão dos relatórios atuais:
    "261204 - RELATÓRIO DE EVOLUÇÃO DE OBRA - SARA E UALACE Q38 L03A.pdf"."""
    obra = relatorio.obra
    partes = " ".join(p for p in (obra.cliente.strip().upper(), obra.quadra_lote.strip().upper()) if p)
    nome = f"{relatorio.data_relatorio:%y%m%d} - {TITULO_ARQUIVO} - {partes}.pdf"
    return nome.replace("/", "-").replace("\\", "-")


def _buscador():
    """Busca só arquivos do modelo (pasta pdf/) e do armazenamento privado.
    Nada de rede, e nenhuma URL pública é criada. Se uma foto faltar, a geração falha
    em vez de sair um PDF com buraco."""
    from weasyprint.urls import URLFetcher, URLFetcherResponse

    class Buscador(URLFetcher):
        def fetch(self, url, headers=None):
            if url.startswith("armazenamento:"):
                nome = url[len("armazenamento:"):]
                with default_storage.open(nome, "rb") as f:
                    conteudo = f.read()
                tipo = mimetypes.guess_type(nome)[0] or "image/jpeg"
                return URLFetcherResponse(url, conteudo, {"Content-Type": tipo})
            if url.startswith("file://"):
                caminho = Path(url[7:].split("?")[0]).resolve()
                if PASTA_PDF in caminho.parents:
                    return super().fetch(url, headers)
            raise ValueError(f"Endereço não permitido no PDF: {url[:80]}")

    return Buscador(fail_on_errors=True)


def _texto_css(texto):
    """Texto seguro dentro de content: "..." no CSS do rodapé."""
    return "".join(ch for ch in texto if ch not in '"\\<>{}\n\r')


def _contexto(relatorio):
    dados = relatorio.dados_obra
    cab = dados["cabecalho"]
    numero = cab.get("status_numero")
    return {
        "cab": cab,
        "campos": campos_cabecalho(cab),
        "status_unidade": "dia" if numero in (1, -1) else "dias",
        "blocos": montar_blocos(dados["linhas"]),
        "data_relatorio": f"{relatorio.data_relatorio:%d/%m/%Y}",
        "endereco": relatorio.endereco_texto,
        "engenheiro": relatorio.engenheiro_texto,
        "aereas": [f"armazenamento:{f.otimizada.name}" for f in relatorio.fotos_por_tipo("aerea")],
        "internas": [f"armazenamento:{f.otimizada.name}" for f in relatorio.fotos_por_tipo("interna")],
        "rodape_css": _texto_css(f"{cab.get('obra', '')}  ·  {relatorio.data_relatorio:%d/%m/%Y}"),
        "criado_iso": (relatorio.gerado_em or timezone.now()).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "titulo": nome_arquivo(relatorio)[:-4],
    }


def gerar_bytes(relatorio, versao=None):
    import weasyprint

    versao = versao or relatorio.versao_modelo_pdf or VERSAO_ATUAL
    pasta = PASTA_PDF / versao
    engine = Engine(dirs=[str(pasta)], autoescape=True)
    html = engine.get_template("relatorio.html").render(Context(_contexto(relatorio)))
    documento = weasyprint.HTML(string=html, base_url=pasta.as_uri() + "/", url_fetcher=_buscador())
    return documento.write_pdf()
