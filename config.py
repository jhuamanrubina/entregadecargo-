from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
UPLOADS_DIR = BASE_DIR / "uploads"
EXPORT_DIR = BASE_DIR / "exportaciones"
DB_PATH = DATA_DIR / "entrega_cargo.db"

APP_TITLE = "Entrega de Cargo Municipal"
TIPOS_AREA = ["Alta Direccion", "Gerencia", "Subgerencia", "Unidad / Oficina"]
ROLES = ["admin", "area", "gerencia"]