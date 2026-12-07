"""Lê uma aba do cronograma do engenheiro sem alterar nada.

Devolve o cabeçalho e as linhas das colunas B a F, na ordem e com os
valores como estão na planilha. Nada é calculado nem corrigido.
"""
import datetime as dt

import openpyxl

COL_B, COL_C, COL_D, COL_E, COL_F = 2, 3, 4, 5, 6


def _texto(v):
    return v.strip() if isinstance(v, str) else v


def _rotulo_valor(texto):
    """'ENCARREGADO: Alan' -> ('ENCARREGADO', 'Alan'). Mantém o texto original."""
    if not isinstance(texto, str) or ":" not in texto:
        return None, texto
    rotulo, _, valor = texto.partition(":")
    return rotulo.strip(), valor.strip()


def ler_aba(caminho, nome_aba):
    wb = openpyxl.load_workbook(caminho, data_only=True, read_only=False)
    ws = wb[nome_aba]

    linha_cab = next(
        r for r in range(1, 20) if _texto(ws.cell(r, COL_B).value) == "ETAPA"
    )

    cabecalho = {"campos": [], "status_numero": None, "status_texto": None}
    for r in range(1, linha_cab):
        b = _texto(ws.cell(r, COL_B).value)
        if isinstance(b, str) and b.upper().startswith("OBRA"):
            cabecalho["obra"] = b
        elif isinstance(b, str) and b.upper().startswith(("ENCARREGADO", "PRAZO", "DATA IN")):
            cabecalho["campos"].append(b)
        for c in range(COL_B, COL_F + 1):
            if _texto(ws.cell(r, c).value) == "STATUS CRONOGRAMA":
                cabecalho["status_numero"] = ws.cell(r, c + 1).value
                cabecalho["status_texto"] = _texto(ws.cell(r, c + 2).value)

    # mesclagens verticais e horizontais da coluna D (ex.: "EXECUTADO (%)")
    mescla = {}
    escondidas = set()
    for m in ws.merged_cells.ranges:
        if m.min_col == COL_D and m.max_col <= COL_F:
            mescla[m.min_row] = (m.max_row - m.min_row + 1, m.max_col - m.min_col + 1)
            for r in range(m.min_row, m.max_row + 1):
                for c in range(m.min_col, m.max_col + 1):
                    if (r, c) != (m.min_row, m.min_col):
                        escondidas.add((r, c))

    linhas = []
    # título de seção logo acima do cabeçalho da tabela (ex.: "PRIMEIRA ETAPA")
    acima = _texto(ws.cell(linha_cab - 1, COL_B).value)
    if isinstance(acima, str) and "ETAPA" in acima.upper():
        linhas.append({"tipo": "secao", "texto": acima})
    for r in range(linha_cab + 1, ws.max_row + 1):
        b, c, d, e, f = (ws.cell(r, k).value for k in range(COL_B, COL_F + 1))
        b, c = _texto(b), _texto(c)
        if all(v in (None, "") for v in (b, c, d, e, f)):
            continue
        if b == "ETAPA":  # cabeçalho repetido depois de "SEGUNDA ETAPA"
            continue
        if c in (None, "") and isinstance(b, str) and "ETAPA" in b.upper():
            linhas.append({"tipo": "secao", "texto": b})
            continue
        celulas = []
        for col, valor in zip((COL_D, COL_E, COL_F), (d, e, f)):
            if (r, col) in escondidas:
                continue
            rowspan, colspan = mescla.get(r, (1, 1)) if col == COL_D else (1, 1)
            celulas.append(
                {"valor": valor, "col": col, "rowspan": rowspan, "colspan": colspan}
            )
        negrito = bool(ws.cell(r, COL_C).font and ws.cell(r, COL_C).font.b)
        linhas.append(
            {"tipo": "item", "etapa": b, "descricao": c, "celulas": celulas, "principal": negrito}
        )
        if isinstance(c, str) and c.upper().startswith("ENTREGA"):
            break

    return {"cabecalho": cabecalho, "linhas": linhas}


def formatar(valor):
    if isinstance(valor, dt.datetime):
        return valor.strftime("%d/%m/%Y")
    if isinstance(valor, (int, float)) and not isinstance(valor, bool):
        return f"{round(valor * 100)}%"
    return "" if valor is None else str(valor).strip()
