class SemIndexacaoMiddleware:
    """Nenhuma página do sistema deve aparecer em buscadores."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        resposta = self.get_response(request)
        resposta["X-Robots-Tag"] = "noindex, nofollow, noarchive"
        resposta.setdefault("Cache-Control", "private, no-store")
        return resposta
