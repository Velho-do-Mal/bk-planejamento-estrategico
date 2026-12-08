import html

import streamlit as st

from core import db
from core.crud import F, crud
from core.pe import IDENTIDADE
from core.ui import page_header, section

page_header("Identidade Estratégica", "Missão, visão, valores, posicionamento e pilares do plano", "flag", "Direcionamento")

cfg = db.get_config()


def _box(key: str, label: str, icon: str, hl: bool = False, chips: bool = False, acc: str = "#2563EB", accl: str = "#EFF6FF") -> str:
    val = (cfg.get(key) or "").strip()
    if not val:
        body = '<p class="pe-empty">Não definido — preencha na aba “Editar”.</p>'
    elif chips:
        itens = [x.strip(" •-") for x in val.replace(";", "\n").splitlines() if x.strip(" •-")]
        body = '<div class="pe-chips">' + "".join(f'<span class="pe-chip">{html.escape(i)}</span>' for i in itens) + "</div>"
    else:
        body = f"<p>{html.escape(val)}</p>"
    return (f'<div class="pe-box{" hl" if hl else ""}" style="--acc:{acc};--accl:{accl}">'
            f'<h4><span class="ms">{icon}</span>{label}</h4>{body}</div>')


tab_v, tab_e, tab_p = st.tabs([":material/visibility: Visão geral", ":material/edit: Editar", ":material/view_column: Pilares estratégicos"])

with tab_v:
    ini, fim = cfg.get("horizonte_inicio", ""), cfg.get("horizonte_fim", "")
    st.caption(f"**{cfg.get('empresa') or 'Kilovera'}** · horizonte do plano {ini}–{fim}"
               + (f" · {cfg.get('nome_plano')}" if cfg.get("nome_plano") else ""))
    st.html('<div class="pe-grid pe-g2">' + _box("missao", "Missão", "flag", hl=True)
            + _box("visao", "Visão", "visibility", hl=True) + "</div>")
    st.html('<div class="pe-grid pe-g3" style="margin-top:12px">'
            + _box("valores", "Valores", "diamond", chips=True, acc="#8B5CF6", accl="#EDE9FE")
            + _box("diferenciais", "Diferenciais competitivos", "workspace_premium", chips=True, acc="#14B8A6", accl="#CCFBF1")
            + _box("publico_alvo", "Público-alvo", "groups", acc="#F59E0B")
            + "</div>")
    st.html('<div class="pe-grid pe-g3" style="margin-top:12px">'
            + _box("proposito", "Propósito", "favorite", acc="#EF4444")
            + _box("posicionamento", "Posicionamento", "my_location")
            + _box("proposta_valor", "Proposta de valor", "redeem", acc="#10B981")
            + "</div>")
    pil = db.query("SELECT nome, descricao FROM pe_pilares ORDER BY ordem, nome")
    if len(pil):
        section("Pilares estratégicos", "view_column")
        cols = min(len(pil), 4)
        st.html(f'<div class="pe-grid pe-g{cols if cols > 1 else 2}">' + "".join(
            f'<div class="pe-box" style="border-top:4px solid #2563EB"><h4><span class="ms">view_column</span>'
            f'{html.escape(r.nome)}</h4><p>{html.escape(r.descricao or "")}</p></div>' for r in pil.itertuples()) + "</div>")
    if (cfg.get("notas") or "").strip():
        section("Notas e premissas", "sticky_note_2")
        st.html(_box("notas", "Premissas do plano", "sticky_note_2", acc="#64748B"))

with tab_e:
    with st.form("form_identidade", border=True):
        c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
        empresa = c1.text_input("Empresa", value=cfg.get("empresa", "Kilovera"))
        nome_plano = c2.text_input("Nome do plano", value=cfg.get("nome_plano", ""), placeholder="Ex.: Plano Estratégico 2027–2029")
        h_ini = c3.text_input("Início do horizonte", value=cfg.get("horizonte_inicio", ""))
        h_fim = c4.text_input("Fim do horizonte", value=cfg.get("horizonte_fim", ""))
        vals = {}
        for i in range(0, len(IDENTIDADE), 2):
            cols = st.columns(2)
            for col, (key, label, helptxt, _) in zip(cols, IDENTIDADE[i:i + 2]):
                vals[key] = col.text_area(label, value=cfg.get(key, ""), help=helptxt, height=120, key=f"id_{key}")
        if st.form_submit_button("Salvar identidade", type="primary", icon=":material/save:"):
            db.set_config({"empresa": empresa.strip(), "nome_plano": nome_plano.strip(),
                           "horizonte_inicio": h_ini.strip(), "horizonte_fim": h_fim.strip(),
                           **{k: v.strip() for k, v in vals.items()}})
            st.session_state["_toast"] = "Identidade estratégica salva."
            st.rerun()

with tab_p:
    st.caption("Os pilares agrupam os objetivos estratégicos em grandes temas (ex.: crescimento, excelência, pessoas).")
    crud("pe_pilares", [
        F("nome", "Pilar", required=True, width="medium"),
        F("ordem", "Ordem", "int", width="small"),
        F("descricao", "Descrição", "textarea", width="large"),
    ], "Pilar", order="ordem, nome", search=["nome", "descricao"])
