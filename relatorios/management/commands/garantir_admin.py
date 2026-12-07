import os

from django.core.management.base import BaseCommand

from relatorios.models import Usuario


class Command(BaseCommand):
    help = ("Cria o primeiro administrador a partir de ADMIN_EMAIL e ADMIN_SENHA_INICIAL, se ainda não existir. "
            "Roda a cada início do servidor e não faz nada se o usuário já existe. "
            "Serve para hospedagens sem terminal (como o plano grátis do Render).")

    def handle(self, *args, **opts):
        email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        senha = os.environ.get("ADMIN_SENHA_INICIAL", "")
        if not email or not senha:
            return
        if Usuario.objects.filter(email=email).exists():
            return
        if len(senha) < 10:
            self.stderr.write("ADMIN_SENHA_INICIAL precisa ter pelo menos 10 caracteres. Administrador não criado.")
            return
        Usuario.objects.create_superuser(email, senha, nome=os.environ.get("ADMIN_NOME", "Administrador"))
        self.stdout.write(f"Administrador criado: {email}. Troque a senha no primeiro acesso.")
