import hashlib
import os
from database.connection import get_connection


def generar_hash_password(password: str, salt: str | None = None) -> str:
  if salt is None:
    salt = os.urandom(16).hex()
  dk = hashlib.pbkdf2_hmac(
      "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
  )
  return f"{salt}${dk.hex()}"


def verificar_password(password: str, password_hash: str) -> bool:
  try:
    salt, hash_hex = password_hash.split("$", 1)
  except ValueError:
    return False
  dk = hashlib.pbkdf2_hmac(
      "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
  )
  return dk.hex() == hash_hex


def cargar_datos_iniciales():
  with get_connection() as conn:
    # Usuario Administrador TI inicial
    conn.execute(
        """
            INSERT OR IGNORE INTO usuarios (username, password_hash, nombre_completo, rol, area_id, activo)
            VALUES (?, ?, ?, 'admin', NULL, 1)
            """,
        ("admin_ti", generar_hash_password("Admin123*"), "Administrador TI"),
    )

    # Usuario Gerencia Municipal inicial (solo lectura)
    conn.execute(
        """
            INSERT OR IGNORE INTO usuarios (username, password_hash, nombre_completo, rol, area_id, activo)
            VALUES (?, ?, ?, 'gerencia', NULL, 1)
            """,
        (
            "gerencia_muni",
            generar_hash_password("Gerencia123*"),
            "Gerencia Municipal",
        ),
    )