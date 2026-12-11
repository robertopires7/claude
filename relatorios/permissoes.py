from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def _exige(teste):
    def decorador(view):
        @login_required
        @wraps(view)
        def envolvida(request, *args, **kwargs):
            if not teste(request.user):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return envolvida

    return decorador


so_admin = _exige(lambda u: u.is_active and u.eh_admin)
cadastra_obras = _exige(lambda u: u.is_active and u.cadastra_obras)


# ---------------------------------------------------------------- bloqueio por tentativas (django-axes)

def _normalizar_email(valor):
    return str(valor or "").strip().lower()


def email_das_tentativas(request, credentials):
    """AXES_USERNAME_CALLABLE: conta as tentativas pelo e-mail em minúsculas e sem espaços,
    do mesmo jeito que o login compara. "Contato@x.com" e "contato@x.com " são a mesma pessoa."""
    if credentials and credentials.get("username"):
        return _normalizar_email(credentials["username"])
    dados = getattr(request, "POST", None) or {}
    return _normalizar_email(dados.get("username", ""))


def liberar_tentativas(email):
    """Tira o bloqueio de tentativas erradas de um e-mail, em qualquer variação de maiúsculas e espaços."""
    from axes.models import AccessAttempt
    from django.db.models.functions import Lower, Trim

    return (AccessAttempt.objects.annotate(normalizado=Lower(Trim("username")))
            .filter(normalizado=_normalizar_email(email)).delete()[0])
