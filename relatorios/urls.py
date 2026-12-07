from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("entrar/", views.Entrar.as_view(), name="entrar"),
    path("minha-senha/", views.TrocarSenha.as_view(), name="trocar_senha"),
    path("sair/", auth_views.LogoutView.as_view(), name="sair"),
    path("robots.txt", views.robots),

    path("", views.quadro, name="quadro"),
    path("obras/nova/", views.obra_form, name="obra_nova"),
    path("obras/<int:pk>/", views.obra_detalhe, name="obra"),
    path("obras/<int:pk>/editar/", views.obra_form, name="obra_editar"),
    path("obras/<int:pk>/capa/", views.obra_capa, name="obra_capa"),
    path("obras/<int:obra_pk>/relatorios/novo/", views.relatorio_novo, name="relatorio_novo"),
    path("obras/<int:obra_pk>/anexos/novo/", views.anexo_novo, name="anexo_novo"),

    path("engenheiros/", views.engenheiros, name="engenheiros"),
    path("engenheiros/novo/", views.engenheiro_form, name="engenheiro_novo"),
    path("engenheiros/<int:pk>/", views.engenheiro_form, name="engenheiro_editar"),

    path("planilhas/", views.planilhas, name="planilhas"),
    path("planilhas/<int:pk>/", views.planilha_detalhe, name="planilha"),
    path("planilhas/<int:pk>/baixar/", views.planilha_baixar, name="planilha_baixar"),

    path("relatorios/<int:pk>/fotos/", views.relatorio_fotos, name="relatorio_fotos"),
    path("relatorios/<int:pk>/revisar/", views.relatorio_revisar, name="relatorio_revisar"),
    path("relatorios/<int:pk>/previa.pdf", views.relatorio_previa, name="relatorio_previa"),
    path("relatorios/<int:pk>/descartar/", views.relatorio_descartar, name="relatorio_descartar"),
    path("relatorios/<int:pk>/baixar/", views.relatorio_baixar, name="relatorio_baixar"),
    path("relatorios/<int:pk>/apagar/", views.relatorio_apagar, name="relatorio_apagar"),
    path("relatorios/lote/", views.lote, name="lote"),

    path("fotos/<int:pk>/<str:variante>/", views.foto_arquivo, name="foto"),
    path("anexos/<int:pk>/baixar/", views.anexo_baixar, name="anexo_baixar"),

    path("usuarios/", views.usuarios, name="usuarios"),
    path("usuarios/novo/", views.usuario_novo, name="usuario_novo"),
    path("usuarios/<int:pk>/", views.usuario_editar, name="usuario_editar"),
    path("usuarios/<int:pk>/senha/", views.usuario_senha, name="usuario_senha"),
    path("registro/", views.eventos, name="eventos"),
]
