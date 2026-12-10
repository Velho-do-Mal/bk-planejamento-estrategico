import html
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from core import db
from core.crud import F, crud, opcoes, record_bar
from core.pe import PRIORIDADE, STATUS_ACAO, acoes_df
from core.ui import C, brl, chart, dt, kpi, kpi_row, page_header, pct

page_header("Planos de Ação", "Iniciativas no formato 5W2H, com cronograma e acompanhamento", "checklist", "Execução")

df = acoes_df()
abertas = df[~df["status"].isin(["concluido", "cancelado"])]
validas = df[df["status"] != "cancelado"]
kpi_row([
    kpi("Ações", str(len(validas)), "checklist", "blue"),
    kpi("Em aberto", str(len(abertas)), "pending_actions", "purple"),
    kpi("Atrasadas", str(int(df["atrasada"].sum())), "alarm", "red" if df["atrasada"].any() else "green"),
    kpi("Concluídas", pct((df["status"] == "concluido").sum() / len(validas) * 100 if len(validas) else 0, 0), "task_alt", "green"),
    kpi("Investimento previsto", brl(validas["custo"].fillna(0).sum()), "payments", "teal"),
])

def _antes_salvar_acao(v: dict, rid) -> dict:
    return {**v, "progresso": 100 if v.get("status") == "concluido" else v.get("progresso", 0)}


CAMPOS_ACAO = [
    F("titulo", "O quê (What)", required=True, full=True, width="large"),
    F("porque", "Por quê (Why)", "textarea", list=False),
    F("objetivo_id", "Objetivo estratégico", "fk", fk="pe_objetivos", fk_label="titulo", list=False),
    F("area_id", "Área", "fk", fk="pe_areas"),
    F("responsavel", "Quem (Who)"),
    F("onde", "Onde (Where)", list=False),
    F("inicio", "Início", "date", default="today"),
    F("fim", "Prazo (When)", "date"),
    F("como", "Como (How)", "textarea", list=False),
    F("custo", "Quanto (How much)", "money"),
    F("prioridade", "Prioridade", "select", options=PRIORIDADE, default="media", width="small"),
    F("status", "Status", "select", options=STATUS_ACAO, default="nao_iniciado"),
    F("progresso", "Progresso", "pct"),
    F("situacao_txt", "Situação", form=False, width="small"),
]

tab_l, tab_k, tab_g = st.tabs([":material/list: Lista 5W2H", ":material/view_kanban: Quadro", ":material/view_timeline: Cronograma"])

with tab_l:
    crud("pe_acoes", CAMPOS_ACAO, "Ação", df=df.assign(situacao_txt=df["atrasada"].map({True: "⚠ Atrasada", False: ""})),
        search=["titulo", "responsavel", "porque"], filters=["status", "prioridade", "area_id"], label_field="titulo",
        before_save=_antes_salvar_acao)

with tab_k:
    cols = st.columns(4)
    grupos = [("nao_iniciado", "Não iniciado", C["gray"]), ("em_andamento", "Em andamento", C["blue"]),
              ("atrasado", "Atrasadas", C["red"]), ("concluido", "Concluído", C["green"])]
    for col, (k, label, cor) in zip(cols, grupos):
        itens = df[df["situacao"] == k]
        col.html(f'<div class="bk-col-h" style="border-top:3px solid {cor}">{label} <span style="color:#94A3B8">({len(itens)})</span></div>')
        cards = "".join(
            f'<div class="bk-card"><div class="bk-card-t">{html.escape(str(r["titulo"]))}</div>'
            f'<div class="bk-card-s">{html.escape(str(r["responsavel"] or "sem responsável"))}'
            f'{" · prazo " + dt(r["fim"]) if pd.notna(r["fim"]) else ""}</div>'
            + ("" if k == "concluido" else
               f'<div class="bk-prog" style="margin-top:6px"><div style="width:{int(r["progresso"] or 0)}%"></div></div>')
            + "</div>"
            for r in itens.head(40).to_dict("records")) if len(itens) else '<div class="bk-empty">—</div>'
        col.html(cards)
    if len(df):
        record_bar("pe_acoes", CAMPOS_ACAO, "Ação", opcoes(df.assign(s=df["situacao"].map({**STATUS_ACAO, "atrasado": "Atrasada"})), "titulo", "s"),
                   key="acoes_quadro", data=df, before_save=_antes_salvar_acao, titulo="Editar ou excluir uma ação")

with tab_g:
    g = df[df["inicio"].notna() & df["fim"].notna() & (df["status"] != "cancelado")].copy()
    if not len(g):
        st.info("Informe início e prazo nas ações para montar o cronograma.", icon=":material/info:")
    else:
        g["Situação"] = g["situacao"].map({**STATUS_ACAO, "atrasado": "Atrasada"})
        g["fim_plot"] = g["fim"] + pd.Timedelta(days=1)
        g["rotulo"] = g["titulo"].str.slice(0, 50)
        fig = px.timeline(g, x_start="inicio", x_end="fim_plot", y="rotulo", color="Situação",
                          color_discrete_map={"Não iniciado": C["gray"], "Em andamento": C["blue"], "Atrasada": C["red"],
                                              "Concluído": C["green"], "Suspenso": C["orange"]},
                          hover_data={"responsavel": True, "progresso": True, "fim_plot": False, "rotulo": False})
        fig.update_yaxes(autorange="reversed", title=None)
        fig.add_vline(x=pd.Timestamp(date.today()).timestamp() * 1000, line_dash="dot", line_color=C["red"])
        chart(fig, max(260, 34 * len(g) + 90), key="gantt_acoes")
        st.caption("Linha vermelha pontilhada = hoje.")
