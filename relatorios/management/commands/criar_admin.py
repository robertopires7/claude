import getpass

from django.core.management.base import BaseCommand, CommandError

from relatorios.models import Usuario


class Command(BaseCommand):
    help = "Cria o primeiro administrador (pede a senha no terminal)."

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("nome")

    def handle(self, email, nome, **opts):
        email = email.lower()
        if Usuario.objects.filter(email=email).exists():
            raise CommandError("Já existe usuário com esse e-mail.")
        senha = getpass.getpass("Senha (mínimo 10 caracteres): ")
        if len(senha) < 10 or senha != getpass.getpass("Repita a senha: "):
            raise CommandError("Senha curta ou diferente.")
        Usuario.objects.create_superuser(email, senha, nome=nome)
        self.stdout.write("Administrador criado.")
