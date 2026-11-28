from datetime import datetime
from pathlib import Path
from config import UPLOADS_DIR
from database.connection import get_connection


def obtener_entregables_area(area_id: int) -> list[dict]:
  with get_connection() as conn:
    filas = conn.execute(
        """
            SELECT id, area_id, titulo, es_base, completado,
                   archivo_nombre, archivo_ruta, fecha_actualizacion
            FROM entregables
            WHERE area_id = ?
            ORDER BY id ASC
            """,
        (area_id,),
    ).fetchall()
  return [dict(f) for f in filas]


def agregar_punto_entregable(
    area_id: int, titulo: str, es_base: bool = False
) -> int:
  titulo_limpio = " ".join((titulo or "").split())
  if not titulo_limpio:
    raise ValueError("El nombre del punto no puede estar vacío.")

  with get_connection() as conn:
    cur = conn.execute(
        """
            INSERT INTO entregables (area_id, titulo, es_base, completado)
            VALUES (?, ?, ?, 0)
            """,
        (area_id, titulo_limpio, 1 if es_base else 0),
    )
    return cur.lastrowid


def eliminar_punto_entregable(entregable_id: int):
  with get_connection() as conn:
    conn.execute("DELETE FROM entregables WHERE id = ?", (entregable_id,))


def guardar_pdf_punto(entregable_id: int, area_id: int, archivo_subido):
  if archivo_subido is None:
    raise ValueError("Selecciona un archivo PDF.")

  carpeta_area = UPLOADS_DIR / f"area_{area_id}"
  carpeta_area.mkdir(parents=True, exist_ok=True)

  sello = datetime.now().strftime("%Y%m%d_%H%M%S")
  nombre_seguro = Path(archivo_subido.name).name.replace(" ", "_")
  nombre_disco = f"punto_{entregable_id}_{sello}_{nombre_seguro}"
  ruta_final = carpeta_area / nombre_disco

  ruta_final.write_bytes(archivo_subido.getvalue())

  with get_connection() as conn:
    conn.execute(
        """
            UPDATE entregables
            SET completado = 1,
                archivo_nombre = ?,
                archivo_ruta = ?,
                fecha_actualizacion = ?
            WHERE id = ?
            """,
        (
            archivo_subido.name,
            str(ruta_final),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            entregable_id,
        ),
    )


def calcular_porcentaje_area(area_id: int) -> dict:
  items = obtener_entregables_area(area_id)
  total = len(items)
  completados = sum(1 for i in items if i["completado"] == 1)
  porcentaje = round((completados / total) * 100, 1) if total > 0 else 0.0
  return {
      "total": total,
      "completados": completados,
      "porcentaje": porcentaje,
  }


def obtener_resumen_areas() -> list[dict]:
  with get_connection() as conn:
    filas = conn.execute(
        """
            SELECT
                a.id AS area_id,
                a.nombre AS area_nombre,
                a.tipo AS area_tipo,
                COALESCE(p.nombre, '—') AS area_padre,
                COUNT(e.id) AS total_puntos,
                COALESCE(SUM(e.completado), 0) AS puntos_subidos,
                MAX(e.fecha_actualizacion) AS ultima_actualizacion
            FROM areas a
            LEFT JOIN areas p ON a.area_padre_id = p.id
            LEFT JOIN entregables e ON e.area_id = a.id
            GROUP BY a.id, a.nombre, a.tipo, p.nombre
            ORDER BY a.tipo ASC, a.nombre ASC
            """
    ).fetchall()

  resumen = []
  for f in filas:
    item = dict(f)
    total = item["total_puntos"]
    subidos = item["puntos_subidos"]
    item["porcentaje"] = round((subidos / total) * 100, 1) if total > 0 else 0.0
    resumen.append(item)
  return resumen