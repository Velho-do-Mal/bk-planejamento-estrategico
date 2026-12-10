import html

import streamlit as st

from core import db
from core.crud import F, crud, opcoes, record_bar
from core.pe import ESCALA, SWOT, SWOT_META, TOWS
from core.ui import page_header, section

page_header("SWOT & TOWS", "Diagnóstico interno e externo e estratégias cruzadas", "grid_view", "Diagnóstico")

sw = db.query("SELECT s.*, a.nome AS area FROM pe_swot s LEFT JOIN pe_areas a ON a.id = s.area_id ORDER BY s.impacto DESC, s.id")


def _quad(tipo: str) -> str:
    titulo, sub, fg, bg, icon = SWOT_META[tipo]
    itens = sw[sw["tipo"] == tipo]
    lis = "".join(f'<li><span>{html.escape(str(r.descricao))}</span><b title="Impacto">● {int(r.impacto or 0)}</b></li>'
                  for r in itens.itertuples()) or '<li style="color:#94A3B8;background:transparent;box-shadow:none">Nenhum item.</li>'
    return (f'<div class="pe-quad" style="--fg:{fg};--bg:{bg};--line:{fg}33"><div class="pe-quad-h">'
            f'<span class="ms">{icon}</span>{titulo} ({len(itens)})<small>{sub}</small></div><ul>{lis}</ul></div>')


CAMPOS_SWOT = [
    F("tipo", "Quadrante", "select", options=SWOT, default="forca", width="small"),
    F("descricao", "Descrição", "textarea", required=True, width="large"),
    F("impacto", "Impacto", "select", options=ESCALA, default=3, width="small"),
    F("area_id", "Área relacionada", "fk", fk="pe_areas"),
]

tab_m, tab_i, tab_t = st.tabs([":material/grid_view: Matriz SWOT", ":material/list: Itens", ":material/join_inner: Matriz TOWS"])

with tab_m:
    st.html('<div class="pe-grid pe-g2">' + _quad("forca") + _quad("fraqueza") + "</div>")
    st.html('<div class="pe-grid pe-g2" style="margin-top:12px">' + _quad("oportunidade") + _quad("ameaca") + "</div>")
    if len(sw):
        record_bar("pe_swot", CAMPOS_SWOT, "Item SWOT", opcoes(sw.assign(q=sw["tipo"].map(SWOT)), "q", "descricao"),
                   key="swot_matriz", data=sw, titulo="Editar ou excluir um item da matriz")
    if len(sw):
        f, w = sw[sw.tipo == "forca"].impacto.sum(), sw[sw.tipo == "fraqueza"].impacto.sum()
        o, t = sw[sw.tipo == "oportunidade"].impacto.sum(), sw[sw.tipo == "ameaca"].impacto.sum()
        interno, externo = int(f - w), int(o - t)
        if interno >= 0 and externo >= 0:
            post = ("Desenvolvimento (SO)", "Usar forças para capturar oportunidades: crescer, expandir, inovar.")
        elif interno >= 0:
            post = ("Manutenção (ST)", "Usar forças para neutralizar ameaças: diversificar, proteger posição.")
        elif externo >= 0:
            post = ("Crescimento (WO)", "Superar fraquezas aproveitando oportunidades: investir em capacidades.")
        else:
            post = ("Sobrevivência (WT)", "Reduzir fraquezas e evitar ameaças: reestruturar, focar o essencial.")
        section("Postura estratégica sugerida", "explore")
        c1, c2, c3 = st.columns(3)
        c1.metric("Saldo interno (forças − fraquezas)", interno)
        c2.metric("Saldo externo (oportunidades − ameaças)", externo)
        c3.metric("Postura", post[0])
        st.caption(post[1] + " Saldo calculado pela soma dos impactos (1 a 5) de cada quadrante.")

with tab_i:
    crud("pe_swot", CAMPOS_SWOT, "Item SWOT", df=sw, search=["descricao"], filters=["tipo"], label_field="descricao", order="id")

with tab_t:
    st.caption("Cruze os quadrantes para gerar estratégias. Vincule cada estratégia a um objetivo do mapa estratégico.")
    tw = db.query("SELECT * FROM pe_tows ORDER BY quadrante, id")
    cols = st.columns(4)
    cores = {"SO": "#10B981", "ST": "#2563EB", "WO": "#F59E0B", "WT": "#EF4444"}
    for col, (q, label) in zip(cols, TOWS.items()):
        itens = tw[tw["quadrante"] == q]
        lis = "".join(f"<li><span>{html.escape(str(d))}</span></li>" for d in itens["descricao"]) or \
            '<li style="color:#94A3B8;background:transparent;box-shadow:none">—</li>'
        col.html(f'<div class="pe-quad" style="--fg:{cores[q]};--bg:{cores[q]}0F;--line:{cores[q]}33;min-height:140px">'
                 f'<div class="pe-quad-h">{label.split("·")[0]}<small>{label.split("·")[1].strip()}</small></div><ul>{lis}</ul></div>')
    st.write("")
    crud("pe_tows", [
        F("quadrante", "Quadrante", "select", options=TOWS, default="SO", width="medium"),
        F("descricao", "Estratégia", "textarea", required=True, width="large"),
        F("objetivo_id", "Objetivo vinculado", "fk", fk="pe_objetivos", fk_label="titulo"),
    ], "Estratégia TOWS", df=tw, search=["descricao"], filters=["quadrante"], label_field="descricao", key="tows")
