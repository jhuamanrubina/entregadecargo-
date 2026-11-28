from database.connection import get_connection
from database.seed import verificar_password


def login_usuario(username: str, password: str) -> dict | None:
  user_clean = (username or "").strip()
  if not user_clean or not password:
    return None

  with get_connection() as conn:
    fila = conn.execute(
        """
            SELECT u.id, u.username, u.password_hash, u.nombre_completo, u.rol, u.area_id, u.activo,
                   a.nombre AS area_nombre
            FROM usuarios u
            LEFT JOIN areas a ON u.area_id = a.id
            WHERE u.username = ? AND u.activo = 1
            """,
        (user_clean,),
    ).fetchone()

  if not fila:
    return None

  if not verificar_password(password, fila["password_hash"]):
    return None

  datos = dict(fila)
  datos.pop("password_hash", None)
  return datos