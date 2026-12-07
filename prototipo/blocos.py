"""Agrupa as linhas da planilha em blocos para o visual do PDF.

Só reorganiza a apresentação: textos, números e ordem continuam os da planilha.
Uma etapa começa em cada linha em negrito (como está marcado na planilha)
e reúne as linhas seguintes até a próxima em negrito.
"""
import datetime as dt

from leitor_planilha import formatar

COL_D, COL_E, COL_F = 4, 5, 6
ROTULOS = {COL_D: "DATA INÍCIO", COL_E: "DATA TÉRMINO", COL_F: "TÉRMINO REAL"}


def _celulas(linha):
    datas, pct, rotulo = {}, None, None
    for c in linha["celulas"]:
        v = c["valor"]
        if isinstance(v, dt.datetime):
            datas[c["col"]] = formatar(v)
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            pct = v
        elif isinstance(v, str) and v.strip():
            rotulo = v.strip()
    return datas, pct, rotulo


def _estado(pcts):
    if not pcts:
        return "neutro"
    if all(p >= 1 for p in pcts):
        return "feito"
    if any(p > 0 for p in pcts):
        return "andamento"
    return "aberto"


def montar(linhas):
    blocos, atual, rotulo_pendente = [], None, None
    for l in linhas:
        if l["tipo"] == "secao":
            blocos.append({"tipo": "secao", "texto": l["texto"]})
            atual = None
            continue
        datas, pct, rotulo = _celulas(l)
        if l["principal"]:
            atual = {
                "tipo": "etapa",
                "etapa": l["etapa"],
                "descricao": l["descricao"] or "",
                "datas": [(ROTULOS[c], datas.get(c, "")) for c in (COL_D, COL_E, COL_F)] if datas else [],
                "pct": pct,
                "rotulo": rotulo,
                "itens": [],
            }
            blocos.append(atual)
            continue
        item = {
            "etapa": l["etapa"],
            "descricao": l["descricao"] or "",
            "pct": pct,
            "datas": [(ROTULOS[c], v) for c, v in sorted(datas.items())],
        }
        if atual is None:
            atual = {"tipo": "etapa", "etapa": None, "descricao": "", "datas": [], "pct": None,
                     "rotulo": None, "itens": []}
            blocos.append(atual)
        if rotulo and not atual["rotulo"]:
            atual["rotulo"] = rotulo
        atual["itens"].append(item)

    for b in blocos:
        if b["tipo"] == "etapa":
            pcts = [i["pct"] for i in b["itens"] if i["pct"] is not None]
            if not pcts and b["pct"] is not None:
                pcts = [b["pct"]]
            b["estado"] = _estado(pcts)
            if b["estado"] == "neutro" and any(v for r, v in b["datas"] if r == "TÉRMINO REAL"):
                b["estado"] = "feito"
            b["ultima"] = (b["descricao"] or "").upper().startswith("ENTREGA")
    return blocos
