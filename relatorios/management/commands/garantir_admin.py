import hashlib
import hmac
import os

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand

from relatorios.models import EventoAcesso, Usuario
from relatorios.permissoes import liberar_tentativas
from relatorios.servicos.fluxo import registrar


class Command(BaseCommand):
    help = ("Cria o primeiro administrador a partir de ADMIN_EMAIL e ADMIN_SENHA_INICIAL, se ainda não existir. "
            "Com ADMIN_NOVA_SENHA, redefine a senha desse administrador uma única vez (para quem perdeu a senha). "
            "Roda a cada início do servidor. Serve para hospedagens sem terminal (como o plano grátis do Render).")

    def handle(self, *args, **opts):
        email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        senha = os.environ.get("ADMIN_SENHA_INICIAL", "")
        if email and senha and not Usuario.objects.filter(email=email).exists():
            if len(senha) < 10:
                self.stderr.write("ADMIN_SENHA_INICIAL precisa ter pelo menos 10 caracteres. Administrador não criado.")
            else:
                Usuario.objects.create_superuser(email, senha, nome=os.environ.get("ADMIN_NOME", "Administrador"))
                self.stdout.write(f"Administrador criado: {email}. Troque a senha no primeiro acesso.")

        nova = os.environ.get("ADMIN_NOVA_SENHA", "")
        if email and nova:
            self.redefinir(email, nova)

    def redefinir(self, email, nova):
        """Aplica cada valor de ADMIN_NOVA_SENHA uma vez só: se a variável ficar esquecida no servidor,
        uma troca de senha feita depois pela tela não é desfeita no próximo reinício."""
        usuario = Usuario.objects.filter(email=email).first()
        if usuario is None:
            self.stderr.write(f"ADMIN_NOVA_SENHA: não existe usuário com o e-mail {email}.")
            return
        marca = hmac.new(settings.SECRET_KEY.encode(), f"{email}\n{nova}".encode(), hashlib.sha256).hexdigest()
        if EventoAcesso.objects.filter(acao="senha_admin_redefinida", detalhe__marca=marca).exists():
            self.stdout.write("ADMIN_NOVA_SENHA já foi aplicada antes. Pode apagar a variável no Render.")
            return
        try:
            validate_password(nova, usuario)
        except ValidationError as erro:
            self.stderr.write("ADMIN_NOVA_SENHA não foi aplicada: " + " ".join(erro.messages))
            return
        usuario.set_password(nova)
        usuario.is_active = True
        usuario.save(update_fields=["password", "is_active"])
        liberadas = liberar_tentativas(email)  # tira o bloqueio de tentativas erradas, em qualquer grafia do e-mail
        registrar("senha_admin_redefinida", usuario=usuario, alvo=email, marca=marca, origem="ADMIN_NOVA_SENHA")
        self.stdout.write(f"Senha de {email} redefinida ({liberadas} bloqueio(s) de tentativas liberado(s)). "
                          "Apague ADMIN_NOVA_SENHA no Render.")
