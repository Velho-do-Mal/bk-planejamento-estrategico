import html

import plotly.graph_objects as go
import streamlit as st

from core import db
from core.crud import F, crud, opcoes, record_bar
from core.pe import EFEITO, ESCALA, PESTEL, TENDENCIA
from core.ui import chart, page_header, section

page_header("PESTEL", "Fatores macroambientais: político, econômico, social, tecnológico, ambiental e legal", "public", "Diagnóstico")

df = db.query("SELECT * FROM pe_pestel ORDER BY fator, relevancia DESC")
ICON = {"politico": "account_balance", "economico": "trending_up", "social": "diversity_3",
        "tecnologico": "memory", "ambiental": "eco", "legal": "gavel"}
COR_EF = {"positivo": "#10B981", "negativo": "#EF4444", "neutro": "#64748B"}
SETA = {"crescente": "↗", "estavel": "→", "decrescente": "↘"}

CAMPOS_PESTEL = [
    F("fator", "Fator", "select", options=PESTEL, default="economico", width="small"),
    F("descricao", "Descrição", "textarea", required=True, width="large"),
    F("efeito", "Efeito", "select", options=EFEITO, default="neutro", width="small"),
    F("relevancia", "Relevância", "select", options=ESCALA, default=3, width="small"),
    F("tendencia", "Tendência", "select", options=TENDENCIA, default="estavel", width="small"),
]

tab_v, tab_i = st.tabs([":material/dashboard: Panorama", ":material/list: Fatores"])

with tab_v:
    cards = []
    for k, label in PESTEL.items():
        itens = df[df["fator"] == k]
        lis = "".join(
            f'<li><span>{html.escape(str(r.descricao))}</span><b style="color:{COR_EF.get(r.efeito, "#64748B")}">'
            f'{SETA.get(r.tendencia, "")} {int(r.relevancia or 0)}</b></li>' for r in itens.itertuples()
        ) or '<li style="color:#94A3B8;background:transparent;box-shadow:none">Nenhum fator.</li>'
        cards.append(f'<div class="pe-quad" style="--fg:#1E3A8A;--bg:#F8FAFC;--line:#E2E8F0;min-height:150px">'
                     f'<div class="pe-quad-h"><span class="ms">{ICON[k]}</span>{label}<small>{len(itens)} fator(es)</small></div>'
                     f"<ul>{lis}</ul></div>")
    st.html('<div class="pe-grid pe-g3">' + "".join(cards) + "</div>")
    st.caption("Cor do número = efeito (verde positivo, vermelho negativo); número = relevância (1–5); seta = tendência.")
    if len(df):
        record_bar("pe_pestel", CAMPOS_PESTEL, "Fator PESTEL", opcoes(df.assign(f=df["fator"].map(PESTEL)), "f", "descricao"),
                   key="pestel_panorama", data=df, titulo="Editar ou excluir um fator")

    if len(df):
        section("Exposição por fator", "bar_chart")
        g = df.assign(peso=df["relevancia"].fillna(0)).groupby(["fator", "efeito"])["peso"].sum().reset_index()
        fig = go.Figure()
        for ef, cor in COR_EF.items():
            s = g[g["efeito"] == ef].set_index("fator")["peso"].reindex(list(PESTEL), fill_value=0)
            if ef == "negativo":
                s = -s
            fig.add_bar(x=[PESTEL[k] for k in PESTEL], y=s.values, name=EFEITO[ef], marker_color=cor)
        fig.update_layout(barmode="relative", yaxis_title="Relevância (negativos abaixo de zero)")
        chart(fig, 320, key="pestel_bar")

with tab_i:
    crud("pe_pestel", CAMPOS_PESTEL, "Fator PESTEL", df=df, search=["descricao"], filters=["fator", "efeito"], label_field="descricao")
