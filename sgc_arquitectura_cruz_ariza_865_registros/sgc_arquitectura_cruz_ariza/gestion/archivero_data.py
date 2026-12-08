from decimal import Decimal
from django.db.models import Q
from django.urls import reverse

from .models import Bitacora, Cliente, Contacto, Documento, Incidencia, Pago, Proyecto, Tramite


MESES_ES = (
    '',
    'Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun',
    'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic',
)


def formatear_fecha_corta(fecha) -> str:
    """Formatea una fecha en español corto, ej. '28 Nov 2026'."""
    if not fecha:
        return 'Sin fecha'
    return f"{fecha.day:02d} {MESES_ES[fecha.month]} {fecha.year}"


def inferir_tipo_archivo(nombre_archivo: str, tipo_doc: str = '') -> str:
    """Clasifica un documento en cad, pdf, img o doc para el estilo visual."""
    ext = nombre_archivo.rsplit('.', 1)[-1].lower() if '.' in nombre_archivo else ''
    if ext in ('dwg', 'dxf', 'rvt', 'skp', 'cad'):
        return 'cad'
    if ext == 'pdf':
        return 'pdf'
    if ext in ('jpg', 'jpeg', 'png', 'webp', 'gif'):
        return 'img'
    if tipo_doc == Documento.TipoDocumento.PLANO_EJECUTIVO:
        return 'cad'
    if tipo_doc == Documento.TipoDocumento.EVIDENCIA_OBRA:
        return 'img'
    return 'doc'


def inferir_arte_proyecto(nombre_obra: str, predeterminado: str = 'house') -> str:
    """Selecciona la ilustración arquitectónica SVG según el tipo de obra."""
    texto = (nombre_obra or '').lower()
    if any(k in texto for k in ('torre', 'edificio', 'multifamiliar', 'departamento', 'vertical')):
        return 'tower'
    if any(k in texto for k in ('casona', 'restauraci', 'comercial', 'centro', 'remodelaci')):
        return 'building'
    if any(k in texto for k in ('anteproyecto', 'plano', 'estructural', 'instalaci')):
        return 'blueprint'
    return predeterminado


def tema_proyecto(proyecto: Proyecto) -> str:
    """Asigna el color del lomo de la carpeta según estatus y etapa."""
    if proyecto.estatus == Proyecto.Estatus.CERRADO:
        return 'emerald'
    if proyecto.estatus == Proyecto.Estatus.PAUSADO:
        return 'amber'
    if proyecto.etapa_actual <= 2:
        return 'slate'
    if proyecto.etapa_actual <= 4:
        return 'navy'
    if proyecto.etapa_actual <= 6:
        return 'amber'
    return 'emerald'


def serializar_documento(doc: Documento) -> dict:
    """Serializa un Documento real para vista de tarjetas y modal de vista previa."""
    tipo_visual = inferir_tipo_archivo(doc.nombre_archivo, doc.tipo)
    notas = f"{doc.get_tipo_display()} · Etapa {doc.etapa}"
    if doc.tramite_id and doc.tramite:
        notas += f" · Trámite: {doc.tramite.tipo_tramite}"
    return {
        'id': f'd-{doc.pk}',
        'pk': doc.pk,
        'name': doc.nombre_archivo,
        'type': tipo_visual,
        'typeLabel': doc.get_tipo_display(),
        'date': formatear_fecha_corta(doc.fecha),
        'author': f'Etapa {doc.etapa}',
        'notes': notas,
        'downloadUrl': reverse('documento_descargar', args=[doc.pk]),
        'detailUrl': reverse('proyecto_detail', args=[doc.proyecto_id]),
    }


def serializar_carpeta_proyecto(
    proyecto: Proyecto,
    codigo_prefijo: str = 'PRY',
    arte_predeterminado: str = 'house',
    status_override: str | None = None,
    theme_override: str | None = None,
) -> dict:
    """Serializa un Proyecto con sus documentos reales como carpeta del CoverFlow."""
    docs = [serializar_documento(d) for d in proyecto.documentos.all()]
    status = status_override or f"{proyecto.get_estatus_display()} · {proyecto.porcentaje_avance}%"
    return {
        'id': f'{codigo_prefijo.lower()}-{proyecto.pk}',
        'pk': proyecto.pk,
        'code': f'{codigo_prefijo}-{proyecto.pk:03d}',
        'title': proyecto.nombre_obra,
        'client': proyecto.cliente.nombre,
        'status': status,
        'theme': theme_override or tema_proyecto(proyecto),
        'artType': inferir_arte_proyecto(proyecto.nombre_obra, arte_predeterminado),
        'description': f"{proyecto.get_etapa_actual_display()} · {proyecto.ubicacion}",
        'detailUrl': reverse('proyecto_detail', args=[proyecto.pk]),
        'uploadUrl': f"{reverse('proyecto_detail', args=[proyecto.pk])}#tab-docs",
        'files': docs,
    }


def serializar_lista_proyectos(proyectos) -> list[dict]:
    """Serializa cualquier queryset de proyectos (prefetched) para el carrusel 3D."""
    return [serializar_carpeta_proyecto(p) for p in proyectos]


def construir_gavetas_archivero(rol: str | None) -> list[dict]:
    """Construye las 5 gavetas del Archivero 3D usando registros reales de la base de datos."""
    proyectos = list(
        Proyecto.objects.select_related('cliente')
        .prefetch_related(
            'documentos__tramite',
            'tramites',
            'pagos',
            'bitacoras__empleado',
            'incidencias__empleado',
        )
        .order_by('-id_proyecto')
    )

    # Gaveta 01: Proyectos Activos (con respaldo a todos si no hay activos)
    activos = [p for p in proyectos if p.estatus == Proyecto.Estatus.ACTIVO]
    proyectos_g1 = activos if activos else proyectos
    carpetas_g1 = [serializar_carpeta_proyecto(p, 'PRY', 'house') for p in proyectos_g1]

    # Gaveta 02: Expedientes y Planos (prioriza obras con documentos digitales)
    proyectos_g2 = sorted(
        proyectos,
        key=lambda p: (len(list(p.documentos.all())) == 0, -p.pk),
    )
    carpetas_g2 = [
        serializar_carpeta_proyecto(
            p,
            'EXP',
            'blueprint',
            status_override=f"{p.documentos.count()} archivo{'s' if p.documentos.count() != 1 else ''}",
        )
        for p in proyectos_g2
    ]

    # Gaveta 03: Permisos y Trámites
    carpetas_g3 = []
    for p in proyectos:
        tramites = list(p.tramites.all())
        aprobados = sum(1 for t in tramites if t.estatus == Tramite.Estatus.APROBADO)
        rechazados = sum(1 for t in tramites if t.estatus == Tramite.Estatus.RECHAZADO)
        if tramites and aprobados == len(tramites):
            tema = 'emerald'
        elif rechazados:
            tema = 'navy'
        elif tramites:
            tema = 'amber'
        else:
            tema = 'slate'

        items_tramites = []
        for t in tramites:
            tipo_visual = 'cad' if t.estatus == Tramite.Estatus.APROBADO else (
                'pdf' if t.estatus == Tramite.Estatus.RECHAZADO else 'doc'
            )
            notas_t = f"{t.dependencia}"
            if t.folio:
                notas_t += f" · Folio: {t.folio}"
            notas_t += f" · Estatus: {t.get_estatus_display()}"
            items_tramites.append({
                'id': f'trm-{t.pk}',
                'name': t.tipo_tramite,
                'type': tipo_visual,
                'typeLabel': t.get_estatus_display(),
                'date': formatear_fecha_corta(t.fecha_ingreso),
                'author': f'Etapa {t.etapa}',
                'notes': notas_t,
                'detailUrl': f"{reverse('proyecto_detail', args=[p.pk])}#tab-tramites",
            })

        carpetas_g3.append({
            'id': f'trm-pry-{p.pk}',
            'pk': p.pk,
            'code': f'TRM-{p.pk:03d}',
            'title': p.nombre_obra,
            'client': p.cliente.nombre,
            'status': f'{aprobados}/{len(tramites)} aprobados',
            'theme': tema,
            'artType': 'doc',
            'description': f"Checklist normativo · {p.get_etapa_actual_display()}",
            'detailUrl': f"{reverse('proyecto_detail', args=[p.pk])}#tab-tramites",
            'files': items_tramites,
        })

    # Gaveta 04: Bitácora y Lecciones Aprendidas
    carpetas_g4 = []
    incidencias_con_leccion = list(
        Incidencia.objects.select_related('proyecto', 'empleado')
        .exclude(leccion_aprendida='')
        .order_by('-fecha', '-id_incidencia')[:40]
    )
    if incidencias_con_leccion:
        carpetas_g4.append({
            'id': 'bit-lecciones',
            'code': 'SGC-LECC',
            'title': 'Base de Conocimiento Técnico',
            'client': 'Lecciones Aprendidas',
            'status': f'{len(incidencias_con_leccion)} fichas',
            'theme': 'navy',
            'artType': 'building',
            'description': 'Criterios constructivos y soluciones técnicas documentadas en obra.',
            'detailUrl': reverse('bitacora_incidencias'),
            'files': [
                {
                    'id': f'inc-k-{inc.pk}',
                    'name': inc.titulo_tecnico,
                    'type': 'doc' if inc.resuelta else 'pdf',
                    'typeLabel': 'Resuelta' if inc.resuelta else 'Abierta',
                    'date': formatear_fecha_corta(inc.fecha),
                    'author': inc.empleado.nombre,
                    'notes': f"{inc.proyecto.nombre_obra} — {inc.leccion_aprendida}",
                    'detailUrl': reverse('bitacora_incidencias'),
                }
                for inc in incidencias_con_leccion
            ],
        })

    for p in proyectos:
        bits = list(p.bitacoras.all())
        incs = list(p.incidencias.all())
        if not bits and not incs:
            continue
        items_obra = []
        for inc in incs:
            items_obra.append({
                'id': f'inc-{inc.pk}',
                'name': f"[Incidencia] {inc.titulo_tecnico}",
                'type': 'doc' if inc.resuelta else 'pdf',
                'typeLabel': 'Resuelta' if inc.resuelta else 'Abierta',
                'date': formatear_fecha_corta(inc.fecha),
                'author': inc.empleado.nombre,
                'notes': inc.solucion or inc.descripcion,
                'detailUrl': f"{reverse('proyecto_detail', args=[p.pk])}#tab-obra",
            })
        for b in bits[:12]:
            items_obra.append({
                'id': f'bit-{b.pk}',
                'name': f"Bitácora · {formatear_fecha_corta(b.fecha)}",
                'type': 'cad' if b.cumplido_en_tiempo else 'pdf',
                'typeLabel': 'En tiempo' if b.cumplido_en_tiempo else 'Con atraso',
                'date': formatear_fecha_corta(b.fecha),
                'author': b.empleado.nombre,
                'notes': b.descripcion_avance,
                'detailUrl': f"{reverse('proyecto_detail', args=[p.pk])}#tab-obra",
            })
        carpetas_g4.append({
            'id': f'bit-pry-{p.pk}',
            'pk': p.pk,
            'code': f'OBR-{p.pk:03d}',
            'title': p.nombre_obra,
            'client': p.cliente.nombre,
            'status': f'{len(bits)} bit · {len(incs)} inc',
            'theme': 'emerald' if all(i.resuelta for i in incs) else 'amber',
            'artType': 'building',
            'description': f"Supervisión en campo e incidencias · {p.ubicacion}",
            'detailUrl': f"{reverse('proyecto_detail', args=[p.pk])}#tab-obra",
            'files': items_obra,
        })

    # Gaveta 05: Clientes y Administración (o Archivo General para Maestro)
    carpetas_g5 = []
    if rol != 'maestro':
        clientes = list(Cliente.objects.prefetch_related('proyectos').order_by('nombre'))
        carpetas_g5.append({
            'id': 'adm-clientes',
            'code': 'CLI-001',
            'title': 'Cartera de Clientes',
            'client': f'{len(clientes)} registrados',
            'status': 'Vigente',
            'theme': 'navy',
            'artType': 'doc',
            'description': 'Clientes activos y recurrentes del despacho con historial de obras.',
            'detailUrl': reverse('cliente_list'),
            'files': [
                {
                    'id': f'cli-{c.pk}',
                    'name': c.nombre,
                    'type': 'doc',
                    'typeLabel': c.get_fuente_referencia_display(),
                    'date': c.telefono,
                    'author': f'{c.proyectos.count()} obra(s)',
                    'notes': c.domicilio or c.correo or 'Cliente registrado en cartera.',
                    'detailUrl': reverse('cliente_edit', args=[c.pk]),
                }
                for c in clientes[:60]
            ],
        })

        contactos = list(Contacto.objects.order_by('nombre'))
        carpetas_g5.append({
            'id': 'adm-directorio',
            'code': 'DIR-001',
            'title': 'Directorio de Proveedores y Contratistas',
            'client': f'{len(contactos)} contactos',
            'status': 'Compartido',
            'theme': 'slate',
            'artType': 'doc',
            'description': 'Proveedores de materiales, laboratorios, maestros y gestores.',
            'detailUrl': reverse('contacto_list'),
            'files': [
                {
                    'id': f'con-{ct.pk}',
                    'name': ct.nombre,
                    'type': 'cad',
                    'typeLabel': ct.get_tipo_display(),
                    'date': ct.telefono,
                    'author': ct.get_tipo_display(),
                    'notes': ct.especialidad or 'Contacto del directorio del despacho.',
                    'detailUrl': reverse('contacto_list'),
                }
                for ct in contactos[:60]
            ],
        })

        for p in proyectos:
            pagos = list(p.pagos.all())
            if not pagos:
                continue
            ingresos = sum(
                (pg.monto for pg in pagos if pg.tipo_movimiento == Pago.TipoMovimiento.INGRESO_CLIENTE),
                Decimal('0.00'),
            )
            egresos = sum(
                (pg.monto for pg in pagos if pg.tipo_movimiento != Pago.TipoMovimiento.INGRESO_CLIENTE),
                Decimal('0.00'),
            )
            saldo = ingresos - egresos
            carpetas_g5.append({
                'id': f'adm-pry-{p.pk}',
                'pk': p.pk,
                'code': f'ADM-{p.pk:03d}',
                'title': p.nombre_obra,
                'client': p.cliente.nombre,
                'status': f'Saldo ${saldo:,.0f}',
                'theme': 'emerald' if saldo >= 0 else 'amber',
                'artType': 'doc',
                'description': f"Ingresos: ${ingresos:,.2f} · Gastos y rayas: ${egresos:,.2f}",
                'detailUrl': f"{reverse('proyecto_detail', args=[p.pk])}#tab-pagos",
                'files': [
                    {
                        'id': f'pag-{pg.pk}',
                        'name': f"${pg.monto:,.2f} · {pg.concepto}",
                        'type': 'doc' if pg.tipo_movimiento == Pago.TipoMovimiento.INGRESO_CLIENTE else 'pdf',
                        'typeLabel': pg.get_tipo_movimiento_display(),
                        'date': formatear_fecha_corta(pg.fecha),
                        'author': pg.get_tipo_movimiento_display(),
                        'notes': f"{p.nombre_obra} · Monto: ${pg.monto:,.2f}",
                        'detailUrl': f"{reverse('proyecto_detail', args=[p.pk])}#tab-pagos",
                    }
                    for pg in pagos[:30]
                ],
            })
        g5_title = 'CLIENTES Y ADMINISTRACIÓN'
        g5_sub = 'Cartera de clientes, rayas y directorio'
        g5_create = reverse('cliente_create')
    else:
        carpetas_g5 = [serializar_carpeta_proyecto(p, 'ARC', 'house') for p in proyectos]
        g5_title = 'ARCHIVO GENERAL DE OBRAS'
        g5_sub = 'Historial completo de proyectos'
        g5_create = reverse('proyecto_list')

    return [
        {
            'id': 'gav-1',
            'number': '01',
            'title': 'PROYECTOS ACTIVOS',
            'subtitle': 'Obras en curso y control de 8 etapas',
            'createUrl': reverse('proyecto_create') if rol != 'maestro' else None,
            'createLabel': 'Nuevo proyecto',
            'folders': carpetas_g1,
        },
        {
            'id': 'gav-2',
            'number': '02',
            'title': 'EXPEDIENTES Y PLANOS',
            'subtitle': 'Planos DWG, PDF, contratos y entregas',
            'createUrl': reverse('proyecto_create') if rol != 'maestro' else None,
            'createLabel': 'Nuevo expediente',
            'folders': carpetas_g2,
        },
        {
            'id': 'gav-3',
            'number': '03',
            'title': 'PERMISOS Y TRÁMITES',
            'subtitle': 'Licencias municipales, uso de suelo y DRO',
            'createUrl': reverse('proyecto_list'),
            'createLabel': 'Ver proyectos',
            'folders': carpetas_g3,
        },
        {
            'id': 'gav-4',
            'number': '04',
            'title': 'BITÁCORA Y LECCIONES',
            'subtitle': 'Supervisión en campo e incidencias resueltas',
            'createUrl': reverse('bitacora_incidencias'),
            'createLabel': 'Nueva ficha',
            'folders': carpetas_g4,
        },
        {
            'id': 'gav-5',
            'number': '05',
            'title': g5_title,
            'subtitle': g5_sub,
            'createUrl': g5_create,
            'createLabel': 'Nuevo cliente' if rol != 'maestro' else 'Ver obras',
            'folders': carpetas_g5,
        },
    ]


def buscar_en_archivero(termino: str, rol: str | None) -> list[dict]:
    """Búsqueda global rápida en proyectos, documentos, trámites, clientes e incidencias."""
    q = (termino or '').strip()
    if not q:
        return []

    resultados = []

    proyectos = Proyecto.objects.select_related('cliente').filter(
        Q(nombre_obra__icontains=q) | Q(ubicacion__icontains=q) | Q(cliente__nombre__icontains=q)
    )[:12]
    for p in proyectos:
        resultados.append({
            'type': 'folder',
            'title': p.nombre_obra,
            'sub': f"Gaveta 01 · PRY-{p.pk:03d} · {p.cliente.nombre}",
            'url': reverse('proyecto_detail', args=[p.pk]),
        })

    docs = Documento.objects.select_related('proyecto').filter(
        Q(nombre_archivo__icontains=q) | Q(tipo__icontains=q)
    )[:12]
    for d in docs:
        resultados.append({
            'type': 'file',
            'title': d.nombre_archivo,
            'sub': f"Expediente '{d.proyecto.nombre_obra}' · Etapa {d.etapa}",
            'url': f"{reverse('proyecto_detail', args=[d.proyecto_id])}#tab-docs",
        })

    tramites = Tramite.objects.select_related('proyecto').filter(
        Q(tipo_tramite__icontains=q) | Q(dependencia__icontains=q) | Q(folio__icontains=q)
    )[:10]
    for t in tramites:
        resultados.append({
            'type': 'doc',
            'title': t.tipo_tramite,
            'sub': f"Trámite · {t.proyecto.nombre_obra} · {t.get_estatus_display()}",
            'url': f"{reverse('proyecto_detail', args=[t.proyecto_id])}#tab-tramites",
        })

    incidencias = Incidencia.objects.select_related('proyecto').filter(
        Q(titulo_tecnico__icontains=q) | Q(leccion_aprendida__icontains=q) | Q(descripcion__icontains=q)
    )[:8]
    for inc in incidencias:
        resultados.append({
            'type': 'doc',
            'title': inc.titulo_tecnico,
            'sub': f"Bitácora y Lecciones · {inc.proyecto.nombre_obra}",
            'url': reverse('bitacora_incidencias') + f"?q={q}",
        })

    if rol != 'maestro':
        clientes = Cliente.objects.filter(
            Q(nombre__icontains=q) | Q(telefono__icontains=q)
        )[:8]
        for c in clientes:
            resultados.append({
                'type': 'user',
                'title': c.nombre,
                'sub': f"Cliente · {c.telefono}",
                'url': reverse('cliente_edit', args=[c.pk]),
            })

        contactos = Contacto.objects.filter(
            Q(nombre__icontains=q) | Q(especialidad__icontains=q)
        )[:6]
        for ct in contactos:
            resultados.append({
                'type': 'user',
                'title': ct.nombre,
                'sub': f"Directorio · {ct.get_tipo_display()}",
                'url': reverse('contacto_list') + f"?q={q}",
            })

    return resultados[:40]
