from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import db
from core.crud import F, crud, opcoes, record_bar
from core.pe import (ACUMULO, atingimento, farol_de, FAROL, FAROL_COLOR, FREQUENCIA, MESES_ABREV, PERSPECTIVAS, POLARIDADE, UNIDADES,
                     farol_indicadores, fmt_valor)
from core.ui import C, chart, kpi, kpi_row, page_header, section, typed

page_header("Indicadores & Metas", "KPIs do plano com metas mensais, realizado e farol de desempenho", "speed", "Estratégia")

c1, c2, _ = st.columns([1, 1, 3])
ano = int(c1.number_input("Ano", 2000, 2100, date.today().year, step=1, key="ind_ano"))
mes_ref = c2.selectbox("Acumulado até", list(range(1, 13)), index=(date.today().month - 1) if ano == date.today().year else 11,
                       format_func=lambda m: MESES_ABREV[m - 1], key="ind_mes")
far = farol_indicadores(ano, mes_ref)
cont = far["farol"].value_counts() if len(far) else pd.Series(dtype=int)

kpi_row([
    kpi("Indicadores ativos", str(len(far)), "speed", "blue"),
    kpi("No alvo", str(int(cont.get("verde", 0))), "check_circle", "green"),
    kpi("Atenção", str(int(cont.get("amarelo", 0))), "error", "orange"),
    kpi("Críticos", str(int(cont.get("vermelho", 0))), "cancel", "red"),
    kpi("Sem dados", str(int(cont.get("sem_dados", 0))), "help", "gray"),
])

CAMPOS_IND = [
    F("nome", "Indicador", required=True, full=True, width="large"),
    F("objetivo_id", "Objetivo estratégico", "fk", fk="pe_objetivos", fk_label="titulo"),
    F("area_id", "Área", "fk", fk="pe_areas"),
    F("unidade", "Unidade", "select", options=UNIDADES, default="%", width="small"),
    F("polaridade", "Polaridade", "select", options=POLARIDADE, default="maior"),
    F("frequencia", "Frequência", "select", options=FREQUENCIA, default="mensal", list=False),
    F("acumulo", "Consolidação no ano", "select", options=ACUMULO, default="ultimo", list=False),
    F("linha_base", "Linha de base", "float", list=False),
    F("meta_anual", "Meta anual", "float"),
    F("tolerancia", "Tolerância p/ amarelo (%)", "float", default=10, list=False,
      help="Quanto abaixo da meta (em %) o indicador ainda fica amarelo."),
    F("responsavel", "Responsável"),
    F("fonte", "Fonte do dado", list=False),
    F("ativo", "Ativo", "bool", width="small"),
    F("formula", "Fórmula / definição", "textarea", list=False),
]

tab_p, tab_l, tab_c = st.tabs([":material/monitoring: Scorecard", ":material/edit_calendar: Lançamentos mensais",
                               ":material/tune: Cadastro de indicadores"])

with tab_p:
    if not len(far):
        st.info("Cadastre indicadores na aba **Cadastro de indicadores**.", icon=":material/info:")
    else:
        tbl = pd.DataFrame({
            "Farol": far["farol"].map({"verde": "🟢", "amarelo": "🟡", "vermelho": "🔴", "sem_dados": "⚪"}),
            "Indicador": far["nome"],
            "Perspectiva": far["perspectiva"].map(PERSPECTIVAS).fillna("—"),
            "Objetivo": far["objetivo"].fillna("—"),
            "Realizado": [fmt_valor(v, u) for v, u in zip(far["realizado"], far["unidade"])],
            "Meta": [fmt_valor(v, u) for v, u in zip(far["meta"], far["unidade"])],
            "Atingimento": (far["atingimento"] * 100).clip(upper=150),
            "Polaridade": far["polaridade"].map({"maior": "↑", "menor": "↓"}),
            "Último mês": far["ultimo_mes"].map(lambda m: MESES_ABREV[int(m) - 1] if pd.notna(m) else "—"),
            "Responsável": far["responsavel"].fillna(""),
        })
        ev = st.dataframe(tbl, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                          key="df_scorecard", height=min(38 + 35 * len(tbl), 460),
                          column_config={
                              "Farol": st.column_config.TextColumn(width="small"),
                              "Atingimento": st.column_config.ProgressColumn(min_value=0, max_value=150, format="%.0f%%"),
                              "Polaridade": st.column_config.TextColumn("Pol.", width="small"),
                          })
        sel = (ev.get("selection") if isinstance(ev, dict) else getattr(ev, "selection", None)) or {}
        rows = list(sel.get("rows", []) if isinstance(sel, dict) else getattr(sel, "rows", []))
        idx = rows[0] if rows and rows[0] < len(far) else 0
        r = far.iloc[idx]
        st.caption("Selecione uma linha para ver a evolução mensal do indicador.")

        section(f"Evolução · {r['nome']}", "show_chart")
        v = db.query("SELECT mes, meta, realizado FROM pe_indicador_valores WHERE indicador_id = :i AND ano = :a ORDER BY mes",
                     {"i": int(r["id"]), "a": ano}).set_index("mes").reindex(range(1, 13))
        fig = go.Figure()
        cores = []
        for m in range(1, 13):
            fr = farol_de(atingimento(v.loc[m, "realizado"], v.loc[m, "meta"], r["polaridade"]), r["tolerancia"])
            cores.append(FAROL_COLOR[fr])
        fig.add_bar(x=MESES_ABREV, y=v["realizado"], name="Realizado", marker_color=cores,
                    hovertemplate="%{x}: %{y:,.2f}<extra>Realizado</extra>")
        fig.add_scatter(x=MESES_ABREV, y=v["meta"], name="Meta", mode="lines+markers",
                        line=dict(color=C["ink"], width=2, dash="dot"), hovertemplate="%{x}: %{y:,.2f}<extra>Meta</extra>")
        if pd.notna(r.get("linha_base")):
            fig.add_hline(y=float(r["linha_base"]), line_dash="dash", line_color=C["gray"],
                          annotation_text="Linha de base", annotation_position="top left")
        fig.update_layout(yaxis_title=UNIDADES.get(r["unidade"], r["unidade"] or ""), bargap=.35)
        chart(fig, 320, key="ind_evol")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Realizado (acum.)", fmt_valor(r["realizado"], r["unidade"]))
        m2.metric("Meta (acum.)", fmt_valor(r["meta"], r["unidade"]))
        m3.metric("Atingimento", "—" if pd.isna(r["atingimento"]) else f"{r['atingimento'] * 100:.1f}%".replace(".", ","))
        m4.metric("Farol", FAROL[r["farol"]])
        if r.get("formula"):
            st.caption(f"**Fórmula:** {r['formula']}" + (f" · **Fonte:** {r['fonte']}" if r.get("fonte") else ""))

    ind_all = db.query("SELECT * FROM pe_indicadores ORDER BY nome")
    if len(ind_all):
        record_bar("pe_indicadores", CAMPOS_IND, "Indicador", opcoes(ind_all, "nome"), key="ind_score", data=ind_all,
                   on_delete=lambda rid: db.delete_where("pe_indicador_valores", indicador_id=rid),
                   titulo="Editar ou excluir um indicador")

with tab_l:
    inds = db.options("pe_indicadores", "nome", "ativo = TRUE" if not db.is_sqlite() else "ativo = 1")
    if not inds:
        st.info("Nenhum indicador ativo cadastrado.", icon=":material/info:")
    else:
        c1, c2 = st.columns([3, 1])
        iid = c1.selectbox("Indicador", list(inds), format_func=inds.get, key="lan_ind")
        info = db.get_row("pe_indicadores", iid) or {}
        c2.text_input("Unidade · polaridade", f"{info.get('unidade') or '—'} · {POLARIDADE.get(info.get('polaridade'), '')}",
                      disabled=True)
        atual = db.query("SELECT mes, meta, realizado, comentario FROM pe_indicador_valores WHERE indicador_id = :i AND ano = :a",
                         {"i": int(iid), "a": ano}).set_index("mes")
        base = pd.DataFrame({"mes": range(1, 13)}).set_index("mes").join(atual).reset_index()
        base.insert(1, "Mês", [MESES_ABREV[m - 1] for m in base["mes"]])
        base = typed(base, text=["comentario"], num=["meta", "realizado"])

        b1, b2, _ = st.columns([1.3, 1.3, 3])
        if b1.button("Distribuir meta anual", icon=":material/call_split:", width="stretch",
                     disabled=info.get("meta_anual") is None,
                     help="Preenche a meta de todos os meses a partir da meta anual (soma ÷ 12 ou valor constante)."):
            ma = float(info["meta_anual"])
            meta_m = ma / 12 if info.get("acumulo") == "soma" else ma
            rows = [{"indicador_id": iid, "ano": ano, "mes": m,
                     "meta": round(meta_m, 4),
                     "realizado": None if pd.isna(base.loc[m - 1, "realizado"]) else float(base.loc[m - 1, "realizado"]),
                     "comentario": base.loc[m - 1, "comentario"] or ""} for m in range(1, 13)]
            db.delete_where("pe_indicador_valores", indicador_id=iid, ano=ano)
            db.insert_many("pe_indicador_valores", rows)
            st.session_state["_toast"] = "Metas mensais distribuídas."
            st.rerun()

        ed = st.data_editor(base, hide_index=True, width="stretch", key=f"ed_ind_{iid}_{ano}", num_rows="fixed",
                            disabled=["mes", "Mês"], column_order=["Mês", "meta", "realizado", "comentario"],
                            column_config={
                                "meta": st.column_config.NumberColumn("Meta", format="localized"),
                                "realizado": st.column_config.NumberColumn("Realizado", format="localized"),
                                "comentario": st.column_config.TextColumn("Comentário / análise", width="large"),
                            })
        if b2.button("Salvar lançamentos", type="primary", icon=":material/save:", width="stretch"):
            rows = []
            for rec in ed.to_dict("records"):
                meta = None if pd.isna(rec["meta"]) else float(rec["meta"])
                real = None if pd.isna(rec["realizado"]) else float(rec["realizado"])
                com = (rec.get("comentario") or "").strip()
                if meta is not None or real is not None or com:
                    rows.append({"indicador_id": iid, "ano": ano, "mes": int(rec["mes"]), "meta": meta,
                                 "realizado": real, "comentario": com[:400]})
            db.delete_where("pe_indicador_valores", indicador_id=iid, ano=ano)
            db.insert_many("pe_indicador_valores", rows)
            st.session_state["_toast"] = f"{len(rows)} mês(es) salvos."
            st.rerun()
        st.caption("Edite meta e realizado diretamente na tabela e clique em **Salvar lançamentos**.")

with tab_c:
    crud("pe_indicadores", CAMPOS_IND, "Indicador", order="nome", search=["nome", "responsavel"], filters=["unidade"], key="cad_ind",
        on_delete=lambda rid: db.delete_where("pe_indicador_valores", indicador_id=rid))
