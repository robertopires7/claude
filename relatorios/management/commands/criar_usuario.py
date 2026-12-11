import secrets

from django.core.management.base import BaseCommand, CommandError

from relatorios.models import Usuario


class Command(BaseCommand):
    help = ("Cria um acesso com senha provisória aleatória, mostrada uma única vez. "
            "Passe a senha à pessoa por um canal seguro e peça para trocar no primeiro acesso.")

    def add_arguments(self, parser):
        parser.add_argument("email")
        parser.add_argument("nome")
        parser.add_argument("--admin", action="store_true", help="perfil administrador")
        parser.add_argument("--cadastra-obras", action="store_true", help="pode cadastrar obras e engenheiros")

    def handle(self, email, nome, admin, cadastra_obras, **opts):
        email = email.strip().lower()
        if Usuario.objects.filter(email=email).exists():
            raise CommandError(f"Já existe usuário com o e-mail {email}.")
        senha = secrets.token_urlsafe(12)
        if admin:
            Usuario.objects.create_superuser(email, senha, nome=nome)
        else:
            Usuario.objects.create_user(email, senha, nome=nome, pode_cadastrar_obra=cadastra_obras)
        self.stdout.write(f"Criado: {email}\nSenha provisória: {senha}")
