import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Max, Q
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import (
    AnexoForm, EngenheiroForm, EntrarForm, NovoRelatorioForm, ObraForm, PlanilhaForm,
    RedefinirSenhaForm, UsuarioEditarForm, UsuarioNovoForm,
)
from .models import Anexo, Engenheiro, EventoAcesso, FotoRelatorio, Obra, PlanilhaEnviada, Relatorio, Usuario
from .permissoes import cadastra_obras, liberar_tentativas, so_admin
from .servicos import fluxo
from .servicos.fotos import FotoInvalida, processar
from .servicos.planilha import PlanilhaInvalida, campos_cabecalho, montar_blocos

log = logging.getLogger(__name__)


# ---------------------------------------------------------------- arquivos privados

def _servir(campo, nome=None, inline=False):
    """Entrega um arquivo privado. No armazenamento S3 redireciona para uma URL
    assinada que vale 5 minutos; no local, entrega pelo próprio Django."""
    if not campo:
        raise Http404
    storage = campo.storage
    nome = nome or campo.name.rsplit("/", 1)[-1]
    if hasattr(storage, "bucket_name"):
        disposicao = "inline" if inline else "attachment"
        from urllib.parse import quote

        url = storage.url(campo.name, parameters={
            "ResponseContentDisposition": f"{disposicao}; filename*=UTF-8''{quote(nome)}",
        })
        return redirect(url)
    try:
        arquivo = campo.open("rb")
    except FileNotFoundError:
        raise Http404
    return FileResponse(arquivo, as_attachment=not inline, filename=nome)


# ---------------------------------------------------------------- acesso

class Entrar(auth_views.LoginView):
    template_name = "relatorios/entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True


class TrocarSenha(auth_views.PasswordChangeView):
    template_name = "relatorios/form.html"
    extra_context = {"titulo": "Trocar minha senha", "ajuda": "Use pelo menos 10 caracteres. Evite senhas que você já usa em outros sites."}

    def get_success_url(self):
        return reverse("quadro")

    def form_valid(self, form):
        resposta = super().form_valid(form)
        fluxo.registrar("senha_trocada", self.request, alvo=self.request.user.email)
        messages.success(self.request, "Senha trocada.")
        return resposta


@require_GET
def robots(request):
    return HttpResponse("User-agent: *\nDisallow: /\n", content_type="text/plain")


# ---------------------------------------------------------------- quadro de obras

@login_required
def quadro(request):
    fluxo.limpar_fotos_se_preciso()
    situacao = request.GET.get("situacao", "")
    busca = request.GET.get("q", "").strip()
    gerados = Q(relatorios__status=Relatorio.Status.GERADO, relatorios__apagado_em__isnull=True)
    obras = Obra.objects.annotate(
        ultimo=Max("relatorios__data_relatorio", filter=gerados),
        total=Count("relatorios", filter=gerados),
    ).select_related("engenheiro")
    if situacao in Obra.Situacao.values:
        obras = obras.filter(situacao=situacao)
    if busca:
        obras = obras.filter(Q(nome__icontains=busca) | Q(cliente__icontains=busca) | Q(quadra_lote__icontains=busca))
    em_preparo = (Relatorio.objects.filter(apagado_em__isnull=True, status__in=[Relatorio.Status.RASCUNHO, Relatorio.Status.NA_FILA, Relatorio.Status.ERRO])
                  .select_related("obra"))
    return render(request, "relatorios/quadro.html", {
        "obras": obras, "situacao": situacao, "busca": busca, "situacoes": Obra.Situacao.choices,
        "em_preparo": em_preparo, "planilha": PlanilhaEnviada.objects.first(),
    })


# ---------------------------------------------------------------- obras

@login_required
def obra_detalhe(request, pk):
    obra = get_object_or_404(Obra.objects.select_related("engenheiro"), pk=pk)
    relatorios = obra.relatorios_validos().select_related("gerado_por", "criado_por")
    return render(request, "relatorios/obra.html", {"obra": obra, "relatorios": relatorios, "anexos": obra.anexos.all()})


@cadastra_obras
def obra_form(request, pk=None):
    obra = get_object_or_404(Obra, pk=pk) if pk else None
    if not Engenheiro.objects.filter(ativo=True).exists():
        messages.info(request, "Cadastre primeiro o engenheiro responsável.")
        return redirect("engenheiro_novo")
    form = ObraForm(request.POST or None, request.FILES or None, instance=obra)
    if request.method == "POST" and form.is_valid():
        nova = form.save(commit=False)
        if obra is None:
            nova.criado_por = request.user
        nova.save()
        fluxo.registrar("obra_salva", request, alvo=nova)
        messages.success(request, "Obra salva.")
        return redirect("obra", pk=nova.pk)
    return render(request, "relatorios/form.html", {"form": form, "titulo": "Editar obra" if obra else "Nova obra", "multipart": True})


@login_required
def obra_capa(request, pk):
    obra = get_object_or_404(Obra, pk=pk)
    return _servir(obra.foto_capa, inline=True)


@cadastra_obras
def engenheiros(request):
    return render(request, "relatorios/engenheiros.html", {"engenheiros": Engenheiro.objects.all()})


@cadastra_obras
def engenheiro_form(request, pk=None):
    eng = get_object_or_404(Engenheiro, pk=pk) if pk else None
    form = EngenheiroForm(request.POST or None, instance=eng)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Engenheiro salvo.")
        return redirect("engenheiros")
    return render(request, "relatorios/form.html", {"form": form, "titulo": "Engenheiro", "ajuda": "O texto do relatório fica: NOME - CREA (TELEFONE)."})


# ---------------------------------------------------------------- planilhas

@login_required
def planilhas(request):
    form = PlanilhaForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            planilha = fluxo.salvar_planilha(form.cleaned_data["arquivo"], request.user)
        except PlanilhaInvalida as erro:
            form.add_error("arquivo", str(erro))
        else:
            fluxo.registrar("planilha_enviada", request, alvo=planilha.nome_original, planilha=planilha.pk)
            return redirect("planilha", pk=planilha.pk)
    return render(request, "relatorios/planilhas.html", {"form": form, "planilhas": PlanilhaEnviada.objects.all()[:30]})


@login_required
def planilha_detalhe(request, pk):
    planilha = get_object_or_404(PlanilhaEnviada, pk=pk)
    obras_por_aba = {o.aba_planilha: o for o in Obra.objects.all()}
    abas = []
    for nome, dados in planilha.abas().items():
        abas.append({"nome": nome, "obra_texto": dados["cabecalho"].get("obra", ""), "avisos": dados.get("avisos", []),
                     "obra": obras_por_aba.get(nome), "linhas": sum(1 for l in dados["linhas"] if l["tipo"] == "item")})
    return render(request, "relatorios/planilha.html", {"planilha": planilha, "abas": abas, "ignoradas": planilha.leitura.get("ignoradas", [])})


@login_required
def planilha_baixar(request, pk):
    planilha = get_object_or_404(PlanilhaEnviada, pk=pk)
    return _servir(planilha.arquivo, nome=planilha.nome_original)


# ---------------------------------------------------------------- novo relatório

@login_required
def relatorio_novo(request, obra_pk):
    obra = get_object_or_404(Obra, pk=obra_pk)
    inicial = {}
    if request.GET.get("planilha"):
        inicial["planilha"] = request.GET["planilha"]
    form = NovoRelatorioForm(request.POST or None, request.FILES or None, obra=obra, initial=inicial)
    if request.method == "POST" and form.is_valid():
        planilha = form.cleaned_data.get("planilha")
        if form.cleaned_data.get("arquivo"):
            try:
                planilha = fluxo.salvar_planilha(form.cleaned_data["arquivo"], request.user)
                fluxo.registrar("planilha_enviada", request, alvo=planilha.nome_original, planilha=planilha.pk)
            except PlanilhaInvalida as erro:
                form.add_error("arquivo", str(erro))
                planilha = None
        if planilha is not None:
            try:
                rel = fluxo.criar_rascunho(obra, form.cleaned_data["data_relatorio"], planilha, request.user)
            except ValueError as erro:
                form.add_error(None, str(erro))
            else:
                return redirect("relatorio_fotos", pk=rel.pk)
    return render(request, "relatorios/relatorio_novo.html", {"form": form, "obra": obra})


def _rascunho(pk):
    rel = get_object_or_404(Relatorio.objects.select_related("obra"), pk=pk, apagado_em__isnull=True)
    if rel.status == Relatorio.Status.GERADO:
        raise Http404("Relatório já gerado.")
    return rel


@login_required
def relatorio_fotos(request, pk):
    rel = _rascunho(pk)
    if request.method == "POST" and "fotos" in request.FILES:
        enviadas, erros = 0, []
        for arquivo in request.FILES.getlist("fotos"):
            try:
                fluxo.adicionar_foto(rel, processar(arquivo))
                enviadas += 1
            except FotoInvalida as erro:
                erros.append(str(erro))
        if request.headers.get("x-requested-with") == "fetch":
            return JsonResponse({"enviadas": enviadas, "erros": erros}, status=200 if not erros else 400)
        if enviadas:
            messages.success(request, f"{enviadas} foto(s) enviada(s).")
        for e in erros:
            messages.error(request, e)
        return redirect("relatorio_fotos", pk=rel.pk)

    if request.method == "POST":
        aereas, internas = [], []
        for foto in rel.fotos.all():
            tipo = request.POST.get(f"tipo_{foto.id}", "")
            try:
                ordem = int(request.POST.get(f"ordem_{foto.id}") or 99)
            except ValueError:
                ordem = 99
            if tipo == "aerea":
                aereas.append((ordem, foto.id))
            elif tipo == "interna":
                internas.append((ordem, foto.id))
        try:
            fluxo.definir_selecao(rel, [i for _, i in sorted(aereas)], [i for _, i in sorted(internas)])
        except ValueError as erro:
            messages.error(request, str(erro))
            return redirect("relatorio_fotos", pk=rel.pk)
        if "remover" in request.POST:
            for foto in rel.fotos.filter(tipo=""):
                fluxo.apagar_foto(foto)
            messages.success(request, "Fotos não escolhidas foram removidas.")
            return redirect("relatorio_fotos", pk=rel.pk)
        return redirect("relatorio_revisar", pk=rel.pk)

    fotos = list(rel.fotos.order_by("id"))
    primeira = min((f.enviada_em for f in fotos), default=None)
    return render(request, "relatorios/relatorio_fotos.html", {
        "rel": rel, "fotos": fotos, "limite": settings.FOTOS_POR_TIPO,
        "dias_guardadas": settings.FOTOS_DIAS_GUARDADAS,
        "prazo_novas": fluxo.prazo_das_fotos(timezone.now()),
        "prazo_atuais": fluxo.prazo_das_fotos(primeira) if primeira else None,
    })


@login_required
def relatorio_revisar(request, pk):
    rel = _rascunho(pk)
    if request.method == "POST":
        confirmadas = {k: True for k, _ in fluxo.pendencias(rel) if request.POST.get(f"confirmo_{k}")}
        rel.confirmacoes = confirmadas
        rel.save(update_fields=["confirmacoes"])
        faltando = fluxo.falta_confirmar(rel)
        if faltando:
            messages.error(request, "Marque a confirmação dos itens em destaque para gerar.")
        else:
            rel = fluxo.gerar(rel, request.user, request)
            if rel.status == Relatorio.Status.GERADO:
                messages.success(request, "Relatório gerado.")
                return redirect("obra", pk=rel.obra_id)
            messages.error(request, f"Não foi possível gerar o relatório: {rel.motivo_erro}")
            return redirect("obra", pk=rel.obra_id)
    dados = rel.dados_obra
    blocos = montar_blocos(dados["linhas"])
    return render(request, "relatorios/relatorio_revisar.html", {
        "rel": rel,
        "cab": dados["cabecalho"],
        "campos": campos_cabecalho(dados["cabecalho"]),
        "n_etapas": sum(1 for b in blocos if b["tipo"] == "etapa"),
        "pendencias": fluxo.pendencias(rel),
        "aereas": rel.fotos_por_tipo("aerea"),
        "internas": rel.fotos_por_tipo("interna"),
    })


@login_required
def relatorio_previa(request, pk):
    rel = _rascunho(pk)
    conteudo = fluxo.regerar_bytes(rel)
    resposta = HttpResponse(conteudo, content_type="application/pdf")
    resposta["Content-Disposition"] = 'inline; filename="previa.pdf"'
    return resposta


@login_required
@require_POST
def relatorio_descartar(request, pk):
    rel = _rascunho(pk)
    obra_pk = rel.obra_id
    for foto in rel.fotos.all():
        fluxo.apagar_foto(foto)
    rel.delete()
    messages.success(request, "Relatório em preparação descartado.")
    return redirect("obra", pk=obra_pk)


@login_required
def relatorio_baixar(request, pk):
    rel = get_object_or_404(Relatorio, pk=pk, apagado_em__isnull=True, status=Relatorio.Status.GERADO)
    fluxo.registrar("baixar_pdf", request, alvo=rel, relatorio=rel.pk)
    return _servir(rel.pdf, nome=rel.nome_arquivo)


@so_admin
def relatorio_apagar(request, pk):
    rel = get_object_or_404(Relatorio.objects.select_related("obra"), pk=pk, apagado_em__isnull=True)
    erro = None
    if request.method == "POST":
        if request.POST.get("confirmo") == "1" and request.POST.get("texto", "").strip().upper() == "APAGAR":
            fluxo.apagar(rel, request.user, request)
            messages.success(request, "Relatório apagado. O arquivo continua guardado e a exclusão ficou registrada.")
            return redirect("obra", pk=rel.obra_id)
        erro = "Para apagar, marque a confirmação e digite APAGAR."
    return render(request, "relatorios/relatorio_apagar.html", {"rel": rel, "erro": erro})


# ---------------------------------------------------------------- lote

@login_required
def lote(request):
    rascunhos = list(Relatorio.objects.filter(apagado_em__isnull=True, status__in=[Relatorio.Status.RASCUNHO, Relatorio.Status.ERRO])
                     .select_related("obra"))
    if request.method == "POST":
        escolhidos = {int(i) for i in request.POST.getlist("relatorio") if i.isdigit()}
        enfileirados = 0
        for rel in rascunhos:
            if rel.pk not in escolhidos:
                continue
            rel.confirmacoes = {k: True for k, _ in fluxo.pendencias(rel) if request.POST.get(f"confirmo_{rel.pk}_{k}")}
            if fluxo.falta_confirmar(rel):
                messages.error(request, f"{rel.obra}: falta confirmar os itens em destaque.")
                rel.save(update_fields=["confirmacoes"])
                continue
            rel.status = Relatorio.Status.NA_FILA
            rel.gerado_por = request.user
            rel.save(update_fields=["confirmacoes", "status", "gerado_por"])
            enfileirados += 1
        if enfileirados:
            fluxo.processar_fila_em_segundo_plano()
            messages.success(request, f"{enfileirados} relatório(s) na fila. Eles aparecem como gerados no histórico de cada obra em instantes.")
        return redirect("quadro")
    itens = [{"rel": r, "pendencias": fluxo.pendencias(r), "n_fotos": r.fotos.exclude(tipo="").count()} for r in rascunhos]
    return render(request, "relatorios/lote.html", {"itens": itens})


# ---------------------------------------------------------------- fotos e anexos

@login_required
def foto_arquivo(request, pk, variante):
    foto = get_object_or_404(FotoRelatorio, pk=pk)
    campo = foto.miniatura if variante == "mini" else foto.otimizada
    return _servir(campo, inline=True)


@login_required
def anexo_novo(request, obra_pk):
    obra = get_object_or_404(Obra, pk=obra_pk)
    form = AnexoForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        anexo = form.save(commit=False)
        anexo.obra = obra
        anexo.nome_original = form.cleaned_data["arquivo"].name[:255]
        anexo.enviado_por = request.user
        anexo.save()
        fluxo.registrar("anexo_enviado", request, alvo=anexo.nome_original, obra=obra.pk)
        messages.success(request, "PDF anexado ao histórico.")
        return redirect("obra", pk=obra.pk)
    return render(request, "relatorios/form.html", {"form": form, "titulo": f"Anexar relatório em PDF · {obra}", "multipart": True,
                                                    "ajuda": "Para guardar no histórico um relatório antigo, feito fora do sistema. O PDF não é alterado."})


@login_required
def anexo_baixar(request, pk):
    anexo = get_object_or_404(Anexo, pk=pk)
    fluxo.registrar("baixar_anexo", request, alvo=anexo.nome_original)
    return _servir(anexo.arquivo, nome=anexo.nome_original)


# ---------------------------------------------------------------- usuários (admin)

@so_admin
def usuarios(request):
    return render(request, "relatorios/usuarios.html", {"usuarios": Usuario.objects.all()})


@so_admin
def usuario_novo(request):
    form = UsuarioNovoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = form.save()
        fluxo.registrar("usuario_criado", request, alvo=usuario.email)
        messages.success(request, "Usuário criado. Passe a senha inicial para a pessoa por um canal seguro.")
        return redirect("usuarios")
    return render(request, "relatorios/form.html", {"form": form, "titulo": "Novo usuário"})


@so_admin
def usuario_editar(request, pk):
    usuario = get_object_or_404(Usuario, pk=pk)
    form = UsuarioEditarForm(request.POST or None, instance=usuario)
    if request.method == "POST" and form.is_valid():
        if usuario == request.user and (not form.cleaned_data["is_active"] or form.cleaned_data["perfil"] != Usuario.Perfil.ADMIN):
            form.add_error(None, "Você não pode tirar o seu próprio acesso de administrador.")
        else:
            form.save()
            fluxo.registrar("usuario_alterado", request, alvo=usuario.email, ativo=usuario.is_active, perfil=usuario.perfil)
            messages.success(request, "Usuário atualizado.")
            return redirect("usuarios")
    return render(request, "relatorios/form.html", {"form": form, "titulo": f"Editar {usuario.email}"})


@so_admin
def usuario_senha(request, pk):
    usuario = get_object_or_404(Usuario, pk=pk)
    form = RedefinirSenhaForm(request.POST or None, usuario=usuario)
    if request.method == "POST" and form.is_valid():
        usuario.set_password(form.cleaned_data["senha"])
        usuario.save(update_fields=["password"])
        liberar_tentativas(usuario.email)  # quem estava bloqueado por erros já pode entrar com a senha nova
        fluxo.registrar("senha_redefinida", request, alvo=usuario.email)
        messages.success(request, "Senha redefinida. Se a pessoa estava bloqueada por tentativas erradas, já pode entrar.")
        return redirect("usuarios")
    return render(request, "relatorios/form.html", {"form": form, "titulo": f"Nova senha para {usuario.email}"})


@so_admin
def eventos(request):
    return render(request, "relatorios/eventos.html", {"eventos": EventoAcesso.objects.select_related("usuario")[:300]})
