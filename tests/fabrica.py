"""Planilhas e fotos sintéticas para os testes. Nada aqui é dado de cliente."""
import datetime as dt
import io

import openpyxl
from openpyxl.styles import Font
from PIL import Image

D = dt.datetime


def _aba(ws, *, deslocar=0, nome_obra="OBRA TESTE (RUA FICTICIA)", com_entrega=True, pct_ruim=False):
    """Mesmo desenho do cronograma do engenheiro: cabeçalho, ETAPA na coluna B,
    principais em negrito, "EXECUTADO (%)" mesclado em D, custos da coluna H em diante."""
    r = 2 + deslocar
    ws.cell(r, 2, nome_obra)
    ws.cell(r + 1, 2, "ENCARREGADO: FULANO")
    ws.cell(r + 1, 4, "STATUS CRONOGRAMA")
    ws.cell(r + 1, 5, 12)
    ws.cell(r + 1, 6, "ADIANTADO")
    ws.cell(r + 2, 2, "PRAZO: 10 MESES")
    ws.cell(r + 3, 2, "DATA INÍCIO: 01/01/2026 DATA ENTREGA: 01/11/2026")
    ws.cell(r + 5, 2, "PRIMEIRA ETAPA")
    cab = r + 6
    for col, texto in zip(range(2, 7), ["ETAPA", "DESCRIÇÃO", "DATA INÍCIO", "DATA TÉRMINO", "TÉRMINO REAL"]):
        ws.cell(cab, col, texto)
    ws.cell(cab, 8, "CUSTO MATERIAL")
    linha = cab + 1
    ws.cell(linha, 2, 1)
    ws.cell(linha, 3, "SERVIÇOS PRELIMINARES").font = Font(bold=True)
    ws.cell(linha, 4, D(2026, 1, 5)); ws.cell(linha, 5, D(2026, 1, 20)); ws.cell(linha, 6, D(2026, 1, 19))
    ws.cell(linha, 8, 98765.43)
    ws.cell(linha + 1, 2, 1.1); ws.cell(linha + 1, 3, "TAPUME"); ws.cell(linha + 1, 4, "EXECUTADO (%)")
    ws.merge_cells(start_row=linha + 1, end_row=linha + 2, start_column=4, end_column=4)
    ws.cell(linha + 1, 5, 1.0); ws.cell(linha + 1, 8, 4321.0)
    ws.cell(linha + 2, 2, 1.2); ws.cell(linha + 2, 3, "CANTEIRO"); ws.cell(linha + 2, 5, 1.5 if pct_ruim else 0.4)
    ws.cell(linha + 2, 6, "AGUARDANDO CHUVA PASSAR")
    linha += 3
    if com_entrega:
        ws.cell(linha, 2, 2)
        ws.cell(linha, 3, "ENTREGA DA OBRA").font = Font(bold=True)
        ws.cell(linha, 5, D(2026, 11, 1))
        linha += 2
    ws.cell(linha, 3, "CUSTO TOTAL MÃO DE OBRA")
    ws.cell(linha, 8, 555555.55)


def planilha_xlsx(**opcoes):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "TESTE"
    _aba(ws, **opcoes)
    outra = wb.create_sheet("DESLOCADA")
    _aba(outra, deslocar=1, nome_obra="OBRA OUTRA")
    wb.create_sheet("RESUMO").cell(1, 1, "sem cronograma")
    saida = io.BytesIO()
    wb.save(saida)
    return saida.getvalue()


def planilha_xls():
    import xlwt

    livro = xlwt.Workbook()
    ws = livro.add_sheet("TESTE")
    negrito = xlwt.easyxf("font: bold on")
    data = xlwt.easyxf(num_format_str="DD/MM/YYYY")
    ws.write(1, 1, "OBRA XLS")
    ws.write(7, 1, "ETAPA"); ws.write(7, 2, "DESCRIÇÃO")
    ws.write(8, 1, 1); ws.write(8, 2, "FUNDAÇÃO", negrito); ws.write(8, 3, dt.date(2026, 2, 1), data)
    ws.write(9, 1, 1.1); ws.write(9, 2, "ESTACAS"); ws.write(9, 4, 0.5)
    ws.write(10, 1, 2); ws.write(10, 2, "ENTREGA", negrito)
    saida = io.BytesIO()
    livro.save(saida)
    return saida.getvalue()


def foto(formato="JPEG", tamanho=(800, 600), cor=(120, 140, 160)):
    saida = io.BytesIO()
    modo = "RGBA" if formato == "PNG" else "RGB"
    Image.new(modo, tamanho, cor).save(saida, formato)
    return saida.getvalue()
