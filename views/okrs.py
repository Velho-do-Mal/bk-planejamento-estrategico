import html
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import db
from core.crud import F, confirm_delete, crud, record_bar
from core.crud import opcoes as rotulos
from core.pe import CONFIANCA, STATUS_OKR, okrs_com_progresso, progresso_kr
from core.ui import C, badge, chart, kpi, kpi_row, page_header, pct, progress_html, section, typed

page_header("OKRs", "Objetivos e resultados-chave por ciclo, conectados ao mapa estratégico", "track_changes", "Estratégia")

todos, krs_all = okrs_com_progresso()
ciclos = sorted(todos["ciclo"].dropna().unique().tolist(), reverse=True)
hoje = date.today()
ciclo_atual = f"{hoje.year}-T{(hoje.month - 1) // 3 + 1}"

c1, _ = st.columns([1.2, 4])
opcoes = ["Todos"] + ciclos
ciclo = c1.selectbox("Ciclo", opcoes, index=opcoes.index(ciclo_atual) if ciclo_atual in opcoes else 0, key="okr_ciclo")
okr = todos if ciclo == "Todos" else todos[todos["ciclo"] == ciclo]
ativos = okr[okr["status"] != "cancelado"]
krs = krs_all[krs_all["okr_id"].isin(okr["id"])] if len(krs_all) else krs_all

kpi_row([
    kpi("OKRs no ciclo", str(len(ativos)), "track_changes", "blue"),
    kpi("Resultados-chave", str(len(krs)), "key", "purple"),
    kpi("Progresso médio", pct(float(ativos["progresso"].mean()) if len(ativos) else 0, 0), "trending_up", "teal"),
    kpi("KRs com baixa confiança", str(int((krs["confianca"] == "baixa").sum()) if len(krs) else 0), "sentiment_dissatisfied", "red"),
])

sugest = sorted(set(ciclos + [ciclo_atual, f"{hoje.year}", f"{hoje.year + 1}-T1"]), reverse=True)
CAMPOS_OKR = [
    F("titulo", "Objetivo (O)", required=True, full=True, width="large"),
    F("ciclo", "Ciclo", required=True, default=ciclo_atual, width="small",
      help=f"Ex.: {ciclo_atual} (trimestre) ou {hoje.year} (anual). Ciclos usados: {', '.join(sugest[:6])}"),
    F("status", "Status", "select", options=STATUS_OKR, default="em_andamento"),
    F("objetivo_id", "Objetivo estratégico (BSC)", "fk", fk="pe_objetivos", fk_label="titulo"),
    F("area_id", "Área", "fk", fk="pe_areas"),
    F("responsavel", "Responsável"),
    F("descricao", "Contexto", "textarea", list=False),
    F("progresso", "Progresso", "pct", form=False),
]

tab_v, tab_o, tab_k = st.tabs([":material/view_agenda: Acompanhamento", ":material/list: OKRs", ":material/key: Resultados-chave"])

with tab_v:
    if not len(okr):
        st.info("Cadastre OKRs na aba **OKRs** e seus resultados-chave na aba **Resultados-chave**.", icon=":material/info:")
    else:
        cl, cr = st.columns([1.6, 1])
        with cl:
            for r in okr.to_dict("records"):
                ks = krs[krs["okr_id"] == r["id"]]
                kr_html = "".join(
                    f'<div class="pe-kr"><span>{html.escape(str(k["descricao"]))}'
                    f'<br><small>{html.escape(str(k["responsavel"] or ""))} · confiança {CONFIANCA.get(k["confianca"], "—").lower()}</small></span>'
                    f'{progress_html(k["progresso"])}<span class="v">{k["progresso"]:.0f}%</span></div>'
                    for k in ks.to_dict("records")) or '<small>Sem resultados-chave cadastrados.</small>'
                meta = " · ".join(x for x in [r["ciclo"], r.get("area") or "", r["responsavel"] or "",
                                              (f"↳ {r['objetivo']}" if r.get("objetivo") else "")] if x)
                st.html(f'<div class="pe-okr"><div class="pe-okr-h"><div><b>{html.escape(str(r["titulo"]))}</b><br>'
                        f'<small>{html.escape(meta)}</small> {badge(STATUS_OKR.get(r["status"], r["status"]), key=r["status"])}</div>'
                        f'<div class="p">{r["progresso"]:.0f}%</div></div>{progress_html(r["progresso"])}'
                        f'<div style="margin-top:8px">{kr_html}</div></div>')
        with cr:
            section("Progresso por OKR", "bar_chart")
            o = ativos.sort_values("progresso")
            cores = [C["green"] if p >= 70 else C["orange"] if p >= 40 else C["red"] for p in o["progresso"]]
            fig = go.Figure(go.Bar(x=o["progresso"], y=[t[:38] + ("…" if len(t) > 38 else "") for t in o["titulo"]],
                                   orientation="h", marker_color=cores, text=[f"{p:.0f}%" for p in o["progresso"]],
                                   textposition="outside", hovertemplate="%{y}: %{x:.0f}%<extra></extra>"))
            fig.update_layout(xaxis=dict(range=[0, 110], ticksuffix="%"))
            chart(fig, max(240, 46 * len(o) + 60), key="okr_bar")
            st.caption("Verde ≥ 70% · amarelo ≥ 40% · vermelho < 40% (convenção usual de OKRs: 70% já é bom resultado).")

    if len(okr):
        record_bar("pe_okrs", CAMPOS_OKR, "OKR", rotulos(okr, "ciclo", "titulo"), key="okr_acomp", data=okr,
                   titulo="Editar ou excluir um OKR (os resultados-chave ficam na aba Resultados-chave)")

with tab_o:
    crud("pe_okrs", CAMPOS_OKR, "OKR", df=okr, search=["titulo", "responsavel", "ciclo"], filters=["status"], label_field="titulo")

with tab_k:
    if not len(okr):
        st.info("Cadastre um OKR primeiro.", icon=":material/info:")
    else:
        mp = {int(r.id): f"{r.ciclo} · {r.titulo}" for r in okr.itertuples()}
        oid = st.selectbox("OKR", list(mp), format_func=mp.get, key="kr_okr")
        base = db.query("SELECT id, descricao, unidade, inicial, meta, atual, responsavel, confianca FROM pe_krs WHERE okr_id = :o ORDER BY id",
                        {"o": int(oid)})
        base = typed(base, text=["descricao", "unidade", "responsavel", "confianca"], num=["inicial", "meta", "atual"])
        base["progresso"] = [progresso_kr(a, b, c) for a, b, c in zip(base["inicial"], base["meta"], base["atual"])]
        ed = st.data_editor(base, hide_index=True, width="stretch", num_rows="dynamic", key=f"ed_kr_{oid}",
                            column_order=["descricao", "unidade", "inicial", "meta", "atual", "progresso", "responsavel", "confianca"],
                            disabled=["progresso"],
                            column_config={
                                "descricao": st.column_config.TextColumn("Resultado-chave", width="large", required=True),
                                "unidade": st.column_config.TextColumn("Unid.", width="small"),
                                "inicial": st.column_config.NumberColumn("Inicial", format="localized", default=0.0),
                                "meta": st.column_config.NumberColumn("Meta", format="localized", default=100.0),
                                "atual": st.column_config.NumberColumn("Atual", format="localized", default=0.0),
                                "progresso": st.column_config.ProgressColumn("Progresso", min_value=0, max_value=100, format="%.0f%%"),
                                "responsavel": st.column_config.TextColumn("Responsável"),
                                "confianca": st.column_config.SelectboxColumn("Confiança", options=list(CONFIANCA),
                                                                              format_func=lambda v: CONFIANCA.get(v, v), default="media"),
                            })
        if st.button("Salvar resultados-chave", type="primary", icon=":material/save:"):
            rows = []
            for rec in ed.to_dict("records"):
                if not str(rec.get("descricao") or "").strip():
                    continue
                rows.append({"okr_id": int(oid), "descricao": str(rec["descricao"]).strip()[:300],
                             "unidade": rec.get("unidade") or "", "responsavel": rec.get("responsavel") or "",
                             "confianca": rec.get("confianca") or "media",
                             **{k: (0.0 if pd.isna(rec.get(k)) else float(rec[k])) for k in ("inicial", "meta", "atual")}})
            db.delete_where("pe_krs", okr_id=int(oid))
            db.insert_many("pe_krs", rows)
            st.session_state["_toast"] = f"{len(rows)} resultado(s)-chave salvo(s)."
            st.rerun()
        st.caption("Adicione linhas no fim da tabela, edite os valores e salve. O progresso é (atual − inicial) ÷ (meta − inicial).")
        if len(base):
            with st.container(border=True):
                st.markdown("**Excluir um resultado-chave**")
                k1, k2 = st.columns([3, 1.15], vertical_alignment="center")
                kr_map = {int(i): str(d) for i, d in zip(base["id"], base["descricao"])}
                kr_sel = k1.selectbox("Resultado-chave", list(kr_map), index=None, format_func=kr_map.get, key=f"kr_del_{oid}",
                                      placeholder="Escolha o resultado-chave…", label_visibility="collapsed")
                if k2.button("Excluir", icon=":material/delete:", width="stretch", disabled=kr_sel is None, key=f"kr_del_btn_{oid}"):
                    confirm_delete("pe_krs", kr_sel, kr_map[kr_sel], clear_keys=[f"kr_del_{oid}", f"ed_kr_{oid}"])
