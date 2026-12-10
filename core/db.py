"""Camada de dados do Kilovera · Planejamento Estratégico.

SQLAlchemy Core com esquema portátil: SQLite local por padrão ou Postgres (Neon)
via DATABASE_URL (variável de ambiente ou st.secrets). Todas as tabelas usam o
prefixo ``pe_`` para conviver no mesmo banco com o Kilovera ERP sem colisões.

Leituras são cacheadas (st.cache_data) e o cache é invalidado a cada escrita,
compensando a latência de bancos remotos.
"""
from __future__ import annotations

import os
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
from sqlalchemy import (
    Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, MetaData, String,
    Table, Text, UniqueConstraint, create_engine, delete, insert, select, text, update,
)
from sqlalchemy.engine import Engine

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

metadata = MetaData()


def _ts() -> Column:
    return Column("criado_em", DateTime, default=datetime.now)


def _fk(name: str, ref: str, cascade: bool = False, **kw) -> Column:
    return Column(name, Integer, ForeignKey(ref, ondelete="CASCADE" if cascade else "SET NULL"), **kw)


# ── Acesso ──────────────────────────────────────────────────────────────────
usuarios = Table(
    "pe_usuarios", metadata,
    Column("id", Integer, primary_key=True),
    Column("username", String(80), unique=True, nullable=False),
    Column("nome", String(150), default=""),
    Column("email", String(200), default=""),
    Column("senha_hash", String(300), nullable=False),
    Column("admin", Boolean, default=False),
    Column("ativo", Boolean, default=True),
    Column("ultimo_login", DateTime),
    _ts(),
)

# ── Identidade (chave/valor) ────────────────────────────────────────────────
config = Table(
    "pe_config", metadata,
    Column("chave", String(60), primary_key=True),
    Column("valor", Text, default=""),
)

# ── Organização ─────────────────────────────────────────────────────────────
socios = Table(
    "pe_socios", metadata,
    Column("id", Integer, primary_key=True),
    Column("nome", String(150), nullable=False),
    Column("cargo", String(120), default=""),
    Column("participacao", Float, default=0),
    Column("email", String(200), default=""),
    Column("telefone", String(30), default=""),
    Column("responsabilidades", Text, default=""),
    Column("ativo", Boolean, default=True),
    _ts(),
)

areas = Table(
    "pe_areas", metadata,
    Column("id", Integer, primary_key=True),
    Column("nome", String(120), nullable=False),
    Column("responsavel", String(150), default=""),
    Column("descricao", Text, default=""),
    Column("ativo", Boolean, default=True),
    _ts(),
)

pilares = Table(
    "pe_pilares", metadata,
    Column("id", Integer, primary_key=True),
    Column("nome", String(120), nullable=False),
    Column("descricao", Text, default=""),
    Column("ordem", Integer, default=0),
    _ts(),
)

# ── Diagnóstico ─────────────────────────────────────────────────────────────
swot = Table(
    "pe_swot", metadata,
    Column("id", Integer, primary_key=True),
    Column("tipo", String(20), nullable=False),          # forca | fraqueza | oportunidade | ameaca
    Column("descricao", Text, nullable=False),
    Column("impacto", Integer, default=3),               # 1..5
    _fk("area_id", "pe_areas.id"),
    _ts(),
)

tows = Table(
    "pe_tows", metadata,
    Column("id", Integer, primary_key=True),
    Column("quadrante", String(4), nullable=False),      # SO | ST | WO | WT
    Column("descricao", Text, nullable=False),
    _fk("objetivo_id", "pe_objetivos.id"),
    _ts(),
)

pestel = Table(
    "pe_pestel", metadata,
    Column("id", Integer, primary_key=True),
    Column("fator", String(20), nullable=False),         # politico..legal
    Column("descricao", Text, nullable=False),
    Column("efeito", String(10), default="neutro"),     # positivo | negativo | neutro
    Column("relevancia", Integer, default=3),
    Column("tendencia", String(12), default="estavel"), # crescente | estavel | decrescente
    _ts(),
)

# ── Estratégia (BSC) ────────────────────────────────────────────────────────
objetivos = Table(
    "pe_objetivos", metadata,
    Column("id", Integer, primary_key=True),
    Column("codigo", String(12), default=""),
    Column("titulo", String(250), nullable=False),
    Column("perspectiva", String(20), nullable=False),  # financeira | clientes | processos | aprendizado
    Column("descricao", Text, default=""),
    _fk("pilar_id", "pe_pilares.id"),
    _fk("area_id", "pe_areas.id"),
    Column("responsavel", String(150), default=""),
    Column("peso", Integer, default=1),
    Column("prazo", Date),
    Column("status", String(20), default="em_andamento"),
    _ts(),
)

indicadores = Table(
    "pe_indicadores", metadata,
    Column("id", Integer, primary_key=True),
    Column("nome", String(200), nullable=False),
    _fk("objetivo_id", "pe_objetivos.id"),
    _fk("area_id", "pe_areas.id"),
    Column("unidade", String(20), default="%"),
    Column("polaridade", String(10), default="maior"),  # maior | menor
    Column("frequencia", String(12), default="mensal"),
    Column("acumulo", String(10), default="ultimo"),    # ultimo | soma | media
    Column("linha_base", Float),
    Column("meta_anual", Float),
    Column("tolerancia", Float, default=10),            # % abaixo da meta ainda "amarelo"
    Column("formula", Text, default=""),
    Column("fonte", String(200), default=""),
    Column("responsavel", String(150), default=""),
    Column("ativo", Boolean, default=True),
    _ts(),
)

indicador_valores = Table(
    "pe_indicador_valores", metadata,
    Column("id", Integer, primary_key=True),
    _fk("indicador_id", "pe_indicadores.id", cascade=True, nullable=False),
    Column("ano", Integer, nullable=False),
    Column("mes", Integer, nullable=False),
    Column("meta", Float),
    Column("realizado", Float),
    Column("comentario", String(400), default=""),
    UniqueConstraint("indicador_id", "ano", "mes", name="uq_pe_ind_valor"),
)

# ── OKRs ────────────────────────────────────────────────────────────────────
okrs = Table(
    "pe_okrs", metadata,
    Column("id", Integer, primary_key=True),
    Column("titulo", String(250), nullable=False),
    Column("ciclo", String(20), nullable=False),
    _fk("objetivo_id", "pe_objetivos.id"),
    _fk("area_id", "pe_areas.id"),
    Column("responsavel", String(150), default=""),
    Column("status", String(20), default="em_andamento"),
    Column("descricao", Text, default=""),
    _ts(),
)

krs = Table(
    "pe_krs", metadata,
    Column("id", Integer, primary_key=True),
    _fk("okr_id", "pe_okrs.id", cascade=True, nullable=False),
    Column("descricao", String(300), nullable=False),
    Column("unidade", String(20), default=""),
    Column("inicial", Float, default=0),
    Column("meta", Float, default=100),
    Column("atual", Float, default=0),
    Column("responsavel", String(150), default=""),
    Column("confianca", String(10), default="media"),   # alta | media | baixa
)

# ── Execução ────────────────────────────────────────────────────────────────
acoes = Table(
    "pe_acoes", metadata,
    Column("id", Integer, primary_key=True),
    Column("titulo", String(250), nullable=False),      # What
    Column("porque", Text, default=""),                 # Why
    Column("onde", String(200), default=""),            # Where
    Column("responsavel", String(150), default=""),     # Who
    Column("inicio", Date),                             # When
    Column("fim", Date),
    Column("como", Text, default=""),                   # How
    Column("custo", Float, default=0),                  # How much
    Column("status", String(20), default="nao_iniciado"),
    Column("progresso", Integer, default=0),
    Column("prioridade", String(10), default="media"),
    _fk("objetivo_id", "pe_objetivos.id"),
    _fk("area_id", "pe_areas.id"),
    _ts(),
)

riscos = Table(
    "pe_riscos", metadata,
    Column("id", Integer, primary_key=True),
    Column("titulo", String(250), nullable=False),
    Column("descricao", Text, default=""),
    Column("categoria", String(20), default="estrategico"),
    Column("probabilidade", Integer, default=3),
    Column("impacto", Integer, default=3),
    Column("resposta", String(12), default="mitigar"),
    Column("plano", Text, default=""),
    Column("responsavel", String(150), default=""),
    Column("status", String(20), default="aberto"),
    _fk("objetivo_id", "pe_objetivos.id"),
    _ts(),
)

reunioes = Table(
    "pe_reunioes", metadata,
    Column("id", Integer, primary_key=True),
    Column("data", Date, nullable=False),
    Column("tipo", String(20), default="mensal"),
    Column("titulo", String(250), nullable=False),
    Column("participantes", Text, default=""),
    Column("pauta", Text, default=""),
    Column("ata", Text, default=""),
    Column("decisoes", Text, default=""),
    Column("proxima", Date),
    _ts(),
)

auditoria = Table(
    "pe_auditoria", metadata,
    Column("id", Integer, primary_key=True),
    Column("usuario", String(80), default=""),
    Column("acao", String(20), default=""),
    Column("tabela", String(60), default=""),
    Column("registro_id", Integer),
    Column("resumo", String(400), default=""),
    _ts(),
)

TABLES: dict[str, Table] = {t.name: t for t in metadata.sorted_tables}

# Ordem para backup/restauração (pais antes de filhos)
BACKUP_ORDER = [
    "pe_config", "pe_socios", "pe_areas", "pe_pilares", "pe_objetivos", "pe_swot", "pe_tows",
    "pe_pestel", "pe_indicadores", "pe_indicador_valores", "pe_okrs", "pe_krs", "pe_acoes",
    "pe_riscos", "pe_reunioes",
]


# ── Engine ──────────────────────────────────────────────────────────────────
# Onde a URL do Postgres pode estar (na ordem de prioridade):
#   1. variável de ambiente DATABASE_URL (Railway, Docker, terminal)
#   2. st.secrets["DATABASE_URL"]                    (.streamlit/secrets.toml / Streamlit Cloud)
#   3. st.secrets["connections"]["neon"]["url"]      (formato st.connection)
#   4. st.secrets["postgres"]["url"]
# Sem nenhuma delas o app usa SQLite local em data/planejamento.db.
# Para PROIBIR o fallback em SQLite (produção), defina REQUIRE_POSTGRES=true
# no ambiente ou no secrets.toml: sem URL o app para com mensagem de erro.


class DatabaseConfigError(RuntimeError):
    """Erro de configuração/conexão do banco, com mensagem amigável em português."""


def _secret(*path: str) -> str:
    """Lê um valor aninhado de st.secrets sem quebrar quando não há secrets.toml."""
    try:
        node: Any = st.secrets
        for key in path:
            node = node[key]
        return str(node).strip()
    except Exception:
        return ""


def _normalize_pg_url(url: str) -> str:
    """postgres:// e postgresql:// → postgresql+psycopg2:// (driver explícito p/ SQLAlchemy)."""
    for pre in ("postgres://", "postgresql://"):
        if url.startswith(pre):
            return "postgresql+psycopg2://" + url[len(pre):]
    return url


def _resolve_url() -> tuple[str, str]:
    """Retorna (url, origem). origem descreve de onde a URL veio (para exibir no app)."""
    candidates = [
        (os.environ.get("DATABASE_URL", "").strip(), "variável de ambiente DATABASE_URL"),
        (_secret("DATABASE_URL"), "secrets.toml → DATABASE_URL"),
        (_secret("connections", "neon", "url"), "secrets.toml → [connections.neon] url"),
        (_secret("postgres", "url"), "secrets.toml → [postgres] url"),
    ]
    for url, origem in candidates:
        if url:
            return _normalize_pg_url(url), origem
    return "", ""


def _require_postgres() -> bool:
    flag = os.environ.get("REQUIRE_POSTGRES", "") or _secret("REQUIRE_POSTGRES")
    return flag.strip().lower() in {"1", "true", "sim", "yes", "on"}


def _database_url() -> str:
    url, _ = _resolve_url()
    if url:
        return url
    if _require_postgres():
        raise DatabaseConfigError(
            "REQUIRE_POSTGRES está ativo, mas nenhuma DATABASE_URL foi encontrada. "
            "Configure-a em .streamlit/secrets.toml ou na variável de ambiente DATABASE_URL."
        )
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{(DATA_DIR / 'planejamento.db').as_posix()}"


def make_engine(url: str) -> Engine:
    """Cria um Engine (sem esquema/seed). Usado pelo app e pelo script de migração."""
    if url.startswith("sqlite"):
        eng = create_engine(url, connect_args={"check_same_thread": False})

        from sqlalchemy import event

        @event.listens_for(eng, "connect")
        def _fk_on(dbapi_conn, _):  # pragma: no cover
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA journal_mode=WAL")
            cur.close()
        return eng
    # Neon: o compute "dorme" após inatividade; pool_pre_ping reabre conexões mortas
    # e connect_timeout dá tempo para o banco acordar (cold start ~1-5 s).
    return create_engine(
        url, pool_pre_ping=True, pool_size=5, max_overflow=5, pool_recycle=280,
        connect_args={"connect_timeout": 20, "application_name": "kilovera-planejamento"},
    )


@st.cache_resource(show_spinner="Conectando ao banco de dados…")
def get_engine() -> Engine:
    url = _database_url()
    eng = make_engine(url)
    try:
        metadata.create_all(eng)   # cria as tabelas pe_* que ainda não existem
        _seed(eng)                 # usuário admin + configuração inicial
    except Exception as exc:       # erro de rede/senha: mensagem clara em vez de traceback
        eng.dispose()
        raise DatabaseConfigError(
            f"Não foi possível conectar ao banco ({_mask_url(url)}). "
            f"Verifique a DATABASE_URL, a senha e se o projeto Neon está ativo. Detalhe: {exc}"
        ) from exc
    return eng


def _mask_url(url: str) -> str:
    """Esconde usuário/senha da URL para exibição (nunca mostrar a senha na tela/log)."""
    from sqlalchemy.engine import make_url

    try:
        u = make_url(url)
        if u.drivername.startswith("sqlite"):
            return f"SQLite · {u.database}"
        return f"{u.get_backend_name()}://{u.host}/{u.database}"
    except Exception:
        return "URL inválida"


def db_info() -> dict[str, str]:
    """Resumo do banco em uso para exibir no app (sem credenciais)."""
    url, origem = _resolve_url()
    eng = get_engine()
    nome = eng.dialect.name
    if nome == "postgresql":
        host = eng.url.host or ""
        rotulo = "Neon (Postgres)" if "neon.tech" in host else "Postgres"
    else:
        rotulo = "SQLite local"
    return {"backend": nome, "rotulo": rotulo, "destino": _mask_url(str(eng.url)),
            "origem": origem or "nenhuma DATABASE_URL (fallback SQLite)"}


PERSPECTIVAS_PADRAO = ["Crescimento sustentável", "Excelência técnica", "Pessoas e cultura"]


def _seed(eng: Engine) -> None:
    from core.auth import hash_password

    with eng.begin() as c:
        if not c.execute(select(usuarios.c.id).where(usuarios.c.username == "admin")).first():
            c.execute(insert(usuarios).values(
                username="admin", nome="Administrador", senha_hash=hash_password("velhodomal1976"),
                admin=True, ativo=True,
            ))
        if not c.execute(select(config.c.chave).where(config.c.chave == "empresa")).first():
            ano = date.today().year
            c.execute(insert(config), [
                {"chave": "empresa", "valor": "Kilovera"},
                {"chave": "horizonte_inicio", "valor": str(ano)},
                {"chave": "horizonte_fim", "valor": str(ano + 2)},
            ])


# ── Cache ───────────────────────────────────────────────────────────────────
def _freeze(params: dict | None) -> tuple:
    return tuple(sorted((params or {}).items()))


@st.cache_data(ttl=600, show_spinner=False)
def _query_cached(sql: str, frozen: tuple) -> pd.DataFrame:
    with get_engine().connect() as c:
        return pd.read_sql(text(sql), c, params=dict(frozen))


def invalidate() -> None:
    _query_cached.clear()
    _options_cached.clear()


# ── Helpers de consulta ─────────────────────────────────────────────────────
DATE_COLS = {"criado_em", "ultimo_login", "prazo", "inicio", "fim", "data", "proxima"}


def _coerce_dates(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.columns:
        if col in DATE_COLS:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


def query(sql: str, params: dict | None = None) -> pd.DataFrame:
    return _coerce_dates(_query_cached(sql, _freeze(params)).copy())


def scalar(sql: str, params: dict | None = None, default: Any = 0) -> Any:
    df = _query_cached(sql, _freeze(params))
    if df.empty or df.shape[1] == 0:
        return default
    v = df.iat[0, 0]
    return default if v is None or (isinstance(v, float) and pd.isna(v)) else v


def execute(sql: str, params: dict | None = None) -> None:
    with get_engine().begin() as c:
        c.execute(text(sql), params or {})
    invalidate()


def _clean(table: Table, values: dict) -> dict:
    out = {}
    for k, v in values.items():
        if k not in table.c or (k == "id" and "id" in table.c and table.c.id.primary_key):
            continue
        if isinstance(v, float) and pd.isna(v):
            v = None
        elif v is pd.NaT:
            v = None
        elif isinstance(v, pd.Timestamp):
            v = None if pd.isna(v) else (v.date() if isinstance(table.c[k].type, Date) else v.to_pydatetime())
        elif isinstance(v, datetime) and isinstance(table.c[k].type, Date):
            v = v.date()
        elif isinstance(v, str) and isinstance(table.c[k].type, Date):
            v = datetime.fromisoformat(v[:10]).date() if v else None
        elif isinstance(v, str) and isinstance(table.c[k].type, DateTime):
            v = datetime.fromisoformat(v) if v else None
        elif hasattr(v, "item") and not isinstance(v, (str, bytes)):  # numpy scalar
            v = v.item()
        out[k] = v
    return out


def _audit(c, acao: str, table: str, rid: int | None, resumo: str = "") -> None:
    try:
        user = st.session_state.get("user", {}).get("username", "sistema")
    except Exception:
        user = "sistema"
    c.execute(insert(auditoria).values(usuario=user, acao=acao, tabela=table, registro_id=rid, resumo=resumo[:400]))


def insert_row(table_name: str, values: dict) -> int:
    t = TABLES[table_name]
    with get_engine().begin() as c:
        res = c.execute(insert(t).values(**_clean(t, values)))
        rid = int(res.inserted_primary_key[0])
        _audit(c, "criar", table_name, rid, str(values.get("nome") or values.get("titulo") or values.get("descricao") or ""))
    invalidate()
    return rid


def insert_many(table_name: str, rows: list[dict]) -> None:
    if not rows:
        return
    t = TABLES[table_name]
    with get_engine().begin() as c:
        c.execute(insert(t), [_clean(t, r) for r in rows])
    invalidate()


def update_row(table_name: str, row_id: int, values: dict) -> None:
    t = TABLES[table_name]
    with get_engine().begin() as c:
        c.execute(update(t).where(t.c.id == int(row_id)).values(**_clean(t, values)))
        _audit(c, "editar", table_name, int(row_id))
    invalidate()


def delete_row(table_name: str, row_id: int) -> None:
    t = TABLES[table_name]
    with get_engine().begin() as c:
        c.execute(delete(t).where(t.c.id == int(row_id)))
        _audit(c, "excluir", table_name, int(row_id))
    invalidate()


def delete_where(table_name: str, **where) -> None:
    t = TABLES[table_name]
    with get_engine().begin() as c:
        c.execute(delete(t).where(*[t.c[k] == v for k, v in where.items()]))
    invalidate()


def get_row(table_name: str, row_id: int) -> dict | None:
    t = TABLES[table_name]
    with get_engine().connect() as c:
        r = c.execute(select(t).where(t.c.id == int(row_id))).mappings().first()
    return dict(r) if r else None


@st.cache_data(ttl=600, show_spinner=False)
def _options_cached(table_name: str, label: str, where: str, order: str) -> dict[int, str]:
    sql = f"SELECT id, {label} AS rotulo FROM {table_name}"
    if where:
        sql += f" WHERE {where}"
    sql += f" ORDER BY {order}"
    with get_engine().connect() as c:
        rows = c.execute(text(sql)).all()
    return {int(r[0]): str(r[1]) for r in rows}


def options(table_name: str, label: str = "nome", where: str = "", order: str | None = None) -> dict[int, str]:
    """{id: rótulo} para selects de chave estrangeira."""
    return dict(_options_cached(table_name, label, where, order or label))


# ── Configuração (identidade estratégica) ───────────────────────────────────
def get_config() -> dict[str, str]:
    df = query("SELECT chave, valor FROM pe_config")
    return {r.chave: (r.valor or "") for r in df.itertuples()}


def set_config(values: dict[str, str]) -> None:
    with get_engine().begin() as c:
        for k, v in values.items():
            exists = c.execute(select(config.c.chave).where(config.c.chave == k)).first()
            if exists:
                c.execute(update(config).where(config.c.chave == k).values(valor=v or ""))
            else:
                c.execute(insert(config).values(chave=k, valor=v or ""))
        _audit(c, "editar", "pe_config", None, ", ".join(values.keys()))
    invalidate()


# ── Backup / restauração ────────────────────────────────────────────────────
def export_all() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    with get_engine().connect() as c:
        for name in BACKUP_ORDER:
            t = TABLES[name]
            rows = []
            for r in c.execute(select(t)).mappings():
                rows.append({k: (v.isoformat() if isinstance(v, (date, datetime)) else v) for k, v in r.items()})
            out[name] = rows
    return out


def restore_all(data: dict[str, list[dict]]) -> dict[str, int]:
    """Substitui todo o conteúdo do plano pelo backup (mantém usuários e auditoria)."""
    counts: dict[str, int] = {}
    eng = get_engine()
    with eng.begin() as c:
        for name in reversed(BACKUP_ORDER):
            c.execute(delete(TABLES[name]))
        for name in BACKUP_ORDER:
            t = TABLES[name]
            rows = []
            for r in data.get(name) or []:
                vals = {}
                for k, v in r.items():
                    if k not in t.c:
                        continue
                    typ = t.c[k].type
                    if isinstance(v, str) and v and isinstance(typ, DateTime):
                        v = datetime.fromisoformat(v)
                    elif isinstance(v, str) and v and isinstance(typ, Date):
                        v = datetime.fromisoformat(v[:10]).date()
                    elif v == "" and isinstance(typ, (Date, DateTime)):
                        v = None
                    vals[k] = v
                rows.append(vals)
            if rows:
                c.execute(insert(t), rows)
            counts[name] = len(rows)
        if eng.dialect.name == "postgresql":
            for name in BACKUP_ORDER:
                if "id" in TABLES[name].c:
                    c.execute(text(f"SELECT setval(pg_get_serial_sequence('{name}', 'id'), "
                                   f"COALESCE((SELECT MAX(id) FROM {name}), 0) + 1, false)"))
        _audit(c, "restaurar", "backup", None, ", ".join(f"{k}={v}" for k, v in counts.items() if v))
    invalidate()
    return counts


# ── Migração SQLite → Postgres (Neon) ───────────────────────────────────────
LOCAL_SQLITE = DATA_DIR / "planejamento.db"


def copy_database(src: Engine, dst: Engine) -> dict[str, int]:
    """Copia TODAS as tabelas pe_* de ``src`` para ``dst`` (substitui o conteúdo de dst).

    Inclui usuários e auditoria. Roda em uma única transação no destino: se algo
    falhar, nada é gravado. Ajusta as sequências do Postgres ao final.
    """
    metadata.create_all(dst)
    ordem = list(metadata.sorted_tables)          # pais antes de filhos
    counts: dict[str, int] = {}
    with src.connect() as cs, dst.begin() as cd:
        for t in reversed(ordem):                 # limpa filhos antes dos pais
            cd.execute(delete(t))
        for t in ordem:
            rows = [dict(r) for r in cs.execute(select(t)).mappings()]
            if rows:
                cd.execute(insert(t), rows)
            counts[t.name] = len(rows)
        if dst.dialect.name == "postgresql":
            for t in ordem:
                if "id" in t.c and t.c.id.primary_key:
                    cd.execute(text(f"SELECT setval(pg_get_serial_sequence('{t.name}', 'id'), "
                                    f"COALESCE((SELECT MAX(id) FROM {t.name}), 0) + 1, false)"))
    return counts


def import_local_sqlite() -> dict[str, int]:
    """Importa data/planejamento.db para o banco atual (usado na tela Configurações)."""
    eng = get_engine()
    if eng.dialect.name != "postgresql":
        raise DatabaseConfigError("O banco atual não é Postgres; configure a DATABASE_URL do Neon antes.")
    if not LOCAL_SQLITE.exists():
        raise DatabaseConfigError(f"Arquivo local não encontrado: {LOCAL_SQLITE}")
    src = make_engine(f"sqlite:///{LOCAL_SQLITE.as_posix()}")
    try:
        counts = copy_database(src, eng)
    finally:
        src.dispose()
    with eng.begin() as c:
        _audit(c, "restaurar", "sqlite_local", None, ", ".join(f"{k}={v}" for k, v in counts.items() if v))
    invalidate()
    return counts


def is_sqlite() -> bool:
    return get_engine().dialect.name == "sqlite"


def today() -> date:
    return date.today()
