"""Leitura da planilha do engenheiro.

Regras (decididas pelo Roberto em 07/12/2026):
- a planilha nunca é alterada; o sistema lê uma cópia;
- cada aba é reproduzida linha por linha, na ordem, só nas colunas B a F;
- textos, números e marcações ficam como estão; nada é calculado;
- custos, medições e pedidos de material (colunas H em diante, linha de custo total) não são lidos.

A validação só avisa. Quem decide gerar assim mesmo é a usuária.
"""
import datetime as dt
import io

import openpyxl

COL_B, COL_C, COL_D, COL_E, COL_F = 2, 3, 4, 5, 6
COLUNAS_DATA = (COL_D, COL_E, COL_F)


class PlanilhaInvalida(Exception):
    pass


# ---------------------------------------------------------------- carregamento

def carregar(conteudo: bytes, nome_arquivo: str):
    nome = nome_arquivo.lower()
    if nome.endswith(".xlsx"):
        try:
            return openpyxl.load_workbook(io.BytesIO(conteudo), data_only=True)
        except Exception as erro:  # arquivo corrompido ou não é Excel
            raise PlanilhaInvalida("Não consegui abrir o arquivo. Confira se é uma planilha do Excel (.xlsx).") from erro
    if nome.endswith(".xls"):
        return _xls_para_openpyxl(conteudo)
    raise PlanilhaInvalida("Formato não aceito. Envie a planilha do Excel (.xlsx ou .xls).")


def _xls_para_openpyxl(conteudo):
    """Converte .xls (Excel antigo) num Workbook do openpyxl em memória, com valores,
    mesclagens e negrito, para usar o mesmo leitor."""
    import xlrd
    from openpyxl.styles import Font

    try:
        livro = xlrd.open_workbook(file_contents=conteudo, formatting_info=True)
    except Exception as erro:
        raise PlanilhaInvalida("Não consegui abrir o arquivo. Confira se é uma planilha do Excel (.xls).") from erro

    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for folha in livro.sheets():
        ws = wb.create_sheet(folha.name[:31])
        for r in range(folha.nrows):
            for c in range(min(folha.ncols, 30)):
                celula = folha.cell(r, c)
                valor = celula.value
                if celula.ctype == xlrd.XL_CELL_EMPTY or celula.ctype == xlrd.XL_CELL_BLANK:
                    continue
                if celula.ctype == xlrd.XL_CELL_DATE:
                    valor = xlrd.xldate_as_datetime(valor, livro.datemode)
                elif celula.ctype == xlrd.XL_CELL_ERROR:
                    valor = None
                destino = ws.cell(r + 1, c + 1, valor)
                xf = livro.xf_list[celula.xf_index]
                if livro.font_list[xf.font_index].bold:
                    destino.font = Font(bold=True)
        for rlo, rhi, clo, chi in folha.merged_cells:
            if rhi - rlo > 1 or chi - clo > 1:
                ws.merge_cells(start_row=rlo + 1, end_row=rhi, start_column=clo + 1, end_column=chi)
    return wb


# ---------------------------------------------------------------- valores

def _texto(v):
    return v.strip() if isinstance(v, str) else v


def _celula(valor):
    """Valor da célula num formato que cabe em JSON, sem perder o que ele é."""
    if isinstance(valor, dt.datetime):
        return {"t": "data", "v": valor.strftime("%d/%m/%Y")}
    if isinstance(valor, dt.date):
        return {"t": "data", "v": valor.strftime("%d/%m/%Y")}
    if isinstance(valor, bool):
        return {"t": "txt", "v": str(valor)}
    if isinstance(valor, (int, float)):
        return {"t": "num", "v": float(valor)}
    if valor is None or (isinstance(valor, str) and not valor.strip()):
        return {"t": "vazio", "v": ""}
    return {"t": "txt", "v": str(valor).strip()}


def formatar(celula):
    """Como a célula aparece no relatório: data dd/mm/aaaa, número como percentual."""
    if celula["t"] == "num":
        return f"{round(celula['v'] * 100)}%"
    return celula["v"]


def _rotulo_valor(texto):
    if ":" not in texto:
        return texto, ""
    rotulo, _, valor = texto.partition(":")
    return rotulo.strip(), valor.strip()


def campos_cabecalho(cabecalho):
    """Separa "ENCARREGADO: Alan" em rótulo e valor, sem mudar o texto.
    "DATA INÍCIO: x  DATA ENTREGA: y" vem num campo só na planilha e vira dois."""
    campos = []
    for texto in cabecalho.get("campos", []):
        if texto.upper().startswith("DATA IN") and "DATA ENTREGA" in texto.upper():
            pos = texto.upper().index("DATA ENTREGA")
            campos.append(_rotulo_valor(texto[:pos].strip()))
            campos.append(_rotulo_valor(texto[pos:].strip()))
        else:
            campos.append(_rotulo_valor(texto))
    return campos


# ---------------------------------------------------------------- leitura

def ler_aba(ws):
    linha_cab = next((r for r in range(1, 25) if _texto(ws.cell(r, COL_B).value) == "ETAPA"), None)
    if linha_cab is None:
        return None

    cabecalho = {"obra": "", "campos": [], "status_numero": None, "status_texto": ""}
    for r in range(1, linha_cab):
        b = _texto(ws.cell(r, COL_B).value)
        if isinstance(b, str):
            if b.upper().startswith("OBRA") and not cabecalho["obra"]:
                cabecalho["obra"] = b
            elif b.upper().startswith(("ENCARREGADO", "PRAZO", "DATA IN")):
                cabecalho["campos"].append(b)
        for c in range(COL_B, COL_F + 1):
            if _texto(ws.cell(r, c).value) == "STATUS CRONOGRAMA":
                numero = ws.cell(r, c + 1).value
                if isinstance(numero, float) and numero.is_integer():
                    numero = int(numero)
                cabecalho["status_numero"] = numero
                cabecalho["status_texto"] = _texto(ws.cell(r, c + 2).value) or ""

    mescla, escondidas = {}, set()
    for m in ws.merged_cells.ranges:
        if m.min_col == COL_D and m.max_col <= COL_F:
            mescla[m.min_row] = (m.max_row - m.min_row + 1, m.max_col - m.min_col + 1)
            for r in range(m.min_row, m.max_row + 1):
                for c in range(m.min_col, m.max_col + 1):
                    if (r, c) != (m.min_row, m.min_col):
                        escondidas.add((r, c))

    linhas, avisos = [], []
    acima = _texto(ws.cell(linha_cab - 1, COL_B).value)
    if isinstance(acima, str) and "ETAPA" in acima.upper():
        linhas.append({"tipo": "secao", "texto": acima})

    achou_entrega = False
    for r in range(linha_cab + 1, ws.max_row + 1):
        b, c, d, e, f = (ws.cell(r, k).value for k in range(COL_B, COL_F + 1))
        b, c = _texto(b), _texto(c)
        if all(v in (None, "") for v in (b, c, d, e, f)):
            continue
        if b == "ETAPA":
            continue
        if c in (None, "") and isinstance(b, str) and "ETAPA" in b.upper():
            linhas.append({"tipo": "secao", "texto": b})
            continue

        celulas = []
        for col, valor in zip(COLUNAS_DATA, (d, e, f)):
            if (r, col) in escondidas:
                continue
            rowspan, colspan = mescla.get(r, (1, 1)) if col == COL_D else (1, 1)
            cel = _celula(valor)
            cel.update({"col": col, "rowspan": rowspan, "colspan": colspan})
            celulas.append(cel)
            if cel["t"] == "num" and not (0 <= cel["v"] <= 1):
                avisos.append(f"Linha {r}: percentual fora de 0% a 100% ({formatar(cel)}) em \"{c or ''}\".")

        fonte = ws.cell(r, COL_C).font
        if isinstance(b, float) and b.is_integer():
            b = int(b)
        linhas.append({
            "tipo": "item",
            "linha": r,
            "etapa": "" if b is None else str(b),
            "descricao": c if isinstance(c, str) else ("" if c is None else str(c)),
            "celulas": celulas,
            "principal": bool(fonte and fonte.b),
        })
        if isinstance(c, str) and c.upper().startswith("ENTREGA"):
            achou_entrega = True
            break

    if not achou_entrega:
        avisos.append("Não encontrei a linha \"ENTREGA\" no fim do cronograma.")
    if not cabecalho["obra"]:
        avisos.append("Não encontrei o nome da obra (linha que começa com \"OBRA\").")
    return {"cabecalho": cabecalho, "linhas": linhas, "avisos": avisos}


def ler_planilha(conteudo: bytes, nome_arquivo: str) -> dict:
    """Lê todas as abas. Devolve {"abas": {nome: dados}, "ignoradas": [nomes]}."""
    wb = carregar(conteudo, nome_arquivo)
    abas, ignoradas = {}, []
    for ws in wb.worksheets:
        if getattr(ws, "sheet_state", "visible") != "visible":
            continue
        dados = ler_aba(ws)
        if dados is None:
            ignoradas.append(ws.title)
        else:
            abas[ws.title] = dados
    if not abas:
        raise PlanilhaInvalida("Nenhuma aba com cronograma (coluna \"ETAPA\") foi encontrada nesse arquivo.")
    return {"abas": abas, "ignoradas": ignoradas}


# ---------------------------------------------------------------- apresentação

ROTULOS = {COL_D: "DATA INÍCIO", COL_E: "DATA TÉRMINO", COL_F: "TÉRMINO REAL"}


def _pct(v):
    return {"valor": v, "texto": f"{round(v * 100)}%", "largura": max(0.0, min(v, 1.0)) * 100}


def montar_blocos(linhas):
    """Agrupa as linhas em cartões de etapa, só para o visual.
    Uma etapa começa em cada linha em negrito, como está marcado na planilha."""
    blocos, atual = [], None
    for l in linhas:
        if l["tipo"] == "secao":
            blocos.append({"tipo": "secao", "texto": l["texto"]})
            atual = None
            continue
        datas, pct, rotulo, notas = {}, None, None, []
        for c in l["celulas"]:
            if c["t"] == "data":
                datas[c["col"]] = c["v"]
            elif c["t"] == "num":
                pct = c["v"]
            elif c["t"] == "txt" and c["col"] == COL_D and c["rowspan"] > 1:
                rotulo = c["v"]  # "EXECUTADO (%)" mesclado ao lado dos subitens
            elif c["t"] == "txt":
                notas.append(c["v"])  # anotação do engenheiro, sai como está
        if l["principal"]:
            atual = {
                "tipo": "etapa",
                "etapa": l["etapa"],
                "descricao": l["descricao"],
                "datas": [(ROTULOS[c], datas.get(c, "")) for c in COLUNAS_DATA] if datas else [],
                "pct": _pct(pct) if pct is not None else None,
                "rotulo": rotulo,
                "notas": notas,
                "itens": [],
            }
            blocos.append(atual)
            continue
        if atual is None:
            atual = {"tipo": "etapa", "etapa": "", "descricao": "", "datas": [], "pct": None, "rotulo": None, "notas": [], "itens": []}
            blocos.append(atual)
        if rotulo and not atual["rotulo"]:
            atual["rotulo"] = rotulo
        atual["itens"].append({
            "etapa": l["etapa"],
            "descricao": l["descricao"],
            "pct": _pct(pct) if pct is not None else None,
            "datas": [(ROTULOS[c], v) for c, v in sorted(datas.items())],
            "notas": notas,
        })

    for b in blocos:
        if b["tipo"] != "etapa":
            continue
        pcts = [i["pct"]["valor"] for i in b["itens"] if i["pct"]]
        if not pcts and b["pct"]:
            pcts = [b["pct"]["valor"]]
        if not pcts:
            estado = "neutro"
        elif all(p >= 1 for p in pcts):
            estado = "feito"
        elif any(p > 0 for p in pcts):
            estado = "andamento"
        else:
            estado = "aberto"
        if estado == "neutro" and any(v for r, v in b["datas"] if r == "TÉRMINO REAL"):
            estado = "feito"
        b["estado"] = estado
        b["ultima"] = b["descricao"].upper().startswith("ENTREGA")
        if b["ultima"]:
            b["datas"] = [(r, v) for r, v in b["datas"] if v]
    return blocos
