"""Autenticação simples (usuário/senha) com PBKDF2-SHA256."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import time
from datetime import datetime

import streamlit as st

ITERATIONS = 260_000


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt_b64, hash_b64 = stored.split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.b64decode(salt_b64), int(iters))
        return hmac.compare_digest(dk, base64.b64decode(hash_b64))
    except Exception:
        return False


def authenticate(username: str, password: str) -> dict | None:
    from core import db
    from sqlalchemy import select, update

    t = db.usuarios
    with db.get_engine().begin() as c:
        row = c.execute(select(t).where(t.c.username == username.strip().lower())).mappings().first()
        if not row or not row["ativo"] or not verify_password(password, row["senha_hash"]):
            return None
        c.execute(update(t).where(t.c.id == row["id"]).values(ultimo_login=datetime.now()))
    db.invalidate()
    return {"id": row["id"], "username": row["username"], "nome": row["nome"] or row["username"], "admin": bool(row["admin"])}


def change_password(user_id: int, new_password: str) -> None:
    from core import db

    db.update_row("pe_usuarios", user_id, {"senha_hash": hash_password(new_password)})


def current_user() -> dict | None:
    return st.session_state.get("user")


def logout() -> None:
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.rerun()


def login_screen() -> None:
    """Tela de login. Interrompe a execução até autenticar."""
    from core.ui import inject_css, LOGO_SVG

    inject_css(login=True)
    st.session_state.setdefault("login_falhas", 0)

    _, center, _ = st.columns([1, 1.15, 1])
    with center:
        st.html(f"""
        <div class="bk-login-brand">
          <div class="bk-login-logo">{LOGO_SVG}</div>
          <div class="bk-login-title">Kilovera</div>
          <div class="bk-login-sub">Planejamento Estratégico</div>
        </div>
        """)
        with st.form("login", border=True):
            st.markdown("#### Acessar o sistema")
            username = st.text_input("Usuário", placeholder="seu usuário", key="login_user")
            password = st.text_input("Senha", type="password", placeholder="••••••••", key="login_pass")
            ok = st.form_submit_button("Entrar", type="primary", width="stretch", icon=":material/login:")
        if ok:
            if st.session_state.login_falhas >= 5:
                time.sleep(2)
            user = authenticate(username, password)
            if user:
                st.session_state.user = user
                st.session_state.login_falhas = 0
                st.rerun()
            else:
                st.session_state.login_falhas += 1
                st.error("Usuário ou senha inválidos.", icon=":material/error:")
        st.html('<div class="bk-login-foot">© Kilovera</div>')
    st.stop()
