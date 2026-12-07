"""Gera o PDF de amostra da Fase 2 a partir da planilha real, sem alterá-la.

Uso: python gerar_amostra.py PLANILHA ABA PASTA_FOTOS LOGO SAIDA.pdf
Os dados do cliente são anonimizados só no PDF de amostra.
"""
import pathlib
import sys

import jinja2
import weasyprint

from blocos import montar
from leitor_planilha import formatar, ler_aba, _rotulo_valor

AQUI = pathlib.Path(__file__).parent


def main(planilha, aba, pasta_fotos, logo, saida):
    dados = ler_aba(planilha, aba)
    cab = dados["cabecalho"]
    cab["obra"] = "OBRA CLIENTE EXEMPLO (BOULEVARD LAGOA)"  # anonimização da amostra

    campos = []
    for texto in cab["campos"]:
        if texto.upper().startswith("DATA IN"):
            # "DATA INÍCIO: x   DATA ENTREGA: y" fica num campo só na planilha
            ini, _, ent = texto.partition("DATA ENTREGA")
            campos.append(_rotulo_valor(ini.strip()))
            campos.append(("DATA ENTREGA", ent.lstrip(":").strip()))
        else:
            campos.append(_rotulo_valor(texto))

    fotos = sorted(pathlib.Path(pasta_fotos).glob("f-0*.jpg"))[1:]  # f-000 é o logo
    data_relatorio = "04/12/2026"
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(AQUI / "modelo"), autoescape=True)
    html = env.get_template("relatorio.html").render(
        titulo_arquivo="Amostra",
        rodape_esq=f"{cab['obra']}  ·  {data_relatorio}",
        logo=pathlib.Path(logo).resolve().as_uri(),
        cab=cab,
        campos=campos,
        blocos=montar(dados["linhas"]),
        fmt=formatar,
        data_relatorio=data_relatorio,
        endereco="CONDOMÍNIO BOULEVARD LAGOA, QUADRA XX, LOTE XX, SERRA/ES",
        engenheiro="DANIEL SANTOS ROSA - CREA ES 44822/D (27-99832-1052)",
        aereas=[f.resolve().as_uri() for f in fotos[:6]],
        internas=[f.resolve().as_uri() for f in fotos[6:12]],
    )
    weasyprint.HTML(string=html).write_pdf(saida)


if __name__ == "__main__":
    main(*sys.argv[1:6])
