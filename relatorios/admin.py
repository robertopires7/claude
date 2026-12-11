"""Painel técnico do Django, só para quem tem is_staff (o Roberto).
O uso do dia a dia é pelas telas do sistema. Registros de acesso são só leitura."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Anexo, Engenheiro, EventoAcesso, Obra, PlanilhaEnviada, Relatorio, Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    ordering = ["nome"]
    list_display = ["email", "nome", "perfil", "pode_cadastrar_obra", "is_active", "last_login"]
    search_fields = ["email", "nome"]
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Dados", {"fields": ("nome", "perfil", "pode_cadastrar_obra")}),
        ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser")}),
        ("Datas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"fields": ("email", "nome", "perfil", "password1", "password2")}),)


admin.site.register(Engenheiro)


@admin.register(Obra)
class ObraAdmin(admin.ModelAdmin):
    list_display = ["nome", "cliente", "quadra_lote", "aba_planilha", "situacao"]
    list_filter = ["situacao"]


@admin.register(Relatorio)
class RelatorioAdmin(admin.ModelAdmin):
    list_display = ["obra", "data_relatorio", "status", "versao_modelo_pdf", "gerado_em", "apagado_em"]
    list_filter = ["status"]
    readonly_fields = [f.name for f in Relatorio._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(PlanilhaEnviada)
class PlanilhaAdmin(admin.ModelAdmin):
    list_display = ["nome_original", "enviada_em", "enviada_por"]
    exclude = ["leitura"]
    readonly_fields = ["arquivo", "nome_original", "sha256", "enviada_em", "enviada_por"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.register(Anexo)


@admin.register(EventoAcesso)
class EventoAdmin(admin.ModelAdmin):
    list_display = ["quando", "acao", "usuario", "email_tentado", "alvo", "ip"]
    list_filter = ["acao"]
    search_fields = ["alvo", "email_tentado"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
