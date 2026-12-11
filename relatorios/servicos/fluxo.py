"""Regras do relatório: criação, conferência antes de gerar, geração e exclusão."""
import hashlib
import logging
import threading
import time
from datetime import timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import close_old_connections, transaction
from django.utils import timezone

from ..models import EventoAcesso, FotoRelatorio, PlanilhaEnviada, Relatorio
from . import pdf
from .planilha import ler_planilha

log = logging.getLogger(__name__)


# ---------------------------------------------------------------- eventos

def ip_de(request):
    if request is None:
        return None
    encaminhado = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return (encaminhado.split(",")[0].strip() if encaminhado else request.META.get("REMOTE_ADDR")) or None


def registrar(acao, request=None, usuario=None, alvo="", **detalhe):
    if usuario is None and request is not None and request.user.is_authenticated:
        usuario = request.user
    EventoAcesso.objects.create(usuario=usuario, acao=acao, alvo=str(alvo)[:255], detalhe=detalhe, ip=ip_de(request))


# ---------------------------------------------------------------- planilha

def salvar_planilha(arquivo, usuario):
    if arquivo.size > settings.TAMANHO_MAX_PLANILHA:
        from .planilha import PlanilhaInvalida
        raise PlanilhaInvalida("Arquivo grande demais para uma planilha de cronograma.")
    conteudo = arquivo.read()
    leitura = ler_planilha(conteudo, arquivo.name)  # valida antes de guardar
    planilha = PlanilhaEnviada(
        nome_original=arquivo.name[:255],
        sha256=hashlib.sha256(conteudo).hexdigest(),
        enviada_por=usuario,
        leitura=leitura,
    )
    ext = arquivo.name.rsplit(".", 1)[-1].lower()
    planilha.arquivo.save(f"planilha.{ext}", ContentFile(conteudo), save=False)
    planilha.save()
    return planilha


# ---------------------------------------------------------------- relatório

def relatorios_mesma_data(obra, data, excluir=None):
    qs = obra.relatorios_validos().filter(data_relatorio=data)
    if excluir:
        qs = qs.exclude(pk=excluir.pk)
    return qs


def criar_rascunho(obra, data, planilha, usuario):
    aba = planilha.abas().get(obra.aba_planilha)
    if aba is None:
        raise ValueError(f"A aba \"{obra.aba_planilha}\" não está nessa planilha.")
    return Relatorio.objects.create(
        obra=obra,
        data_relatorio=data,
        planilha=planilha,
        dados_obra=aba,
        engenheiro_texto=obra.engenheiro.linha_relatorio,
        endereco_texto=obra.endereco,
        criado_por=usuario,
    )


def adicionar_foto(relatorio, dados_foto):
    foto = FotoRelatorio(
        relatorio=relatorio,
        nome_original=dados_foto["nome_original"],
        sha256=dados_foto["sha256"],
        largura=dados_foto["largura"],
        altura=dados_foto["altura"],
    )
    foto.otimizada.save("foto.jpg", dados_foto["otimizada"], save=False)
    foto.miniatura.save("mini.jpg", dados_foto["miniatura"], save=False)
    foto.save()
    return foto


@transaction.atomic
def definir_selecao(relatorio, aereas, internas):
    """aereas/internas: listas de ids na ordem escolhida."""
    limite = settings.FOTOS_POR_TIPO
    if len(aereas) > limite or len(internas) > limite:
        raise ValueError(f"No máximo {limite} fotos aéreas e {limite} internas.")
    if set(aereas) & set(internas):
        raise ValueError("A mesma foto não pode ser aérea e interna ao mesmo tempo.")
    fotos = {f.id: f for f in relatorio.fotos.all()}
    for f in fotos.values():
        f.tipo, f.ordem = "", 0
    for tipo, ids in (("aerea", aereas), ("interna", internas)):
        for ordem, fid in enumerate(ids, start=1):
            if fid not in fotos:
                raise ValueError("Foto não pertence a este relatório.")
            fotos[fid].tipo, fotos[fid].ordem = tipo, ordem
    FotoRelatorio.objects.bulk_update(fotos.values(), ["tipo", "ordem"])


def pendencias(relatorio):
    """O que precisa de confirmação explícita antes de gerar.
    Devolve lista de (chave, mensagem)."""
    itens = []
    limite = settings.FOTOS_POR_TIPO
    n_aereas = relatorio.fotos.filter(tipo="aerea").count()
    n_internas = relatorio.fotos.filter(tipo="interna").count()
    if n_aereas < limite or n_internas < limite:
        itens.append(("fotos", f"Foram escolhidas {n_aereas} fotos aéreas e {n_internas} internas. O padrão é {limite} e {limite}."))
    avisos = relatorio.dados_obra.get("avisos", [])
    if avisos:
        itens.append(("planilha", "A planilha tem avisos nesta obra: " + " ".join(avisos)))
    if relatorios_mesma_data(relatorio.obra, relatorio.data_relatorio, excluir=relatorio).exists():
        itens.append(("duplicado", f"Já existe relatório desta obra com data {relatorio.data_relatorio:%d/%m/%Y}."))
    return itens


def falta_confirmar(relatorio):
    confirmadas = relatorio.confirmacoes or {}
    return [(k, m) for k, m in pendencias(relatorio) if not confirmadas.get(k)]


def gerar(relatorio, usuario, request=None):
    """Gera o PDF e guarda. Relatório já gerado não é gerado de novo por cima."""
    relatorio.refresh_from_db()
    if relatorio.status == Relatorio.Status.GERADO:
        return relatorio
    faltando = falta_confirmar(relatorio)
    if faltando:
        raise ValueError("Faltam confirmações: " + "; ".join(m for _, m in faltando))
    try:
        relatorio.versao_modelo_pdf = pdf.VERSAO_ATUAL
        relatorio.gerado_em = timezone.now().replace(microsecond=0)
        relatorio.gerado_por = usuario
        conteudo = pdf.gerar_bytes(relatorio)
        relatorio.nome_arquivo = pdf.nome_arquivo(relatorio)
        relatorio.pdf.save("relatorio.pdf", ContentFile(conteudo), save=False)
        relatorio.status = Relatorio.Status.GERADO
        relatorio.motivo_erro = ""
        relatorio.save()
        # fotos enviadas e não escolhidas não fazem parte do relatório
        for f in relatorio.fotos.filter(tipo=""):
            apagar_foto(f)
        registrar("gerar_pdf", request=request, usuario=usuario, alvo=relatorio, relatorio=relatorio.pk)
    except Exception as erro:  # o relatório fica na lista com o motivo
        log.exception("Erro ao gerar relatório %s", relatorio.pk)
        relatorio.status = Relatorio.Status.ERRO
        relatorio.motivo_erro = f"{type(erro).__name__}: {erro}"[:2000]
        relatorio.gerado_em = None
        relatorio.save(update_fields=["status", "motivo_erro", "gerado_em", "versao_modelo_pdf", "gerado_por"])
        registrar("gerar_pdf_erro", request=request, usuario=usuario, alvo=relatorio, erro=relatorio.motivo_erro)
    return relatorio


def regerar_bytes(relatorio):
    """Gera de novo, com as mesmas entradas e o mesmo modelo, sem gravar nada."""
    return pdf.gerar_bytes(relatorio, versao=relatorio.versao_modelo_pdf)


# ---------------------------------------------------------------- fila (lote)

_trava_fila = threading.Lock()


def processar_fila():
    """Gera todos os relatórios na fila. Usado pelo lote e pelo comando processar_fila."""
    if not _trava_fila.acquire(blocking=False):
        return 0
    feitos = 0
    try:
        while True:
            with transaction.atomic():
                rel = (Relatorio.objects.select_for_update(skip_locked=True)
                       .filter(status=Relatorio.Status.NA_FILA).order_by("criado_em").first())
                if rel is None:
                    break
                rel.status = Relatorio.Status.RASCUNHO
                rel.save(update_fields=["status"])
            usuario = rel.gerado_por or rel.criado_por
            rel.gerado_por = None
            gerar(rel, usuario)
            feitos += 1
    finally:
        _trava_fila.release()
    return feitos


def processar_fila_em_segundo_plano():
    def rodar():
        try:
            processar_fila()
        finally:
            close_old_connections()

    threading.Thread(target=rodar, daemon=True, name="fila-relatorios").start()


# ---------------------------------------------------------------- limpeza das fotos

def apagar_foto(foto):
    """Apaga os arquivos (otimizada e miniatura) e o registro da foto."""
    for campo in (foto.otimizada, foto.miniatura):
        if campo.name:
            campo.delete(save=False)
    foto.delete()


def prazo_das_fotos(enviada_em):
    """Dia em que uma foto enviada nesse momento será apagada."""
    return timezone.localdate(enviada_em + timedelta(days=settings.FOTOS_DIAS_GUARDADAS))


def limpar_fotos_antigas(agora=None):
    """Apaga as fotos enviadas há mais de FOTOS_DIAS_GUARDADAS dias.
    O PDF de quem já foi gerado continua guardado; fotos de relatório na fila esperam a geração."""
    limite = (agora or timezone.now()) - timedelta(days=settings.FOTOS_DIAS_GUARDADAS)
    antigas = (FotoRelatorio.objects.filter(enviada_em__lt=limite)
               .exclude(relatorio__status=Relatorio.Status.NA_FILA))
    apagadas = 0
    for foto in antigas.iterator():
        try:
            apagar_foto(foto)
            apagadas += 1
        except Exception:  # uma foto com problema não impede as outras
            log.exception("Não consegui apagar a foto %s", foto.pk)
    if apagadas:
        registrar("limpar_fotos", alvo=f"{apagadas} foto(s)", quantidade=apagadas, dias=settings.FOTOS_DIAS_GUARDADAS)
    return apagadas


_ultima_limpeza = 0.0
INTERVALO_LIMPEZA = 6 * 60 * 60  # s


def limpar_fotos_se_preciso():
    """Roda a limpeza em segundo plano, no máximo a cada 6 horas (o plano grátis não tem agendador)."""
    global _ultima_limpeza
    if _ultima_limpeza and time.monotonic() - _ultima_limpeza < INTERVALO_LIMPEZA:
        return
    _ultima_limpeza = time.monotonic()

    def rodar():
        try:
            limpar_fotos_antigas()
        except Exception:
            log.exception("Falha na limpeza das fotos antigas")
        finally:
            close_old_connections()

    threading.Thread(target=rodar, daemon=True, name="limpeza-fotos").start()


# ---------------------------------------------------------------- exclusão

def apagar(relatorio, usuario, request=None):
    """Exclusão lógica: some da lista, o arquivo continua guardado e fica no log."""
    relatorio.apagado_em = timezone.now()
    relatorio.apagado_por = usuario
    relatorio.save(update_fields=["apagado_em", "apagado_por"])
    registrar("apagar_relatorio", request=request, usuario=usuario, alvo=relatorio, relatorio=relatorio.pk)
