import html
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import db
from core.pe import (FAROL, FAROL_COLOR, PERSP_COLOR, PERSPECTIVAS, acoes_df, farol_indicadores, nivel_risco,
                     okrs_com_progresso, status_objetivos)
from core.ui import C, chart, dt, kpi, kpi_row, list_items, page_header, pct, section

cfg = db.get_config()
hoje = date.today()
page_header("Painel Estratégico", f"{cfg.get('empresa') or 'Kilovera'} · horizonte {cfg.get('horizonte_inicio', '')}–"
            f"{cfg.get('horizonte_fim', '')} · visão consolidada da execução do plano", "space_dashboard", "Visão geral")

if (cfg.get("visao") or "").strip():
    st.html(f'<div class="pe-box hl" style="margin-bottom:14px"><h4><span class="ms">visibility</span>Visão</h4>'
            f'<p>{html.escape(cfg["visao"])}</p></div>')

ano = hoje.year
obj = status_objetivos(ano)
far = farol_indicadores(ano)
okr, krs = okrs_com_progresso(f"{ano}-T{(hoje.month - 1) // 3 + 1}")
if not len(okr):
    okr, krs = okrs_com_progresso()
    okr = okr[okr["status"] != "cancelado"]
ac = acoes_df()
ac_val = ac[ac["status"] != "cancelado"]
rs = db.query("SELECT * FROM pe_riscos WHERE status IN ('aberto', 'materializado')")

com_dados = far[far["farol"] != "sem_dados"]
saude = (com_dados["farol"].map({"verde": 1, "amarelo": .5, "vermelho": 0}).mean() * 100) if len(com_dados) else None
criticos = sum(1 for p, i in zip(rs["probabilidade"], rs["impacto"]) if nivel_risco(p, i)[0] == "Crítico")

kpi_row([
    kpi("Saúde da estratégia", pct(saude, 0) if saude is not None else "—", "favorite",
        "green" if (saude or 0) >= 75 else "orange" if (saude or 0) >= 50 else "red", f"{len(com_dados)} KPIs com dados em {ano}"),
    kpi("Objetivos", str(len(obj)), "flag", "blue", f"{int((obj['farol'] == 'verde').sum())} no alvo"),
    kpi("Progresso OKRs", pct(okr["progresso"].mean() if len(okr) else 0, 0), "track_changes", "purple", f"{len(okr)} OKRs"),
    kpi("Ações atrasadas", str(int(ac["atrasada"].sum())), "alarm", "red" if ac["atrasada"].any() else "green",
        f"{len(ac_val)} ações no plano"),
    kpi("Riscos críticos", str(criticos), "crisis_alert", "red" if criticos else "green", f"{len(rs)} em aberto"),
])

if not (len(obj) or len(far) or len(ac)):
    st.info("Comece pela **Identidade Estratégica**, depois faça o **diagnóstico (SWOT/PESTEL)**, defina os "
            "**objetivos no Mapa Estratégico** e conecte **indicadores, OKRs e planos de ação**.", icon=":material/rocket_launch:")

c1, c2 = st.columns([1.25, 1])
with c1:
    section("Farol dos objetivos por perspectiva", "account_tree")
    fig = go.Figure()
    for fr in ["verde", "amarelo", "vermelho", "sem_dados"]:
        y = [int(((obj["perspectiva"] == k) & (obj["farol"] == fr)).sum()) for k in PERSPECTIVAS]
        fig.add_bar(y=list(PERSPECTIVAS.values()), x=y, name=FAROL[fr], orientation="h", marker_color=FAROL_COLOR[fr])
    fig.update_layout(barmode="stack", yaxis=dict(autorange="reversed"), xaxis_title="Objetivos")
    chart(fig, 280, key="p_farol_persp")
with c2:
    section("Indicadores", "speed")
    cont = far["farol"].value_counts()
    if len(far):
        fig = go.Figure(go.Pie(labels=[FAROL[k] for k in cont.index], values=cont.values, hole=.64,
                               marker=dict(colors=[FAROL_COLOR[k] for k in cont.index], line=dict(color="#fff", width=2)),
                               sort=False, textinfo="value"))
        fig.update_layout(annotations=[dict(text=f"<b>{len(far)}</b><br>KPIs", showarrow=False, font=dict(size=16))])
        chart(fig, 280, key="p_ind_pie")
    else:
        st.info("Nenhum indicador cadastrado.", icon=":material/info:")

c1, c2 = st.columns(2)
with c1:
    section("Indicadores críticos", "error")
    crit = far[far["farol"].isin(["vermelho", "amarelo"])].sort_values("atingimento").head(6)
    from core.pe import fmt_valor
    list_items([(r["nome"], f"{r['objetivo'] or 'sem objetivo'} · meta {fmt_valor(r['meta'], r['unidade'])}",
                 f"{r['atingimento'] * 100:.0f}%".replace(".", ","), FAROL_COLOR[r["farol"]]) for r in crit.to_dict("records")])
with c2:
    section("Próximas entregas e atrasos", "event")
    ab = ac[~ac["status"].isin(["concluido", "cancelado"]) & ac["fim"].notna()].sort_values("fim").head(6)
    list_items([(r["titulo"], f"{r['responsavel'] or 'sem responsável'} · {int(r['progresso'] or 0)}% concluído",
                 dt(r["fim"]), C["red"] if r["atrasada"] else C["muted"]) for r in ab.to_dict("records")])

c1, c2 = st.columns(2)
with c1:
    section("Progresso dos OKRs", "track_changes")
    if len(okr):
        o = okr.sort_values("progresso", ascending=True).tail(8)
        fig = go.Figure(go.Bar(x=o["progresso"], y=[t[:34] + ("…" if len(t) > 34 else "") for t in o["titulo"]], orientation="h",
                               marker_color=[C["green"] if p >= 70 else C["orange"] if p >= 40 else C["red"] for p in o["progresso"]],
                               text=[f"{p:.0f}%" for p in o["progresso"]], textposition="outside"))
        fig.update_layout(xaxis=dict(range=[0, 110], ticksuffix="%"))
        chart(fig, max(220, 40 * len(o) + 60), key="p_okr")
    else:
        st.info("Nenhum OKR cadastrado.", icon=":material/info:")
with c2:
    section("Ações por situação", "donut_large")
    if len(ac_val):
        lab = {"nao_iniciado": "Não iniciado", "em_andamento": "Em andamento", "atrasado": "Atrasadas",
               "concluido": "Concluídas", "suspenso": "Suspensas"}
        cor = {"nao_iniciado": C["gray"], "em_andamento": C["blue"], "atrasado": C["red"], "concluido": C["green"], "suspenso": C["orange"]}
        s = ac_val["situacao"].value_counts()
        fig = go.Figure(go.Pie(labels=[lab.get(k, k) for k in s.index], values=s.values, hole=.6, sort=False,
                               marker=dict(colors=[cor.get(k, C["gray"]) for k in s.index], line=dict(color="#fff", width=2))))
        chart(fig, 260, key="p_acoes")
    else:
        st.info("Nenhuma ação cadastrada.", icon=":material/info:")

reu = db.query("SELECT data, titulo, proxima FROM pe_reunioes ORDER BY data DESC")
if len(reu):
    r = reu.iloc[0]
    st.caption(f"Última reunião de análise: **{r['titulo']}** em {dt(r['data'])}"
               + (f" · próxima prevista para {dt(r['proxima'])}" if pd.notna(r["proxima"]) else ""))
