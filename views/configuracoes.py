import streamlit as st

from core import auth, db
from core.crud import F, crud
from core.ui import page_header, section

page_header("Configurações", "Conta, usuários, auditoria e banco de dados", "settings", "Sistema")
user = auth.current_user()

tabs = [":material/person: Minha conta"]
if user["admin"]:
    tabs += [":material/group: Usuários", ":material/history: Auditoria", ":material/backup: Banco de dados"]
t = st.tabs(tabs)

with t[0]:
    c1, _ = st.columns([1, 1])
    with c1.form("pwd"):
        section("Alterar senha", "lock")
        atual = st.text_input("Senha atual", type="password")
        nova = st.text_input("Nova senha", type="password", help="Mínimo de 8 caracteres")
        conf = st.text_input("Confirmar nova senha", type="password")
        if st.form_submit_button("Alterar senha", type="primary", icon=":material/key:"):
            row = db.get_row("pe_usuarios", user["id"])
            if not auth.verify_password(atual, row["senha_hash"]):
                st.error("Senha atual incorreta.")
            elif len(nova) < 8:
                st.error("A nova senha deve ter ao menos 8 caracteres.")
            elif nova != conf:
                st.error("As senhas não conferem.")
            else:
                auth.change_password(user["id"], nova)
                st.success("Senha alterada com sucesso.")

if user["admin"]:
    with t[1]:
        def prep(v, rid):
            v["username"] = (v.get("username") or "").strip().lower()
            senha = v.pop("senha", "")
            if not rid and not senha:
                raise ValueError("Defina uma senha para o novo usuário.")
            if senha:
                if len(senha) < 8:
                    raise ValueError("A senha deve ter ao menos 8 caracteres.")
                v["senha_hash"] = auth.hash_password(senha)
            dup = db.scalar("SELECT COUNT(*) FROM pe_usuarios WHERE username=:u AND id<>:i", {"u": v["username"], "i": rid or 0})
            if dup:
                raise ValueError("Já existe um usuário com esse login.")
            if rid == user["id"] and not v.get("ativo"):
                raise ValueError("Você não pode desativar o próprio usuário.")
            return v

        def nao_excluir_a_si(rid):
            if rid == user["id"]:
                raise ValueError("Você não pode excluir o próprio usuário.")

        crud("pe_usuarios", [
            F("username", "Login", required=True),
            F("nome", "Nome", required=True),
            F("email", "E-mail", "email"),
            F("senha", "Senha (deixe em branco para manter)", list=False),
            F("admin", "Administrador", "bool", default=False),
            F("ativo", "Ativo", "bool", default=True),
            F("ultimo_login", "Último acesso", "date", form=False),
        ], "Usuário", sql="SELECT id, username, nome, email, admin, ativo, ultimo_login FROM pe_usuarios ORDER BY username",
            label_field="username", search=["username", "nome", "email"], before_save=prep,
            on_delete=nao_excluir_a_si)
    with t[2]:
        aud = db.query("SELECT criado_em, usuario, acao, tabela, registro_id, resumo FROM pe_auditoria ORDER BY id DESC LIMIT 500")
        st.dataframe(aud, hide_index=True, width="stretch", column_config={
            "criado_em": st.column_config.DatetimeColumn("Quando", format="DD/MM/YYYY HH:mm"), "usuario": "Usuário", "acao": "Ação",
            "tabela": "Tabela", "registro_id": "ID", "resumo": "Resumo"})
    with t[3]:
        eng = db.get_engine()
        st.markdown(f"**Banco em uso:** `{eng.dialect.name}`")
        if db.is_sqlite():
            path = db.DATA_DIR / "planejamento.db"
            st.caption(f"Arquivo: `{path}`")
            if path.exists():
                st.download_button("Baixar backup do banco (.db)", path.read_bytes(), file_name="planejamento_backup.db", icon=":material/download:")
            st.info("Para produção (Railway/Neon), defina a variável de ambiente `DATABASE_URL` com a URL do Postgres.", icon=":material/info:")
        else:
            st.caption("Postgres gerenciado (Neon). Além do backup do provedor, use **Relatórios & Backup → Backup JSON** para exportar todo o plano.")
