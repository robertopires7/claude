from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone

from .models import Anexo, Engenheiro, Obra, PlanilhaEnviada, Usuario
from .servicos.fotos import FotoInvalida, validar_capa


class EntrarForm(AuthenticationForm):
    username = forms.EmailField(label="E-mail", widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}))
    password = forms.CharField(label="Senha", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))

    error_messages = {
        "invalid_login": "E-mail ou senha incorretos.",
        "inactive": "Este acesso está desativado. Fale com o administrador.",
    }

    def clean_username(self):
        return self.cleaned_data["username"].lower()


class ObraForm(forms.ModelForm):
    class Meta:
        model = Obra
        fields = ["nome", "cliente", "quadra_lote", "endereco", "aba_planilha", "engenheiro", "situacao", "data_inicio", "foto_capa"]
        widgets = {"data_inicio": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["engenheiro"].queryset = Engenheiro.objects.filter(ativo=True)
        self.fields["foto_capa"].widget = forms.ClearableFileInput(attrs={"accept": ".jpg,.jpeg,.png,image/jpeg,image/png"})
        self.fields["foto_capa"].help_text = "JPG, JPEG ou PNG."
        abas = sorted({a for p in PlanilhaEnviada.objects.all()[:5] for a in p.abas()})
        if abas:
            self.fields["aba_planilha"].help_text += f" Abas das últimas planilhas: {', '.join(abas)}."

    def clean_foto_capa(self):
        arquivo = self.cleaned_data.get("foto_capa")
        if arquivo and hasattr(arquivo, "content_type"):  # arquivo novo
            try:
                return validar_capa(arquivo)
            except FotoInvalida as erro:
                raise forms.ValidationError(str(erro))
        return arquivo

    def clean_cliente(self):
        return self.cleaned_data["cliente"].strip().upper()

    def clean_quadra_lote(self):
        return self.cleaned_data["quadra_lote"].strip().upper()

    def clean_aba_planilha(self):
        return self.cleaned_data["aba_planilha"].strip()


class EngenheiroForm(forms.ModelForm):
    class Meta:
        model = Engenheiro
        fields = ["nome", "crea", "telefone", "ativo"]


def validar_arquivo_planilha(arquivo):
    if not arquivo.name.lower().endswith((".xlsx", ".xls")):
        raise forms.ValidationError("Formato não aceito. Envie a planilha do Excel (.xlsx ou .xls).")
    if arquivo.size > settings.TAMANHO_MAX_PLANILHA:
        raise forms.ValidationError("Arquivo grande demais para uma planilha de cronograma.")
    return arquivo


class PlanilhaForm(forms.Form):
    arquivo = forms.FileField(
        label="Planilha do engenheiro",
        help_text="Arquivo do Excel (.xlsx ou .xls), como o engenheiro enviou.",
        widget=forms.ClearableFileInput(attrs={"accept": ".xlsx,.xls"}),
    )

    def clean_arquivo(self):
        return validar_arquivo_planilha(self.cleaned_data["arquivo"])


class NovoRelatorioForm(forms.Form):
    data_relatorio = forms.DateField(label="Data do relatório", widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    planilha = forms.ModelChoiceField(
        label="Planilha da quinzena", queryset=PlanilhaEnviada.objects.none(), required=False,
        empty_label="Enviar uma planilha nova abaixo",
    )
    arquivo = forms.FileField(
        label="Ou envie a planilha agora", required=False,
        widget=forms.ClearableFileInput(attrs={"accept": ".xlsx,.xls"}),
        help_text=".xlsx ou .xls",
    )

    def __init__(self, *args, obra=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.obra = obra
        recentes = PlanilhaEnviada.objects.all()[:10]
        ids = [p.id for p in recentes if obra is None or obra.aba_planilha in p.abas()]
        self.fields["planilha"].queryset = PlanilhaEnviada.objects.filter(id__in=ids)
        if ids:
            self.fields["planilha"].initial = ids[0]
        self.fields["data_relatorio"].initial = timezone.localdate()

    def clean_arquivo(self):
        arquivo = self.cleaned_data.get("arquivo")
        return validar_arquivo_planilha(arquivo) if arquivo else arquivo

    def clean(self):
        dados = super().clean()
        if not dados.get("planilha") and not dados.get("arquivo"):
            raise forms.ValidationError("Escolha a planilha da quinzena ou envie o arquivo.")
        planilha = dados.get("planilha")
        if planilha and self.obra and self.obra.aba_planilha not in planilha.abas():
            raise forms.ValidationError(f"A aba \"{self.obra.aba_planilha}\" não está nessa planilha.")
        return dados


class AnexoForm(forms.ModelForm):
    class Meta:
        model = Anexo
        fields = ["arquivo", "data_referencia", "descricao"]
        widgets = {
            "data_referencia": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "arquivo": forms.ClearableFileInput(attrs={"accept": ".pdf,application/pdf"}),
        }
        labels = {"arquivo": "Relatório em PDF"}

    def clean_arquivo(self):
        arquivo = self.cleaned_data["arquivo"]
        if not arquivo.name.lower().endswith(".pdf"):
            raise forms.ValidationError("Envie um arquivo PDF.")
        if arquivo.size > settings.TAMANHO_MAX_ANEXO:
            raise forms.ValidationError("Arquivo grande demais.")
        inicio = arquivo.read(5)
        arquivo.seek(0)
        if inicio != b"%PDF-":
            raise forms.ValidationError("O arquivo não é um PDF válido.")
        return arquivo


class UsuarioNovoForm(forms.ModelForm):
    senha = forms.CharField(label="Senha inicial", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                            help_text="Mínimo de 10 caracteres.")
    senha2 = forms.CharField(label="Confirme a senha", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    class Meta:
        model = Usuario
        fields = ["nome", "email", "perfil", "pode_cadastrar_obra"]

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if Usuario.objects.filter(email=email).exists():
            raise forms.ValidationError("Já existe um usuário com esse e-mail.")
        return email

    def clean(self):
        dados = super().clean()
        if dados.get("senha") and dados.get("senha") != dados.get("senha2"):
            self.add_error("senha2", "As duas senhas não são iguais. Digite de novo.")
        elif dados.get("senha"):
            validate_password(dados["senha"], Usuario(email=dados.get("email", ""), nome=dados.get("nome", "")))
        return dados

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.set_password(self.cleaned_data["senha"])
        if commit:
            usuario.save()
        return usuario


class UsuarioEditarForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ["nome", "perfil", "pode_cadastrar_obra", "is_active"]
        labels = {"is_active": "Acesso ativo"}


class RedefinirSenhaForm(forms.Form):
    senha = forms.CharField(label="Nova senha", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                            help_text="Mínimo de 10 caracteres.")
    senha2 = forms.CharField(label="Confirme a nova senha", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def __init__(self, *args, usuario=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.usuario = usuario

    def clean(self):
        dados = super().clean()
        if dados.get("senha") and dados.get("senha") != dados.get("senha2"):
            self.add_error("senha2", "As duas senhas não são iguais. Digite de novo.")
        elif dados.get("senha"):
            try:
                validate_password(dados["senha"], self.usuario)
            except forms.ValidationError as erro:
                self.add_error("senha", erro)
        return dados
