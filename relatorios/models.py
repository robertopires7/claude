import uuid

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


def _caminho(prefixo, nome_original):
    """Nome de arquivo aleatório: ninguém adivinha o endereço de uma foto ou PDF."""
    ext = (nome_original.rsplit(".", 1)[-1] if "." in nome_original else "bin").lower()
    return f"{prefixo}/{timezone.now():%Y/%m}/{uuid.uuid4().hex}.{ext}"


def caminho_capa(instancia, nome):
    return _caminho("capas", nome)


def caminho_planilha(instancia, nome):
    return _caminho("planilhas", nome)


def caminho_foto(instancia, nome):
    return _caminho("fotos", nome)


def caminho_miniatura(instancia, nome):
    return _caminho("miniaturas", nome)


def caminho_pdf(instancia, nome):
    return _caminho("pdfs", nome)


def caminho_anexo(instancia, nome):
    return _caminho("anexos", nome)


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, email, password=None, **extra):
        if not email:
            raise ValueError("E-mail é obrigatório.")
        usuario = self.model(email=self.normalize_email(email).lower(), **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("perfil", Usuario.Perfil.ADMIN)
        extra.setdefault("pode_cadastrar_obra", True)
        return self.create_user(email, password, **extra)


class Usuario(AbstractUser):
    class Perfil(models.TextChoices):
        ADMIN = "admin", "Administrador"
        USUARIO = "usuario", "Usuário"

    username = None
    first_name = None
    last_name = None
    email = models.EmailField("e-mail", unique=True)
    nome = models.CharField(max_length=120)
    perfil = models.CharField(max_length=10, choices=Perfil.choices, default=Perfil.USUARIO)
    pode_cadastrar_obra = models.BooleanField("pode cadastrar obras", default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nome"]
    objects = UsuarioManager()

    class Meta:
        verbose_name = "usuário"
        ordering = ["nome"]

    def __str__(self):
        return self.nome or self.email

    @property
    def eh_admin(self):
        return self.perfil == self.Perfil.ADMIN

    @property
    def cadastra_obras(self):
        return self.eh_admin or self.pode_cadastrar_obra


class Engenheiro(models.Model):
    nome = models.CharField(max_length=120)
    crea = models.CharField("CREA", max_length=60, blank=True, help_text='Como aparece no relatório. Ex.: "CREA ES 44822/D"')
    telefone = models.CharField(max_length=40, blank=True, help_text='Ex.: "27-99832-1052"')
    ativo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    @property
    def linha_relatorio(self):
        """Texto do campo ENGENHEIRO RESPONSÁVEL, no formato do relatório atual."""
        texto = self.nome
        if self.crea:
            texto += f" - {self.crea}"
        if self.telefone:
            texto += f" ({self.telefone})"
        return texto


class Obra(models.Model):
    class Situacao(models.TextChoices):
        ANDAMENTO = "andamento", "Em andamento"
        ENTREGUE = "entregue", "Entregue"
        PAUSADA = "pausada", "Pausada"

    nome = models.CharField("nome da obra", max_length=120, help_text='Como a equipe reconhece a obra. Ex.: "Sara e Ualace"')
    cliente = models.CharField(max_length=120, help_text='Vai no nome do arquivo. Ex.: "SARA E UALACE"')
    quadra_lote = models.CharField("quadra e lote", max_length=40, blank=True, help_text='Vai no nome do arquivo. Ex.: "Q38 L03A"')
    endereco = models.CharField(max_length=255, help_text="Texto do campo ENDEREÇO do relatório.")
    aba_planilha = models.CharField("aba na planilha do engenheiro", max_length=60, unique=True, help_text='Nome da aba. Ex.: "UALACE"')
    engenheiro = models.ForeignKey(Engenheiro, on_delete=models.PROTECT, related_name="obras")
    situacao = models.CharField(max_length=10, choices=Situacao.choices, default=Situacao.ANDAMENTO)
    data_inicio = models.DateField("data de início", null=True, blank=True)
    foto_capa = models.FileField(upload_to=caminho_capa, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")

    class Meta:
        ordering = ["nome"]

    def __str__(self):
        return self.nome

    def relatorios_validos(self):
        return self.relatorios.filter(apagado_em__isnull=True)


class PlanilhaEnviada(models.Model):
    """Arquivo do engenheiro como veio. Nunca é alterado."""

    arquivo = models.FileField(upload_to=caminho_planilha)
    nome_original = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64)
    enviada_em = models.DateTimeField(auto_now_add=True)
    enviada_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    leitura = models.JSONField(default=dict, help_text="Abas lidas, como estão na planilha (sem custos).")

    class Meta:
        ordering = ["-enviada_em"]
        verbose_name = "planilha enviada"
        verbose_name_plural = "planilhas enviadas"

    def __str__(self):
        return f"{self.nome_original} ({timezone.localtime(self.enviada_em):%d/%m/%Y %H:%M})"

    def abas(self):
        return self.leitura.get("abas", {})


class Relatorio(models.Model):
    class Status(models.TextChoices):
        RASCUNHO = "rascunho", "Em preparação"
        NA_FILA = "na_fila", "Na fila"
        GERADO = "gerado", "Gerado"
        ERRO = "erro", "Com erro"

    obra = models.ForeignKey(Obra, on_delete=models.PROTECT, related_name="relatorios")
    data_relatorio = models.DateField("data do relatório")
    planilha = models.ForeignKey(PlanilhaEnviada, on_delete=models.PROTECT, related_name="relatorios")
    dados_obra = models.JSONField(default=dict, help_text="Cópia congelada da aba usada no PDF.")
    engenheiro_texto = models.CharField(max_length=255, blank=True)
    endereco_texto = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RASCUNHO)
    motivo_erro = models.TextField(blank=True)
    confirmacoes = models.JSONField(default=dict, blank=True)
    pdf = models.FileField(upload_to=caminho_pdf, blank=True)
    nome_arquivo = models.CharField(max_length=255, blank=True)
    versao_modelo_pdf = models.CharField(max_length=10, blank=True)
    criado_em = models.DateTimeField(auto_now_add=True)
    criado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")
    gerado_em = models.DateTimeField(null=True, blank=True)
    gerado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    apagado_em = models.DateTimeField(null=True, blank=True)
    apagado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")

    class Meta:
        ordering = ["-data_relatorio", "-criado_em"]
        verbose_name = "relatório"

    def __str__(self):
        return f"{self.obra} · {self.data_relatorio:%d/%m/%Y}"

    def fotos_por_tipo(self, tipo):
        return self.fotos.filter(tipo=tipo).order_by("ordem", "id")


class FotoRelatorio(models.Model):
    class Tipo(models.TextChoices):
        AEREA = "aerea", "Aérea"
        INTERNA = "interna", "Interna"
        NAO_USADA = "", "Não usada"

    relatorio = models.ForeignKey(Relatorio, on_delete=models.CASCADE, related_name="fotos")
    tipo = models.CharField(max_length=10, choices=Tipo.choices, blank=True, default="")
    ordem = models.PositiveSmallIntegerField(default=0)
    otimizada = models.FileField(upload_to=caminho_foto)
    miniatura = models.FileField(upload_to=caminho_miniatura)
    nome_original = models.CharField(max_length=255)
    sha256 = models.CharField(max_length=64)
    largura = models.PositiveIntegerField(default=0)
    altura = models.PositiveIntegerField(default=0)
    enviada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["ordem", "id"]


class Anexo(models.Model):
    obra = models.ForeignKey(Obra, on_delete=models.PROTECT, related_name="anexos")
    relatorio = models.ForeignKey(Relatorio, on_delete=models.SET_NULL, null=True, blank=True, related_name="anexos")
    arquivo = models.FileField(upload_to=caminho_anexo)
    nome_original = models.CharField(max_length=255)
    descricao = models.CharField(max_length=200, blank=True)
    data_referencia = models.DateField("data do relatório anexado", null=True, blank=True)
    enviado_em = models.DateTimeField(auto_now_add=True)
    enviado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="+")

    class Meta:
        ordering = ["-data_referencia", "-enviado_em"]


class EventoAcesso(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    email_tentado = models.CharField(max_length=254, blank=True)
    acao = models.CharField(max_length=40, db_index=True)
    alvo = models.CharField(max_length=255, blank=True)
    detalhe = models.JSONField(default=dict, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    quando = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ["-quando"]
        verbose_name = "evento de acesso"
        verbose_name_plural = "eventos de acesso"

    def __str__(self):
        return f"{self.quando:%d/%m/%Y %H:%M} {self.acao} {self.alvo}"
