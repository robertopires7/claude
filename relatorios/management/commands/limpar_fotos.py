from django.conf import settings
from django.core.management.base import BaseCommand

from relatorios.servicos.fluxo import limpar_fotos_antigas


class Command(BaseCommand):
    help = "Apaga as fotos enviadas há mais de FOTOS_DIAS_GUARDADAS dias. Seguro de rodar a qualquer hora."

    def handle(self, *args, **opts):
        try:
            apagadas = limpar_fotos_antigas()
        except Exception as erro:  # nunca impede o sistema de subir
            self.stderr.write(f"Limpeza das fotos não rodou: {type(erro).__name__}: {erro}")
            return
        self.stdout.write(f"{apagadas} foto(s) com mais de {settings.FOTOS_DIAS_GUARDADAS} dias apagada(s).")
