import html

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from core import db
from core.crud import F, crud, opcoes, record_bar
from core.pe import CAT_RISCO, ESCALA, RESPOSTA, STATUS_RISCO, nivel_risco
from core.ui import chart, kpi, kpi_row, page_header, section

page_header("Riscos Estratégicos", "Identificação, avaliação (probabilidade × impacto) e resposta aos riscos do plano", "gpp_maybe", "Execução")

df = db.query("SELECT r.*, o.titulo AS objetivo FROM pe_riscos r LEFT JOIN pe_objetivos o ON o.id = r.objetivo_id ORDER BY r.id")
df["score"] = df["probabilidade"].fillna(0).astype(int) * df["impacto"].fillna(0).astype(int)
df["nivel"] = [nivel_risco(p, i)[0] for p, i in zip(df["probabilidade"].fillna(0), df["impacto"].fillna(0))]
abertos = df[df["status"].isin(["aberto", "materializado"])]

kpi_row([
    kpi("Riscos mapeados", str(len(df)), "gpp_maybe", "blue"),
    kpi("Em aberto", str(len(abertos)), "report", "purple"),
    kpi("Críticos abertos", str(int((abertos["nivel"] == "Crítico").sum())), "crisis_alert", "red"),
    kpi("Exposição média", f"{abertos['score'].mean():.1f}".replace(".", ",") if len(abertos) else "0", "speed", "orange",
        "probabilidade × impacto (1–25)"),
])

CAMPOS_RISCO = [
    F("titulo", "Risco", required=True, full=True, width="large"),
    F("categoria", "Categoria", "select", options=CAT_RISCO, default="estrategico"),
    F("objetivo_id", "Objetivo afetado", "fk", fk="pe_objetivos", fk_label="titulo", list=False),
    F("probabilidade", "Probabilidade", "select", options=ESCALA, default=3, width="small"),
    F("impacto", "Impacto", "select", options=ESCALA, default=3, width="small"),
    F("nivel", "Nível", form=False, width="small"),
    F("resposta", "Resposta", "select", options=RESPOSTA, default="mitigar", width="small"),
    F("responsavel", "Responsável"),
    F("status", "Status", "select", options=STATUS_RISCO, default="aberto", width="small"),
    F("descricao", "Descrição / causa / consequência", "textarea", list=False),
    F("plano", "Plano de resposta", "textarea", list=False),
]

tab_m, tab_l = st.tabs([":material/grid_on: Matriz de riscos", ":material/list: Registro de riscos"])

with tab_m:
    c1, c2 = st.columns([1.3, 1])
    with c1:
        section("Matriz probabilidade × impacto (riscos em aberto)", "grid_on")
        z = np.array([[p * i for i in range(1, 6)] for p in range(1, 6)])
        cont = np.zeros((5, 5), dtype=int)
        nomes = [[[] for _ in range(5)] for _ in range(5)]
        for r in abertos.itertuples():
            p, i = int(r.probabilidade or 1), int(r.impacto or 1)
            cont[p - 1][i - 1] += 1
            nomes[p - 1][i - 1].append(str(r.titulo)[:40])
        txt = [[str(cont[p][i]) if cont[p][i] else "" for i in range(5)] for p in range(5)]
        hover = [["<br>".join(nomes[p][i]) or "—" for i in range(5)] for p in range(5)]
        fig = go.Figure(go.Heatmap(
            z=z, x=[1, 2, 3, 4, 5], y=[1, 2, 3, 4, 5], text=txt, texttemplate="<b>%{text}</b>", textfont=dict(size=18, color="#fff"),
            customdata=hover, hovertemplate="Prob. %{y} × Impacto %{x}<br>%{customdata}<extra></extra>",
            colorscale=[[0, "#10B981"], [0.15, "#10B981"], [0.16, "#F59E0B"], [0.32, "#F59E0B"], [0.33, "#F97316"],
                        [0.58, "#F97316"], [0.6, "#EF4444"], [1, "#B91C1C"]],
            showscale=False, xgap=3, ygap=3))
        fig.update_layout(xaxis=dict(title="Impacto", dtick=1), yaxis=dict(title="Probabilidade", dtick=1))
        chart(fig, 380, key="heat_riscos")
        st.caption("Baixo < 4 · Médio 4–7 · Alto 8–14 · Crítico ≥ 15")
    with c2:
        section("Top riscos em aberto", "priority_high")
        top = abertos.sort_values("score", ascending=False).head(8)
        if not len(top):
            st.info("Nenhum risco em aberto.", icon=":material/check_circle:")
        for r in top.itertuples():
            nv, cor = nivel_risco(r.probabilidade, r.impacto)
            st.html(f'<div class="bk-card" style="border-left:4px solid {cor}"><div class="bk-card-t">{html.escape(str(r.titulo))}</div>'
                    f'<div class="bk-card-s">{nv} · score {r.score} · {RESPOSTA.get(r.resposta, "")} · {html.escape(str(r.responsavel or "sem responsável"))}</div></div>')

    if len(df):
        record_bar("pe_riscos", CAMPOS_RISCO, "Risco", opcoes(df.assign(n=df["nivel"]), "titulo", "n"),
                   key="riscos_matriz", data=df, titulo="Editar ou excluir um risco")

with tab_l:
    crud("pe_riscos", CAMPOS_RISCO, "Risco", df=df, search=["titulo", "responsavel"], filters=["categoria", "status"], label_field="titulo")
