from contextlib import contextmanager
import sqlite3
from config import DATA_DIR, DB_PATH, EXPORT_DIR, UPLOADS_DIR


@contextmanager
def get_connection():
  DATA_DIR.mkdir(parents=True, exist_ok=True)
  UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
  EXPORT_DIR.mkdir(parents=True, exist_ok=True)

  conn = sqlite3.connect(DB_PATH, check_same_thread=False)
  conn.row_factory = sqlite3.Row
  conn.execute("PRAGMA foreign_keys = ON;")
  try:
    yield conn
    conn.commit()
  except Exception:
    conn.rollback()
    raise
  finally:
    conn.close()


def crear_tablas():
  with get_connection() as conn:
    conn.executescript("""
            CREATE TABLE IF NOT EXISTS areas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                tipo TEXT NOT NULL,
                area_padre_id INTEGER REFERENCES areas(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                nombre_completo TEXT NOT NULL,
                rol TEXT NOT NULL CHECK (rol IN ('admin', 'area', 'gerencia')),
                area_id INTEGER REFERENCES areas(id) ON DELETE SET NULL,
                activo INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS entregables (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                area_id INTEGER NOT NULL REFERENCES areas(id) ON DELETE CASCADE,
                titulo TEXT NOT NULL,
                es_base INTEGER NOT NULL DEFAULT 0,
                completado INTEGER NOT NULL DEFAULT 0,
                archivo_nombre TEXT,
                archivo_ruta TEXT,
                fecha_actualizacion TEXT
            );
        """)