# Sistema de Gestión del Conocimiento (SGC) - Despacho Arq. Cruz Ariza Simon

Sistema web en Django + Supabase (PostgreSQL + Storage) con interfaz de Archivero Central para el control integral de obras, expedientes digitales, trámites, pagos y lecciones aprendidas.

## Puesta en marcha rápida

1. Crear y activar entorno virtual:
   ```bash
   python -m venv venv
   venv\Scripts\activate  # Windows
   source venv/bin/activate  # Linux/macOS
   pip install -r requirements.txt
   ```
2. Copiar `.env.example` a `.env` y colocar tus credenciales de Supabase (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`).
3. Ejecutar migraciones y cargar los **~860 registros de prueba**:
   ```bash
   python manage.py makemigrations gestion
   python manage.py migrate
   python manage.py cargar_datos_iniciales
   python manage.py runserver
   ```
   *(Opcional: ejecuta `python manage.py cargar_datos_iniciales --limpiar` si deseas limpiar y regenerar los datos de prueba).*

## Desglose de registros de prueba incluidos (`cargar_datos_iniciales`)
- **5 Usuarios y Empleados** del despacho (`arq_cruz`, `aux_maricruz`, `maestro_obra`, `residente_luis`, `maestro_raul`)
- **45 Clientes** con historial de referencia y contacto
- **25 Contactos** en directorio compartido (proveedores, laboratorios, contratistas y gestores)
- **30 Proyectos / Obras** distribuidos en las 8 etapas constructivas (activos, pausados y cerrados)
- **240 Trámites** normativos (checklist completo de 8 etapas por proyecto)
- **150 Documentos** indexados por etapa en expediente digital
- **180 Movimientos financieros** (anticipos, estimaciones, rayas semanales, materiales y derechos)
- **120 Registros de Bitácora** de supervisión en campo
- **60 Fichas de Incidencias y Lecciones Aprendidas** (base de conocimiento técnico)
- **90 Asignaciones** de proveedores y contratistas a obra
- **Total: 865 registros operativos.**

## Credenciales de acceso
- **Arquitecto titular (`arq_cruz` / `Cruz2026!`)**: acceso completo.
- **Auxiliar administrativa (`aux_maricruz` / `Auxiliar2026!`)**: clientes, proyectos, expedientes, trámites, pagos y directorio.
- **Maestro de obra (`maestro_obra` / `Maestro2026!`)**: consulta de obras y registro en bitácora e incidencias.
