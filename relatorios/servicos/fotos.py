"""Fotos: só PNG e JPEG, conferidos pelo conteúdo e não só pela extensão.

Guarda uma versão otimizada para o PDF (lado maior até 2500 px, JPEG qualidade 85,
rotação do celular corrigida) e uma miniatura para as telas.
"""
import hashlib
import io

from django.conf import settings
from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

EXTENSOES = (".png", ".jpg", ".jpeg")
FORMATOS = {"PNG", "JPEG", "MPO"}  # MPO é o JPEG de algumas câmeras e drones
LADO_PDF = 2500
LADO_MINIATURA = 480
Image.MAX_IMAGE_PIXELS = 120_000_000


class FotoInvalida(Exception):
    pass


def _jpeg(img, lado, qualidade):
    copia = img.copy()
    copia.thumbnail((lado, lado), Image.Resampling.LANCZOS)
    saida = io.BytesIO()
    copia.save(saida, "JPEG", quality=qualidade, optimize=True, progressive=True)
    return saida.getvalue(), copia.size


def processar(arquivo):
    """Valida e prepara a foto. Devolve dict com os arquivos prontos para salvar."""
    nome = (arquivo.name or "").strip()
    if not nome.lower().endswith(EXTENSOES):
        raise FotoInvalida(f"\"{nome}\": formato não aceito. Envie fotos em JPG, JPEG ou PNG.")
    if arquivo.size > settings.TAMANHO_MAX_FOTO:
        raise FotoInvalida(f"\"{nome}\": arquivo grande demais (máximo {settings.TAMANHO_MAX_FOTO // 2**20} MB).")

    conteudo = arquivo.read()
    try:
        img = Image.open(io.BytesIO(conteudo))
        formato = img.format
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as erro:
        raise FotoInvalida(f"\"{nome}\": não consegui abrir a imagem. O arquivo pode estar corrompido.") from erro
    if formato not in FORMATOS:
        raise FotoInvalida(f"\"{nome}\": o conteúdo não é JPEG nem PNG.")

    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "L"):
        fundo = Image.new("RGB", img.size, "white")
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            fundo.paste(img, mask=img.split()[-1])
        else:
            fundo.paste(img.convert("RGB"))
        img = fundo
    else:
        img = img.convert("RGB")

    otimizada, tamanho = _jpeg(img, LADO_PDF, 85)
    miniatura, _ = _jpeg(img, LADO_MINIATURA, 78)
    return {
        "nome_original": nome[:255],
        "sha256": hashlib.sha256(conteudo).hexdigest(),
        "otimizada": ContentFile(otimizada, name="foto.jpg"),
        "miniatura": ContentFile(miniatura, name="mini.jpg"),
        "largura": tamanho[0],
        "altura": tamanho[1],
    }


def validar_capa(arquivo):
    """Foto de capa da obra: mesma regra, devolve a versão otimizada."""
    dados = processar(arquivo)
    return ContentFile(dados["otimizada"].read(), name="capa.jpg")
