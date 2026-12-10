import html
from datetime import date

import streamlit as st

from core import db
from core.crud import F, crud, opcoes, record_bar
from core.pe import FAROL, FAROL_COLOR, PERSP_COLOR, PERSP_ICON, PERSPECTIVAS, STATUS_OBJ, status_objetivos
from core.ui import page_header

page_header("Mapa Estratégico", "Objetivos organizados nas quatro perspectivas do Balanced Scorecard", "account_tree", "Estratégia")

c1, c2 = st.columns([1, 4])
ano = c1.number_input("Ano de referência", 2000, 2100, date.today().year, step=1, key="mapa_ano")
st_obj = status_objetivos(int(ano))

def _codigo(values: dict, rid):
    if not (values.get("codigo") or "").strip():
        pref = {"financeira": "F", "clientes": "C", "processos": "P", "aprendizado": "A"}[values["perspectiva"]]
        n = db.scalar("SELECT COUNT(*) FROM pe_objetivos WHERE perspectiva = :p", {"p": values["perspectiva"]}) or 0
        values["codigo"] = f"{pref}{int(n) + (0 if rid else 1)}"
    return values


CAMPOS_OBJ = [
    F("codigo", "Código", width="small", help="Deixe em branco para gerar automaticamente (F1, C2…)."),
    F("titulo", "Objetivo", required=True, full=True, width="large"),
    F("perspectiva", "Perspectiva", "select", options=PERSPECTIVAS, default="financeira"),
    F("pilar_id", "Pilar", "fk", fk="pe_pilares"),
    F("area_id", "Área", "fk", fk="pe_areas"),
    F("responsavel", "Responsável"),
    F("peso", "Peso", "int", default=1, width="small", list=False),
    F("prazo", "Prazo", "date"),
    F("status", "Status", "select", options=STATUS_OBJ, default="em_andamento"),
    F("descricao", "Descrição", "textarea", list=False),
    F("farol_txt", "Farol", form=False, width="small"),
]

tab_m, tab_o = st.tabs([":material/account_tree: Mapa", ":material/list: Objetivos"])

with tab_m:
    if not len(st_obj):
        st.info("Cadastre objetivos estratégicos na aba **Objetivos** para montar o mapa.", icon=":material/info:")
    rows = []
    for k, label in PERSPECTIVAS.items():
        acc = PERSP_COLOR[k]
        objs = st_obj[st_obj["perspectiva"] == k]
        cards = "".join(
            f'<div class="pe-obj" style="--far:{FAROL_COLOR[r["farol"]]};--acc:{acc}">'
            f'<div class="c">{html.escape(str(r["codigo"] or ""))}</div>'
            f'<div class="t">{html.escape(str(r["titulo"]))}</div>'
            f'<div class="m"><span><span class="pe-dot" style="--c:{FAROL_COLOR[r["farol"]]}"></span>{FAROL[r["farol"]]}</span>'
            f'<span>{r["n_indicadores"]} KPI · {r["n_acoes"]} ações</span>'
            + (f'<span>{html.escape(str(r["responsavel"]))}</span>' if r["responsavel"] else "")
            + "</div></div>"
            for r in objs.to_dict("records")
        ) or '<div class="pe-none">Nenhum objetivo nesta perspectiva.</div>'
        rows.append(f'<div class="pe-row" style="--acc:{acc};--accl:{acc}12"><div class="pe-row-h">'
                    f'<span class="ms" style="font-family:\'Material Symbols Rounded\'">{PERSP_ICON[k]}</span>'
                    f"<b>{label}</b><small>{len(objs)} objetivo(s)</small></div>"
                    f'<div class="pe-row-b">{cards}</div></div>')
    st.html('<div class="pe-map">' + "".join(rows) + "</div>")
    leg = " ".join(f'<span style="margin-right:14px;font-size:.8rem;color:#475569"><span class="pe-dot" style="--c:{c}"></span>{FAROL[k]}</span>'
                   for k, c in FAROL_COLOR.items())
    st.html(f'<div style="margin-top:10px">{leg}</div>')
    st.caption("O farol de cada objetivo consolida os indicadores vinculados no ano de referência "
               "(média de verde = 1, amarelo = 0,5, vermelho = 0).")

    if len(st_obj):
        record_bar("pe_objetivos", CAMPOS_OBJ, "Objetivo", opcoes(st_obj, "codigo", "titulo"), key="mapa_obj", data=st_obj,
                   before_save=_codigo, titulo="Editar ou excluir um objetivo")

with tab_o:
    crud("pe_objetivos", CAMPOS_OBJ, "Objetivo", df=st_obj.assign(farol_txt=st_obj["farol"].map(FAROL)), search=["titulo", "codigo", "responsavel"],
        filters=["perspectiva", "status"], label_field="titulo", before_save=_codigo)
