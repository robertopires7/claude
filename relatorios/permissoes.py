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
