"""Kilovera · Planejamento Estratégico — aplicação Streamlit.

Executar:  streamlit run app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import auth, db  # noqa: E402
from core.crud import show_toast  # noqa: E402
from core.ui import LOGO_PATH, inject_css, sidebar_user  # noqa: E402

st.set_page_config(page_title="Kilovera · Planejamento Estratégico", page_icon=LOGO_PATH,
                   layout="wide", initial_sidebar_state="expanded")

# Conecta ao banco (Neon/Postgres se houver DATABASE_URL; senão SQLite local),
# cria o esquema pe_* e o usuário admin na primeira execução.
try:
    db.get_engine()
except db.DatabaseConfigError as exc:
    st.error(str(exc), icon=":material/database:")
    st.info("Configure `DATABASE_URL` em `.streamlit/secrets.toml` (veja `secrets.toml.example`) "
            "ou na variável de ambiente e recarregue a página.", icon=":material/info:")
    st.stop()

if not auth.current_user():
    auth.login_screen()

inject_css()
V = ROOT / "views"


def P(file: str, title: str, icon: str, default: bool = False) -> st.Page:
    return st.Page(str(V / file), title=title, icon=f":material/{icon}:", default=default,
                   url_path=file.removesuffix(".py"))


pages = {
    "Visão geral": [
        P("painel.py", "Painel Estratégico", "space_dashboard", default=True),
    ],
    "Direcionamento": [
        P("identidade.py", "Identidade Estratégica", "flag"),
        P("organizacao.py", "Sócios & Áreas", "corporate_fare"),
    ],
    "Diagnóstico": [
        P("swot.py", "SWOT & TOWS", "grid_view"),
        P("pestel.py", "PESTEL", "public"),
    ],
    "Estratégia": [
        P("mapa.py", "Mapa Estratégico (BSC)", "account_tree"),
        P("indicadores.py", "Indicadores & Metas", "speed"),
        P("okrs.py", "OKRs", "track_changes"),
    ],
    "Execução": [
        P("acoes.py", "Planos de Ação (5W2H)", "checklist"),
        P("riscos.py", "Riscos Estratégicos", "gpp_maybe"),
        P("reunioes.py", "Reuniões de Análise", "groups"),
    ],
    "Análises": [
        P("relatorios.py", "Relatórios & Backup", "summarize"),
    ],
    "Sistema": [
        P("configuracoes.py", "Configurações", "settings"),
    ],
}

user = auth.current_user()
st.logo(LOGO_PATH, size="large")

nav = st.navigation(pages, position="sidebar", expanded=True)

with st.sidebar:
    st.divider()
    sidebar_user(user)
    # Mostra onde os dados estão sendo gravados (evita salvar no SQLite sem perceber)
    info = db.db_info()
    if info["backend"] == "postgresql":
        st.caption(f":material/cloud_done: Dados salvos em **{info['rotulo']}**")
    else:
        st.caption(":material/warning: Dados salvos em **SQLite local** (não vão para o Neon)")
    if st.button("Sair", icon=":material/logout:", width="stretch", key="logout_btn"):
        auth.logout()

show_toast()
nav.run()
