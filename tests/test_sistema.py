import datetime as dt
import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from relatorios.models import Engenheiro, EventoAcesso, Obra, PlanilhaEnviada, Relatorio, Usuario
from relatorios.servicos import fluxo, pdf
from relatorios.servicos.fotos import FotoInvalida, processar
from relatorios.servicos.planilha import PlanilhaInvalida, campos_cabecalho, ler_planilha, montar_blocos

from . import fabrica

SENHA = "senha-de-teste-123"


@pytest.fixture(autouse=True)
def armazenamento_temporario(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "privado"
    settings.STORAGES = {**settings.STORAGES, "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"}}
    settings.ALLOWED_HOSTS = ["testserver"]


@pytest.fixture
def admin(db):
    return Usuario.objects.create_superuser("admin@teste.local", SENHA, nome="Admin")


@pytest.fixture
def comum(db):
    return Usuario.objects.create_user("lorena@teste.local", SENHA, nome="Usuária")


@pytest.fixture
def obra(db, admin):
    eng = Engenheiro.objects.create(nome="ENGENHEIRO TESTE", crea="CREA XX 1/D", telefone="00-0000-0000")
    return Obra.objects.create(nome="Obra Teste", cliente="CLIENTE TESTE", quadra_lote="Q1 L1", endereco="Rua Fictícia, 1",
                               aba_planilha="TESTE", engenheiro=eng, criado_por=admin)


@pytest.fixture
def planilha(db, admin):
    return fluxo.salvar_planilha(SimpleUploadedFile("cronograma.xlsx", fabrica.planilha_xlsx()), admin)


def _rascunho_com_fotos(obra, planilha, usuario, n=6, data=dt.date(2026, 12, 4)):
    rel = fluxo.criar_rascunho(obra, data, planilha, usuario)
    ids = [fluxo.adicionar_foto(rel, processar(SimpleUploadedFile(f"f{i}.jpg", fabrica.foto(cor=(i * 20, 90, 120))))).id
           for i in range(n * 2)]
    fluxo.definir_selecao(rel, ids[:n], ids[n:])
    return rel


# ---------------------------------------------------------------- planilha

class TestPlanilha:
    def test_le_abas_e_ignora_as_sem_cronograma(self):
        leitura = ler_planilha(fabrica.planilha_xlsx(), "x.xlsx")
        assert set(leitura["abas"]) == {"TESTE", "DESLOCADA"}
        assert leitura["ignoradas"] == ["RESUMO"]

    def test_textos_e_numeros_como_estao(self):
        aba = ler_planilha(fabrica.planilha_xlsx(), "x.xlsx")["abas"]["TESTE"]
        cab = aba["cabecalho"]
        assert cab["obra"] == "OBRA TESTE (RUA FICTICIA)"
        assert cab["status_numero"] == 12 and cab["status_texto"] == "ADIANTADO"
        assert ("DATA ENTREGA", "01/11/2026") in campos_cabecalho(cab)
        assert aba["linhas"][0] == {"tipo": "secao", "texto": "PRIMEIRA ETAPA"}
        blocos = montar_blocos(aba["linhas"])
        etapa = blocos[1]
        assert etapa["descricao"] == "SERVIÇOS PRELIMINARES"
        assert ("TÉRMINO REAL", "19/01/2026") in etapa["datas"]
        assert etapa["rotulo"] == "EXECUTADO (%)"
        assert [i["pct"]["texto"] for i in etapa["itens"]] == ["100%", "40%"]
        assert etapa["itens"][1]["notas"] == ["AGUARDANDO CHUVA PASSAR"]
        assert aba["avisos"] == []

    def test_custos_nunca_sao_lidos(self):
        texto = json.dumps(ler_planilha(fabrica.planilha_xlsx(), "x.xlsx"), ensure_ascii=False)
        for proibido in ("CUSTO", "98765", "4321", "555555"):
            assert proibido not in texto

    def test_cabecalho_deslocado_uma_linha(self):
        aba = ler_planilha(fabrica.planilha_xlsx(), "x.xlsx")["abas"]["DESLOCADA"]
        assert aba["cabecalho"]["obra"] == "OBRA OUTRA"
        assert any(l.get("descricao") == "ENTREGA DA OBRA" for l in aba["linhas"])

    def test_avisos_so_avisam(self):
        aba = ler_planilha(fabrica.planilha_xlsx(pct_ruim=True, com_entrega=False), "x.xlsx")["abas"]["TESTE"]
        assert any("fora de 0% a 100%" in a for a in aba["avisos"])
        assert any("ENTREGA" in a for a in aba["avisos"])

    def test_xls_antigo(self):
        aba = ler_planilha(fabrica.planilha_xls(), "x.xls")["abas"]["TESTE"]
        blocos = montar_blocos(aba["linhas"])
        assert blocos[0]["descricao"] == "FUNDAÇÃO"
        assert blocos[0]["itens"][0]["pct"]["texto"] == "50%"

    def test_arquivo_invalido(self):
        with pytest.raises(PlanilhaInvalida):
            ler_planilha(b"isto nao e excel", "x.xlsx")

    def test_original_guardado_sem_alteracao(self, planilha):
        import hashlib

        assert hashlib.sha256(planilha.arquivo.open("rb").read()).hexdigest() == planilha.sha256


# ---------------------------------------------------------------- fotos

class TestFotos:
    def test_aceita_jpeg_e_png(self):
        for formato, nome in (("JPEG", "a.jpg"), ("PNG", "a.png")):
            dados = processar(SimpleUploadedFile(nome, fabrica.foto(formato, (3000, 2000))))
            assert max(dados["largura"], dados["altura"]) == 2500

    def test_recusa_extensao_errada(self):
        with pytest.raises(FotoInvalida):
            processar(SimpleUploadedFile("a.gif", fabrica.foto("GIF")))

    def test_recusa_conteudo_falso(self):
        with pytest.raises(FotoInvalida):
            processar(SimpleUploadedFile("a.jpg", b"<?php echo 1; ?>"))
        with pytest.raises(FotoInvalida):
            processar(SimpleUploadedFile("a.jpg", fabrica.foto("GIF")))


# ---------------------------------------------------------------- acesso

class TestAcesso:
    def test_paginas_exigem_login(self, client, obra):
        for url in [reverse("quadro"), reverse("obra", args=[obra.pk]), reverse("planilhas"), reverse("usuarios")]:
            assert client.get(url).status_code == 302

    def test_senha_guardada_com_argon2(self, admin):
        assert admin.password.startswith("argon2")

    def test_login_e_bloqueio_por_tentativas(self, client, comum):
        assert client.post(reverse("entrar"), {"username": comum.email, "password": SENHA}).status_code == 302
        client.logout()
        for _ in range(5):
            client.post(reverse("entrar"), {"username": comum.email, "password": "errada"})
        r = client.post(reverse("entrar"), {"username": comum.email, "password": SENHA})
        assert r.status_code == 429
        assert EventoAcesso.objects.filter(acao="login_falhou").count() >= 5

    def test_sem_cadastro_publico(self, client):
        assert client.get("/cadastro/").status_code in (302, 404)

    def test_usuario_comum_nao_entra_em_admin(self, client, comum, obra):
        client.force_login(comum)
        assert client.get(reverse("usuarios")).status_code == 403
        assert client.get(reverse("obra_nova")).status_code == 403
        assert client.get(reverse("quadro")).status_code == 200

    def test_nao_indexavel(self, client, admin):
        client.force_login(admin)
        r = client.get(reverse("quadro"))
        assert "noindex" in r["X-Robots-Tag"]
        assert "Disallow: /" in client.get("/robots.txt").content.decode()


# ---------------------------------------------------------------- relatório

@pytest.mark.django_db
class TestRelatorio:
    def test_pede_confirmacao_com_menos_de_6_fotos(self, obra, planilha, admin):
        rel = _rascunho_com_fotos(obra, planilha, admin, n=4)
        assert [k for k, _ in fluxo.falta_confirmar(rel)] == ["fotos"]
        with pytest.raises(ValueError):
            fluxo.gerar(rel, admin)
        rel.confirmacoes = {"fotos": True}
        rel.save()
        assert fluxo.gerar(rel, admin).status == Relatorio.Status.GERADO

    def test_no_maximo_6_por_tipo(self, obra, planilha, admin):
        rel = _rascunho_com_fotos(obra, planilha, admin, n=6)
        ids = list(rel.fotos.values_list("id", flat=True))
        with pytest.raises(ValueError):
            fluxo.definir_selecao(rel, ids[:7], [])

    def test_gera_pdf_e_regera_igual(self, obra, planilha, admin):
        rel = fluxo.gerar(_rascunho_com_fotos(obra, planilha, admin), admin)
        assert rel.status == Relatorio.Status.GERADO, rel.motivo_erro
        guardado = rel.pdf.open("rb").read()
        assert guardado.startswith(b"%PDF")
        assert rel.versao_modelo_pdf == pdf.VERSAO_ATUAL
        assert rel.nome_arquivo == "261204 - RELATÓRIO DE EVOLUÇÃO DE OBRA - CLIENTE TESTE Q1 L1.pdf"
        assert fluxo.regerar_bytes(rel) == guardado

    def test_pdf_sem_custos(self, obra, planilha, admin):
        rel = fluxo.gerar(_rascunho_com_fotos(obra, planilha, admin), admin)
        from pypdf import PdfReader

        texto = "".join(p.extract_text() for p in PdfReader(rel.pdf.open("rb")).pages)
        assert "SERVIÇOS PRELIMINARES" in texto and "12" in texto
        assert "CUSTO" not in texto and "98765" not in texto

    def test_mesma_obra_mesma_data_pede_confirmacao(self, obra, planilha, admin):
        fluxo.gerar(_rascunho_com_fotos(obra, planilha, admin), admin)
        rel2 = _rascunho_com_fotos(obra, planilha, admin)
        assert [k for k, _ in fluxo.falta_confirmar(rel2)] == ["duplicado"]

    def test_relatorio_antigo_nao_muda(self, obra, planilha, admin, monkeypatch):
        rel = fluxo.gerar(_rascunho_com_fotos(obra, planilha, admin), admin)
        antes = rel.pdf.open("rb").read()
        monkeypatch.setattr(pdf, "VERSAO_ATUAL", "v2")
        assert fluxo.gerar(rel, admin).versao_modelo_pdf == "v1"
        rel.refresh_from_db()
        assert rel.pdf.open("rb").read() == antes

    def test_fluxo_pelas_telas(self, client, obra, planilha, admin):
        client.force_login(admin)
        r = client.post(reverse("relatorio_novo", args=[obra.pk]), {"data_relatorio": "2026-12-04", "planilha": planilha.pk})
        rel = Relatorio.objects.get()
        assert r["Location"] == reverse("relatorio_fotos", args=[rel.pk])
        for i in range(12):
            r = client.post(reverse("relatorio_fotos", args=[rel.pk]),
                            {"fotos": SimpleUploadedFile(f"{i}.jpg", fabrica.foto())}, HTTP_X_REQUESTED_WITH="fetch")
            assert r.status_code == 200
        dados = {}
        for i, f in enumerate(rel.fotos.all()):
            dados[f"tipo_{f.id}"] = "aerea" if i < 6 else "interna"
            dados[f"ordem_{f.id}"] = i % 6 + 1
        client.post(reverse("relatorio_fotos", args=[rel.pk]), dados)
        assert client.get(reverse("relatorio_revisar", args=[rel.pk])).status_code == 200
        client.post(reverse("relatorio_revisar", args=[rel.pk]), {})
        rel.refresh_from_db()
        assert rel.status == Relatorio.Status.GERADO
        pagina = client.get(reverse("obra", args=[obra.pk])).content.decode()
        assert "04/12/2026" in pagina and "Baixar PDF" in pagina
        r = client.get(reverse("relatorio_baixar", args=[rel.pk]))
        assert r.status_code == 200 and b"".join(r.streaming_content).startswith(b"%PDF")

    def test_download_e_fotos_privados(self, client, obra, planilha, admin):
        rel = fluxo.gerar(_rascunho_com_fotos(obra, planilha, admin), admin)
        foto = rel.fotos.first()
        for url in (reverse("relatorio_baixar", args=[rel.pk]), reverse("foto", args=[foto.pk, "mini"]),
                    reverse("planilha_baixar", args=[planilha.pk])):
            assert client.get(url).status_code == 302  # manda para o login

    def test_apagar_pede_dupla_confirmacao_e_registra(self, client, obra, planilha, admin, comum):
        rel = fluxo.gerar(_rascunho_com_fotos(obra, planilha, admin), admin)
        client.force_login(comum)
        assert client.post(reverse("relatorio_apagar", args=[rel.pk]), {"confirmo": "1", "texto": "APAGAR"}).status_code == 403
        client.force_login(admin)
        client.post(reverse("relatorio_apagar", args=[rel.pk]), {"confirmo": "1", "texto": "sim"})
        client.post(reverse("relatorio_apagar", args=[rel.pk]), {"texto": "APAGAR"})
        rel.refresh_from_db()
        assert rel.apagado_em is None
        client.post(reverse("relatorio_apagar", args=[rel.pk]), {"confirmo": "1", "texto": "APAGAR"})
        rel.refresh_from_db()
        assert rel.apagado_em and rel.apagado_por == admin
        assert rel.pdf.storage.exists(rel.pdf.name)  # arquivo continua guardado
        assert EventoAcesso.objects.filter(acao="apagar_relatorio", usuario=admin).exists()
        assert not obra.relatorios_validos().exists()

    def test_lote(self, client, obra, planilha, admin, monkeypatch):
        monkeypatch.setattr(fluxo, "processar_fila_em_segundo_plano", lambda: None)
        rel = _rascunho_com_fotos(obra, planilha, admin)
        client.force_login(admin)
        client.post(reverse("lote"), {"relatorio": [rel.pk]})
        rel.refresh_from_db()
        assert rel.status == Relatorio.Status.NA_FILA
        assert fluxo.processar_fila() == 1
        rel.refresh_from_db()
        assert rel.status == Relatorio.Status.GERADO and rel.gerado_por == admin


class TestContas:
    def test_trocar_a_propria_senha(self, client, comum):
        client.force_login(comum)
        r = client.post(reverse("trocar_senha"), {"old_password": SENHA, "new_password1": "outra-senha-boa-456",
                                                 "new_password2": "outra-senha-boa-456"})
        assert r.status_code == 302
        comum.refresh_from_db()
        assert comum.check_password("outra-senha-boa-456")
        assert client.get(reverse("quadro")).status_code == 200  # continua logada
        assert EventoAcesso.objects.filter(acao="senha_trocada").exists()

    def test_comando_criar_usuario(self, db):
        from io import StringIO

        from django.core.management import call_command

        saida = StringIO()
        call_command("criar_usuario", "Pessoa@Teste.local", "Pessoa", "--cadastra-obras", stdout=saida)
        senha = saida.getvalue().split("Senha provisória: ")[1].strip()
        u = Usuario.objects.get(email="pessoa@teste.local")
        assert u.cadastra_obras and not u.eh_admin and u.check_password(senha)


def test_garantir_admin(db, monkeypatch):
    from django.core.management import call_command

    call_command("garantir_admin")  # sem variáveis: não faz nada
    assert not Usuario.objects.exists()
    monkeypatch.setenv("ADMIN_EMAIL", "Chefe@Teste.local")
    monkeypatch.setenv("ADMIN_SENHA_INICIAL", "senha-inicial-forte")
    call_command("garantir_admin")
    call_command("garantir_admin")  # segunda vez não duplica nem muda a senha
    u = Usuario.objects.get()
    assert u.email == "chefe@teste.local" and u.eh_admin and u.check_password("senha-inicial-forte")


# ---------------------------------------------------------------- fotos guardadas por 15 dias

@pytest.mark.django_db
class TestPrazoDasFotos:
    def _envelhecer(self, rel, dias):
        from django.utils import timezone

        rel.fotos.update(enviada_em=timezone.now() - dt.timedelta(days=dias))

    def test_apaga_so_as_fotos_com_mais_de_15_dias(self, obra, planilha, admin):
        velho = _rascunho_com_fotos(obra, planilha, admin, n=1)
        novo = _rascunho_com_fotos(obra, planilha, admin, n=1, data=dt.date(2026, 12, 5))
        self._envelhecer(velho, 16)
        self._envelhecer(novo, 14)
        arquivos = [(f.otimizada.storage, f.otimizada.name, f.miniatura.name) for f in velho.fotos.all()]
        assert fluxo.limpar_fotos_antigas() == 2
        assert not velho.fotos.exists() and novo.fotos.count() == 2
        for storage, otimizada, miniatura in arquivos:
            assert not storage.exists(otimizada) and not storage.exists(miniatura)
        assert EventoAcesso.objects.filter(acao="limpar_fotos").exists()

    def test_pdf_gerado_continua_e_fila_espera(self, obra, planilha, admin):
        gerado = fluxo.gerar(_rascunho_com_fotos(obra, planilha, admin), admin)
        na_fila = _rascunho_com_fotos(obra, planilha, admin, n=1, data=dt.date(2026, 12, 6))
        Relatorio.objects.filter(pk=na_fila.pk).update(status=Relatorio.Status.NA_FILA)
        self._envelhecer(gerado, 20)
        self._envelhecer(na_fila, 20)
        from django.core.management import call_command

        call_command("limpar_fotos")
        gerado.refresh_from_db()
        assert not gerado.fotos.exists() and gerado.pdf.storage.exists(gerado.pdf.name)
        assert na_fila.fotos.count() == 2

    def test_aviso_aparece_antes_do_envio(self, client, obra, planilha, admin):
        rel = fluxo.criar_rascunho(obra, dt.date(2026, 12, 4), planilha, admin)
        client.force_login(admin)
        pagina = client.get(reverse("relatorio_fotos", args=[rel.pk])).content.decode()
        assert "As fotos ficam guardadas por 15 dias." in pagina
        assert pagina.index("aviso-prazo") < pagina.index('id="envio"')
        assert 'multiple' in pagina and 'accept="image/*"' in pagina

    def test_envio_de_varias_fotos_num_post_so(self, client, obra, planilha, admin):
        rel = fluxo.criar_rascunho(obra, dt.date(2026, 12, 4), planilha, admin)
        client.force_login(admin)
        fotos = [SimpleUploadedFile(f"{i}.jpg", fabrica.foto()) for i in range(5)]
        client.post(reverse("relatorio_fotos", args=[rel.pk]), {"fotos": fotos})
        assert rel.fotos.count() == 5


# ---------------------------------------------------------------- senha do administrador e confirmação

@pytest.mark.django_db
class TestSenhas:
    def test_admin_nova_senha_aplica_uma_vez_e_desbloqueia(self, monkeypatch):
        from axes.models import AccessAttempt
        from django.core.management import call_command

        monkeypatch.setenv("ADMIN_EMAIL", "chefe@teste.local")
        monkeypatch.setenv("ADMIN_SENHA_INICIAL", "senha-inicial-forte")
        call_command("garantir_admin")
        AccessAttempt.objects.create(username="chefe@teste.local", ip_address="1.2.3.4", user_agent="x",
                                     failures_since_start=5, get_data="", post_data="")
        monkeypatch.setenv("ADMIN_NOVA_SENHA", "nova-senha-do-chefe-9")
        call_command("garantir_admin")
        u = Usuario.objects.get()
        assert u.check_password("nova-senha-do-chefe-9")
        assert not AccessAttempt.objects.exists()
        # trocou depois pela tela; reiniciar com a variável esquecida não desfaz
        u.set_password("trocada-pela-tela-77")
        u.save()
        call_command("garantir_admin")
        u.refresh_from_db()
        assert u.check_password("trocada-pela-tela-77")
        assert EventoAcesso.objects.filter(acao="senha_admin_redefinida").count() == 1

    def test_admin_nova_senha_fraca_nao_aplica(self, monkeypatch):
        from django.core.management import call_command

        monkeypatch.setenv("ADMIN_EMAIL", "chefe@teste.local")
        monkeypatch.setenv("ADMIN_SENHA_INICIAL", "senha-inicial-forte")
        monkeypatch.setenv("ADMIN_NOVA_SENHA", "curta")
        call_command("garantir_admin")
        assert Usuario.objects.get().check_password("senha-inicial-forte")

    def test_novo_usuario_pede_confirmacao(self, client, admin):
        client.force_login(admin)
        dados = {"nome": "Lorena", "email": "lorena2@teste.local", "perfil": "usuario", "pode_cadastrar_obra": "on",
                 "senha": "senha-da-lorena-123", "senha2": "senha-da-lorena-124"}
        r = client.post(reverse("usuario_novo"), dados)
        assert r.status_code == 200 and "não são iguais" in r.content.decode()
        assert not Usuario.objects.filter(email="lorena2@teste.local").exists()
        dados["senha2"] = dados["senha"]
        assert client.post(reverse("usuario_novo"), dados).status_code == 302
        assert Usuario.objects.get(email="lorena2@teste.local").check_password("senha-da-lorena-123")

    def test_nova_senha_pede_confirmacao(self, client, admin, comum):
        client.force_login(admin)
        url = reverse("usuario_senha", args=[comum.pk])
        assert client.post(url, {"senha": "outra-senha-boa-456", "senha2": "outra-senha-boa-457"}).status_code == 200
        assert client.post(url, {"senha": "outra-senha-boa-456", "senha2": "outra-senha-boa-456"}).status_code == 302
        comum.refresh_from_db()
        assert comum.check_password("outra-senha-boa-456")


# ---------------------------------------------------------------- bloqueio por tentativas: e-mail em qualquer grafia

@pytest.mark.django_db
class TestBloqueioPorEmail:
    def _errar(self, client, email, vezes=5):
        for _ in range(vezes):
            client.post(reverse("entrar"), {"username": email, "password": "errada"})

    def test_maiusculas_e_espacos_contam_como_o_mesmo_email(self, client, comum):
        self._errar(client, "  LORENA@Teste.Local ")
        r = client.post(reverse("entrar"), {"username": comum.email, "password": SENHA})
        assert r.status_code == 429

    def test_maiusculas_nao_atrapalham_quem_acerta(self, client, comum):
        r = client.post(reverse("entrar"), {"username": "Lorena@Teste.LOCAL", "password": SENHA})
        assert r.status_code == 302

    def test_nova_senha_pelo_admin_desbloqueia(self, client, admin, comum):
        self._errar(client, "Lorena@teste.local")
        client.force_login(admin)
        client.post(reverse("usuario_senha", args=[comum.pk]), {"senha": "outra-senha-boa-456", "senha2": "outra-senha-boa-456"})
        client.logout()
        r = client.post(reverse("entrar"), {"username": comum.email, "password": "outra-senha-boa-456"})
        assert r.status_code == 302

    def test_liberar_tentativas_pega_grafia_antiga(self):
        from axes.models import AccessAttempt

        from relatorios.permissoes import liberar_tentativas

        for nome in ("Chefe@Teste.local", " chefe@teste.local", "outra@teste.local"):
            AccessAttempt.objects.create(username=nome, ip_address="1.2.3.4", user_agent=nome, failures_since_start=5,
                                         get_data="", post_data="")
        assert liberar_tentativas("chefe@teste.local") == 2
        assert list(AccessAttempt.objects.values_list("username", flat=True)) == ["outra@teste.local"]
