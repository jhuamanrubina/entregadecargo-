from database.connection import get_connection
from database.seed import generar_hash_password


def existe_area_con_nombre(nombre: str) -> bool:
  nombre_normalizado = " ".join((nombre or "").split()).lower()
  if not nombre_normalizado:
    return False

  with get_connection() as conn:
    fila = conn.execute(
        "SELECT id FROM areas WHERE LOWER(TRIM(nombre)) = ?",
        (nombre_normalizado,),
    ).fetchone()
  return fila is not None


def obtener_areas() -> list[dict]:
  with get_connection() as conn:
    filas = conn.execute(
        """
            SELECT a.id, a.nombre, a.tipo, a.area_padre_id,
                   COALESCE(p.nombre, '—') AS area_padre_nombre
            FROM areas a
            LEFT JOIN areas p ON a.area_padre_id = p.id
            ORDER BY a.tipo ASC, a.nombre ASC
            """
    ).fetchall()
  return [dict(f) for f in filas]


def registrar_area(
    nombre: str, tipo: str, area_padre_id: int | None = None
) -> int:
  nombre_limpio = " ".join((nombre or "").split())
  if not nombre_limpio:
    raise ValueError("El nombre del área es obligatorio.")

  if existe_area_con_nombre(nombre_limpio):
    raise ValueError(f"Ya existe un área registrada como '{nombre_limpio}'.")

  with get_connection() as conn:
    cur = conn.execute(
        """
            INSERT INTO areas (nombre, tipo, area_padre_id)
            VALUES (?, ?, ?)
            """,
        (nombre_limpio, tipo, area_padre_id),
    )
    return cur.lastrowid


def obtener_usuarios() -> list[dict]:
  with get_connection() as conn:
    filas = conn.execute(
        """
            SELECT u.id, u.username, u.nombre_completo, u.rol, u.area_id, u.activo,
                   COALESCE(a.nombre, '—') AS area_nombre
            FROM usuarios u
            LEFT JOIN areas a ON u.area_id = a.id
            ORDER BY u.id ASC
            """
    ).fetchall()
  return [dict(f) for f in filas]


def registrar_usuario(
    username: str,
    password: str,
    nombre_completo: str,
    rol: str,
    area_id: int | None = None,
) -> int:
  user_limpio = (username or "").strip()
  nombre_limpio = " ".join((nombre_completo or "").split())

  if not user_limpio or not nombre_limpio or not password:
    raise ValueError("Completa usuario, nombre completo y contraseña.")

  if rol == "area" and area_id is None:
    raise ValueError("El usuario de área debe tener un área asignada.")

  pwd_hash = generar_hash_password(password)
  with get_connection() as conn:
    cur = conn.execute(
        """
            INSERT INTO usuarios (username, password_hash, nombre_completo, rol, area_id, activo)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
        (user_limpio, pwd_hash, nombre_limpio, rol, area_id),
    )
    return cur.lastrowid


def cargar_estructura_area(area_id: int, puntos: list[str]) -> int:
  agregados = 0
  with get_connection() as conn:
    for punto in puntos:
      limpio = " ".join((punto or "").split())
      if not limpio:
        continue
      conn.execute(
          """
                INSERT INTO entregables (area_id, titulo, es_base, completado)
                VALUES (?, ?, 1, 0)
                """,
          (area_id, limpio),
      )
      agregados += 1
  return agregados