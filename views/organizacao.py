import plotly.graph_objects as go
import streamlit as st

from core import db
from core.crud import F, crud
from core.ui import SERIES, chart, kpi, kpi_row, page_header, pct, section

page_header("Sócios & Áreas", "Estrutura societária e áreas responsáveis pela execução da estratégia", "corporate_fare", "Direcionamento")

socios = db.query("SELECT * FROM pe_socios ORDER BY participacao DESC, nome")
areas = db.query("SELECT * FROM pe_areas ORDER BY nome")
ativos = socios[socios["ativo"].astype(bool)] if len(socios) else socios
total_part = float(ativos["participacao"].fillna(0).sum()) if len(ativos) else 0.0

kpi_row([
    kpi("Sócios ativos", str(len(ativos)), "handshake", "blue"),
    kpi("Participação distribuída", pct(total_part), "pie_chart",
        "green" if abs(total_part - 100) < 0.01 else "orange",
        "" if abs(total_part - 100) < 0.01 or not len(ativos) else "a soma deveria ser 100%"),
    kpi("Áreas", str(int(areas["ativo"].astype(bool).sum()) if len(areas) else 0), "lan", "teal"),
])

tab_s, tab_a = st.tabs([":material/handshake: Sócios", ":material/lan: Áreas"])

with tab_s:
    c1, c2 = st.columns([1.7, 1])
    with c1:
        crud("pe_socios", [
            F("nome", "Nome", required=True, width="medium"),
            F("cargo", "Cargo / papel"),
            F("participacao", "Participação (%)", "float", width="small"),
            F("email", "E-mail", "email"),
            F("telefone", "Telefone", list=False),
            F("ativo", "Ativo", "bool", width="small"),
            F("responsabilidades", "Responsabilidades no plano", "textarea", list=False),
        ], "Sócio", df=socios, search=["nome", "cargo"])
    with c2:
        section("Composição societária", "pie_chart")
        if len(ativos) and total_part > 0:
            fig = go.Figure(go.Pie(labels=ativos["nome"], values=ativos["participacao"].fillna(0), hole=.62,
                                   marker=dict(colors=SERIES, line=dict(color="#fff", width=2)),
                                   textinfo="percent", hovertemplate="%{label}: %{value:.2f}%<extra></extra>"))
            fig.update_layout(showlegend=True, legend=dict(orientation="v", x=1, y=.5))
            chart(fig, 300, key="pie_socios")
        else:
            st.info("Cadastre os sócios e suas participações para ver o gráfico.", icon=":material/info:")

with tab_a:
    crud("pe_areas", [
        F("nome", "Área", required=True, width="medium"),
        F("responsavel", "Responsável"),
        F("ativo", "Ativa", "bool", width="small"),
        F("descricao", "Descrição / escopo", "textarea", width="large"),
    ], "Área", df=areas, search=["nome", "responsavel"])
