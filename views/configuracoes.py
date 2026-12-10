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
        info = db.db_info()
        c1, c2, c3 = st.columns(3)
        c1.metric("Banco em uso", info["rotulo"])
        c2.markdown(f"**Destino**  \n`{info['destino']}`")
        c3.markdown(f"**Configuração lida de**  \n{info['origem']}")

        if st.button("Testar conexão", icon=":material/network_check:"):
            try:
                n = db.scalar("SELECT COUNT(*) FROM pe_usuarios WHERE 1 = :um", {"um": 1})  # parâmetro evita cache antigo
                db.invalidate()
                st.success(f"Conexão OK · {n} usuário(s) cadastrados.")
            except Exception as exc:
                st.error(f"Falha na conexão: {exc}")

        if db.is_sqlite():
            path = db.LOCAL_SQLITE
            st.caption(f"Arquivo: `{path}`")
            if path.exists():
                st.download_button("Baixar backup do banco (.db)", path.read_bytes(), file_name="planejamento_backup.db", icon=":material/download:")
            st.warning("Os dados estão sendo gravados **apenas neste computador**. Para salvar no Neon, crie "
                       "`.streamlit/secrets.toml` com `DATABASE_URL = \"postgresql://...\"` e reinicie o app. "
                       "Depois use o botão de importação abaixo (aparece quando o Neon estiver ativo).",
                       icon=":material/warning:")
        else:
            st.caption("Postgres gerenciado (Neon). Além do backup do provedor, use **Relatórios & Backup → Backup JSON** para exportar todo o plano.")
            if db.LOCAL_SQLITE.exists():
                section("Importar dados do SQLite local", "upload")
                st.caption(f"Encontrado `{db.LOCAL_SQLITE}`. A importação **substitui** todo o conteúdo do Neon "
                           "(inclusive usuários) pelos dados locais. Faça um Backup JSON antes, se já houver dados no Neon.")
                ok = st.checkbox("Entendo que os dados atuais do Neon serão substituídos")
                if st.button("Importar SQLite → Neon", type="primary", icon=":material/cloud_upload:", disabled=not ok):
                    try:
                        counts = db.import_local_sqlite()
                        total = sum(counts.values())
                        st.success(f"Importação concluída: {total} registro(s). Faça login novamente se a senha local for diferente.")
                        st.json({k: v for k, v in counts.items() if v})
                    except Exception as exc:
                        st.error(f"Falha na importação (nada foi gravado): {exc}")
