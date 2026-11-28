from datetime import datetime
from pathlib import Path
import shutil
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from config import EXPORT_DIR
from database.connection import get_connection
from services.entregable_functions import calcular_porcentaje_area, obtener_entregables_area


def _limpiar_nombre_carpeta(texto: str) -> str:
  # Conserva letras, números, espacios, guiones y guiones bajos; reemplaza caracteres inválidos por '_'
  chars = []
  for ch in (texto or "").strip():
    if ch.isalnum() or ch in (" ", "_", "-"):
      chars.append(ch)
    else:
      chars.append("_")
  limpio = " ".join("".join(chars).split()).replace(" ", "_")
  return limpio or "Area_Sin_Nombre"


def _datos_area(area_id: int) -> dict:
  with get_connection() as conn:
    fila = conn.execute(
        """
            SELECT a.id, a.nombre, a.tipo, COALESCE(p.nombre, '—') AS area_padre
            FROM areas a
            LEFT JOIN areas p ON a.area_padre_id = p.id
            WHERE a.id = ?
            """,
        (area_id,),
    ).fetchone()
  if not fila:
    raise ValueError("Área no encontrada.")
  return dict(fila)


def generar_pdf_informe_area(
    ruta_pdf: Path,
    area: dict,
    items: list[dict],
    avance: dict,
    generado_por: str,
):
  doc = SimpleDocTemplate(
      str(ruta_pdf),
      pagesize=A4,
      rightMargin=36,
      leftMargin=36,
      topMargin=36,
      bottomMargin=36,
  )
  styles = getSampleStyleSheet()
  historia = []

  historia.append(Paragraph("INFORME DE ENTREGA DE CARGO", styles["Title"]))
  historia.append(Spacer(1, 10))

  ficha = [
      ["Gerencia / Subgerencia:", area["nombre"]],
      ["Tipo:", area["tipo"]],
      ["Depende de:", area["area_padre"]],
      ["Generado por:", generado_por],
      ["Fecha de emisión:", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
      [
          "Avance:",
          (
              f"{avance['completados']} de {avance['total']} puntos"
              f" ({avance['porcentaje']}%)"
          ),
      ],
  ]
  tabla_ficha = Table(ficha, colWidths=[140, 360])
  tabla_ficha.setStyle(
      TableStyle([
          ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2F7")),
          ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
          ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
          ("PADDING", (0, 0), (-1, -1), 6),
      ])
  )
  historia.append(tabla_ficha)
  historia.append(Spacer(1, 16))

  historia.append(
      Paragraph("Detalle de Puntos Subidos y Pendientes", styles["Heading2"])
  )
  historia.append(Spacer(1, 8))

  filas = [["#", "Punto de Entrega", "Estado", "Archivo PDF", "Fecha Carga"]]
  for idx, item in enumerate(items, start=1):
    estado = "Subido" if item["completado"] == 1 else "Pendiente"
    archivo = item["archivo_nombre"] or "Sin archivo"
    fecha = item["fecha_actualizacion"] or "—"
    filas.append([str(idx), item["titulo"], estado, archivo, fecha])

  tabla_puntos = Table(
      filas, colWidths=[28, 175, 68, 144, 85], repeatRows=1
  )
  tabla_puntos.setStyle(
      TableStyle([
          ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B365D")),
          ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
          ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
          ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
          ("FONTSIZE", (0, 0), (-1, -1), 8.5),
          ("PADDING", (0, 0), (-1, -1), 5),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
      ])
  )
  historia.append(tabla_puntos)
  doc.build(historia)


def generar_carpeta_e_informe(area_id: int, generado_por: str) -> dict:
  area = _datos_area(area_id)
  items = obtener_entregables_area(area_id)
  avance = calcular_porcentaje_area(area_id)

  nombre_carpeta_area = _limpiar_nombre_carpeta(area["nombre"])
  carpeta = EXPORT_DIR / nombre_carpeta_area

  # Limpia la carpeta del área antes de armar el paquete vigente
  if carpeta.exists():
    shutil.rmtree(carpeta)
  carpeta.mkdir(parents=True, exist_ok=True)

  pdfs_incluidos = 0
  for idx, item in enumerate(items, start=1):
    ruta_origen_str = item.get("archivo_ruta")
    if item.get("completado") == 1 and ruta_origen_str:
      ruta_origen = Path(ruta_origen_str)
      if ruta_origen.exists():
        nombre_pdf = f"{idx:02d}_{_limpiar_nombre_carpeta(item['titulo'])}.pdf"
        shutil.copy2(ruta_origen, carpeta / nombre_pdf)
        pdfs_incluidos += 1

  ruta_informe = carpeta / f"00_Informe_{nombre_carpeta_area}.pdf"
  generar_pdf_informe_area(ruta_informe, area, items, avance, generado_por)

  # El .zip queda fuera de la carpeta del área para no incluirse a sí mismo
  sello = datetime.now().strftime("%Y%m%d_%H%M%S")
  archivo_zip_base = EXPORT_DIR / f"{nombre_carpeta_area}_{sello}"
  ruta_zip = shutil.make_archive(
      str(archivo_zip_base), "zip", root_dir=carpeta
  )

  return {
      "carpeta_ruta": str(carpeta),
      "informe_ruta": str(ruta_informe),
      "zip_ruta": ruta_zip,
      "pdfs_incluidos": pdfs_incluidos,
      "total_puntos": avance["total"],
      "porcentaje": avance["porcentaje"],
  }