import uuid
from pathlib import Path
from django.conf import settings
from supabase import create_client, Client


def get_supabase_client() -> Client:
    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        raise RuntimeError(
            "Faltan SUPABASE_URL o SUPABASE_SERVICE_ROLE_KEY en las variables de entorno."
        )
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)


def subir_documento_expediente(proyecto_id: int, etapa: int, archivo) -> tuple[str, str]:
    client = get_supabase_client()
    bucket = settings.SUPABASE_BUCKET

    nombre_original = archivo.name
    extension = Path(nombre_original).suffix.lower()
    nombre_seguro = f"{uuid.uuid4().hex}{extension}"
    ruta_storage = f"proyectos/proyecto_{proyecto_id}/etapa_{etapa}/{nombre_seguro}"

    contenido = archivo.read()
    content_type = getattr(archivo, 'content_type', 'application/octet-stream')

    client.storage.from_(bucket).upload(
        path=ruta_storage,
        file=contenido,
        file_options={"content-type": content_type, "upsert": "false"},
    )
    return nombre_original, ruta_storage


def obtener_url_descarga_temporal(ruta_storage: str, expiracion_segundos: int = 3600) -> str:
    client = get_supabase_client()
    bucket = settings.SUPABASE_BUCKET
    respuesta = client.storage.from_(bucket).create_signed_url(ruta_storage, expiracion_segundos)
    return respuesta.get('signedURL') or respuesta.get('signedUrl', '')
