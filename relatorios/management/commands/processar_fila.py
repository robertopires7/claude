from django.core.management.base import BaseCommand

from relatorios.servicos.fluxo import processar_fila


class Command(BaseCommand):
    help = "Gera os relatórios que estão na fila (lote). Seguro de rodar a qualquer hora."

    def handle(self, *args, **opts):
        feitos = processar_fila()
        self.stdout.write(f"{feitos} relatório(s) processado(s).")
