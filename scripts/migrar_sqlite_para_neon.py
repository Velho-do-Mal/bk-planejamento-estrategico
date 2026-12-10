"""Copia o banco local (SQLite) para o Postgres Neon.

Uso (na pasta raiz do projeto):
    # PowerShell
    $env:DATABASE_URL = "postgresql://USUARIO:SENHA@HOST.neon.tech/neondb?sslmode=require"
    python scripts/migrar_sqlite_para_neon.py               # usa data/planejamento.db
    python scripts/migrar_sqlite_para_neon.py caminho\\outro.db

Se DATABASE_URL não estiver no ambiente, o script lê .streamlit/secrets.toml.
ATENÇÃO: substitui todo o conteúdo das tabelas pe_* no Neon pelos dados locais.
"""
from __future__ import annotations

import os
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import db  # noqa: E402


def _url_destino() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    secrets = ROOT / ".streamlit" / "secrets.toml"
    if not url and secrets.exists():
        data = tomllib.loads(secrets.read_text(encoding="utf-8"))
        url = (data.get("DATABASE_URL") or data.get("connections", {}).get("neon", {}).get("url")
               or data.get("postgres", {}).get("url") or "")
    if not url:
        sys.exit("Defina DATABASE_URL (ambiente ou .streamlit/secrets.toml).")
    return db._normalize_pg_url(url.strip())


def main() -> None:
    origem = Path(sys.argv[1]) if len(sys.argv) > 1 else db.LOCAL_SQLITE
    if not origem.exists():
        sys.exit(f"Arquivo SQLite não encontrado: {origem}")
    destino = _url_destino()
    print(f"Origem : {origem}")
    print(f"Destino: {db._mask_url(destino)}")
    if input("Substituir os dados do destino? Digite SIM: ").strip().upper() != "SIM":
        sys.exit("Cancelado.")
    src = db.make_engine(f"sqlite:///{origem.as_posix()}")
    dst = db.make_engine(destino)
    try:
        counts = db.copy_database(src, dst)
    finally:
        src.dispose()
        dst.dispose()
    for tabela, n in counts.items():
        print(f"  {tabela:<24} {n:>6}")
    print(f"Concluído: {sum(counts.values())} registro(s) copiados.")


if __name__ == "__main__":
    main()
