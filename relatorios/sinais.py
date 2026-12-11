from django.contrib.auth.signals import user_logged_in, user_logged_out, user_login_failed
from django.dispatch import receiver

from .servicos.fluxo import registrar


@receiver(user_logged_in)
def entrou(sender, request, user, **kwargs):
    registrar("login", request=request, usuario=user, alvo=user.email)


@receiver(user_logged_out)
def saiu(sender, request, user, **kwargs):
    if user is not None:
        registrar("logout", request=request, usuario=user, alvo=user.email)


@receiver(user_login_failed)
def falhou(sender, credentials, request=None, **kwargs):
    from .models import EventoAcesso
    from .servicos.fluxo import ip_de

    EventoAcesso.objects.create(
        acao="login_falhou",
        email_tentado=str(credentials.get("username", ""))[:254],
        ip=ip_de(request),
    )
