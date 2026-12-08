import csv
import time
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from .archivero_data import (
    buscar_en_archivero,
    construir_gavetas_archivero,
    serializar_documento,
    serializar_lista_proyectos,
)

from .decorators import obtener_rol_usuario, rol_requerido
from .forms import (
    BitacoraForm,
    ClienteForm,
    ContactoForm,
    DocumentoUploadForm,
    IncidenciaForm,
    PagoForm,
    ProyectoContactoForm,
    ProyectoForm,
    TramiteForm,
)
from .models import (
    Bitacora,
    Cliente,
    Contacto,
    Documento,
    Empleado,
    Incidencia,
    Pago,
    Proyecto,
    Tramite,
)
from .services.supabase_storage import (
    obtener_url_descarga_temporal,
    subir_documento_expediente,
)


CHECKLIST_PLANTILLA_ETAPAS = [
    (1, 'Estudio de mecánica de suelos y levantamiento topográfico', 'Laboratorio / Despacho'),
    (2, 'Recepción de escrituras, INE y boleta predial', 'Auxiliar Administrativa'),
    (3, 'Alineamiento, número oficial y factibilidad de uso de suelo', 'Secretaría de Desarrollo Urbano'),
    (4, 'Validación de planos arquitectónicos, estructurales e instalaciones', 'Arquitecto Titular'),
    (5, 'Plan de Manejo de Residuos y Licencia de Construcción', 'Medio Ambiente / Desarrollo Urbano'),
    (6, 'Contratación de tomas provisionales de agua y energía eléctrica', 'Organismos Operadores'),
    (7, 'Supervisión estructural y control de calidad en campo', 'Arquitecto / Maestro de Obra'),
    (8, 'Aviso y Constancia Oficial de Terminación de Obra', 'Ayuntamiento'),
]


def _obtener_o_crear_empleado_usuario(user) -> Empleado:
    empleado = getattr(user, 'perfil_empleado', None)
    if empleado:
        return empleado
    empleado, _ = Empleado.objects.get_or_create(
        user=user,
        defaults={
            'nombre': user.get_full_name() or user.username,
            'rol': Empleado.Rol.ARQUITECTO if user.is_superuser else Empleado.Rol.MAESTRO,
        },
    )
    return empleado


@login_required
def dashboard(request):
    rol = obtener_rol_usuario(request.user)
    proyectos_activos = Proyecto.objects.select_related('cliente').filter(
        estatus=Proyecto.Estatus.ACTIVO
    )
    tramites_alerta = Tramite.objects.select_related('proyecto').filter(
        estatus__in=[Tramite.Estatus.PENDIENTE, Tramite.Estatus.EN_PROCESO]
    ).order_by('fecha_ingreso')[:8]
    incidencias_abiertas = Incidencia.objects.select_related('proyecto', 'empleado').filter(
        resuelta=False
    )[:6]

    total_clientes = Cliente.objects.count()
    clientes_recomendacion = Cliente.objects.filter(
        fuente_referencia=Cliente.FuenteReferencia.RECOMENDACION
    ).count()
    tasa_recomendacion = (
        round((clientes_recomendacion / total_clientes) * 100, 1) if total_clientes else 0
    )

    total_bitacoras = Bitacora.objects.count()
    bitacoras_cumplidas = Bitacora.objects.filter(cumplido_en_tiempo=True).count()
    cumplimiento_semanal = (
        round((bitacoras_cumplidas / total_bitacoras) * 100, 1) if total_bitacoras else 100
    )

    total_incidencias = Incidencia.objects.count()
    incidencias_resueltas = Incidencia.objects.filter(resuelta=True).count()
    porcentaje_incidencias_resueltas = (
        round((incidencias_resueltas / total_incidencias) * 100, 1) if total_incidencias else 100
    )

    archivero_gavetas = construir_gavetas_archivero(rol)
    total_proyectos = Proyecto.objects.count()
    total_documentos = Documento.objects.count()

    context = {
        'rol': rol,
        'proyectos_activos': proyectos_activos,
        'tramites_alerta': tramites_alerta,
        'incidencias_abiertas': incidencias_abiertas,
        'archivero_gavetas': archivero_gavetas,
        'total_proyectos': total_proyectos,
        'total_documentos': total_documentos,
        'kpi': {
            'activos': proyectos_activos.count(),
            'cerrados': Proyecto.objects.filter(estatus=Proyecto.Estatus.CERRADO).count(),
            'tasa_recomendacion': tasa_recomendacion,
            'cumplimiento_semanal': cumplimiento_semanal,
            'incidencias_resueltas_pct': porcentaje_incidencias_resueltas,
            'lecciones_documentadas': Incidencia.objects.exclude(leccion_aprendida='').count(),
        },
    }
    return render(request, 'gestion/dashboard.html', context)


@rol_requerido('arquitecto', 'auxiliar')
def cliente_list(request):
    q = request.GET.get('q', '').strip()
    clientes = Cliente.objects.prefetch_related('proyectos').all()
    if q:
        clientes = clientes.filter(
            Q(nombre__icontains=q) | Q(telefono__icontains=q) | Q(domicilio__icontains=q)
        )
    return render(request, 'gestion/cliente_list.html', {'clientes': clientes, 'q': q})


@rol_requerido('arquitecto', 'auxiliar')
def cliente_create_or_edit(request, pk=None):
    instancia = get_object_or_404(Cliente, pk=pk) if pk else None
    form = ClienteForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Datos del cliente guardados correctamente.')
        return redirect('cliente_list')
    return render(
        request,
        'gestion/cliente_form.html',
        {'form': form, 'titulo': 'Editar Cliente' if instancia else 'Nuevo Cliente'},
    )


@login_required
def proyecto_list(request):
    q = request.GET.get('q', '').strip()
    estatus = request.GET.get('estatus', '').strip()
    proyectos = (
        Proyecto.objects.select_related('cliente')
        .prefetch_related('documentos__tramite')
        .all()
    )
    if q:
        proyectos = proyectos.filter(
            Q(nombre_obra__icontains=q)
            | Q(ubicacion__icontains=q)
            | Q(cliente__nombre__icontains=q)
        )
    if estatus:
        proyectos = proyectos.filter(estatus=estatus)
    proyectos_lista = list(proyectos)
    return render(
        request,
        'gestion/proyecto_list.html',
        {
            'proyectos': proyectos_lista,
            'archivero_proyectos': serializar_lista_proyectos(proyectos_lista),
            'q': q,
            'estatus': estatus,
            'rol': obtener_rol_usuario(request.user),
        },
    )


@rol_requerido('arquitecto', 'auxiliar')
def proyecto_create_or_edit(request, pk=None):
    instancia = get_object_or_404(Proyecto, pk=pk) if pk else None
    form = ProyectoForm(request.POST or None, instance=instancia)
    if request.method == 'POST' and form.is_valid():
        es_nuevo = instancia is None
        proyecto = form.save()
        if es_nuevo:
            for etapa, tipo_tramite, dependencia in CHECKLIST_PLANTILLA_ETAPAS:
                Tramite.objects.create(
                    proyecto=proyecto,
                    etapa=etapa,
                    tipo_tramite=tipo_tramite,
                    dependencia=dependencia,
                    estatus=Tramite.Estatus.PENDIENTE,
                )
            messages.success(
                request,
                f'Proyecto "{proyecto.nombre_obra}" creado con su checklist base de las 8 etapas.',
            )
        else:
            messages.success(request, f'Proyecto "{proyecto.nombre_obra}" actualizado.')
        return redirect('proyecto_detail', pk=proyecto.pk)
    return render(
        request,
        'gestion/proyecto_form.html',
        {'form': form, 'titulo': 'Editar Proyecto' if instancia else 'Apertura de Nuevo Proyecto'},
    )


@login_required
def proyecto_detail(request, pk):
    inicio_consulta = time.perf_counter()
    proyecto = get_object_or_404(Proyecto.objects.select_related('cliente'), pk=pk)
    rol = obtener_rol_usuario(request.user)

    tramites = proyecto.tramites.all()
    documentos = proyecto.documentos.select_related('tramite').all()
    documentos_archivero = [serializar_documento(d) for d in documentos]
    pagos = proyecto.pagos.all()
    bitacoras = proyecto.bitacoras.select_related('empleado').all()
    incidencias = proyecto.incidencias.select_related('empleado').all()
    contactos_obra = proyecto.asignaciones_contacto.select_related('contacto').all()

    total_ingresos = pagos.filter(tipo_movimiento=Pago.TipoMovimiento.INGRESO_CLIENTE).aggregate(
        total=Sum('monto')
    )['total'] or Decimal('0.00')
    total_egresos = pagos.exclude(tipo_movimiento=Pago.TipoMovimiento.INGRESO_CLIENTE).aggregate(
        total=Sum('monto')
    )['total'] or Decimal('0.00')

    tiempo_localizacion_ms = round((time.perf_counter() - inicio_consulta) * 1000, 1)

    context = {
        'proyecto': proyecto,
        'rol': rol,
        'tramites': tramites,
        'documentos': documentos,
        'documentos_archivero': documentos_archivero,
        'pagos': pagos,
        'bitacoras': bitacoras,
        'incidencias': incidencias,
        'contactos_obra': contactos_obra,
        'total_ingresos': total_ingresos,
        'total_egresos': total_egresos,
        'saldo_obra': total_ingresos - total_egresos,
        'tiempo_localizacion_ms': tiempo_localizacion_ms,
        'form_tramite': TramiteForm(initial={'etapa': proyecto.etapa_actual}),
        'form_documento': DocumentoUploadForm(
            proyecto=proyecto, initial={'etapa': proyecto.etapa_actual}
        ),
        'form_pago': PagoForm(),
        'form_contacto': ProyectoContactoForm(),
    }
    return render(request, 'gestion/proyecto_detail.html', context)


@rol_requerido('arquitecto', 'auxiliar')
def proyecto_avanzar_etapa(request, pk):
    proyecto = get_object_or_404(Proyecto, pk=pk)
    if request.method == 'POST':
        accion = request.POST.get('accion')
        try:
            if accion == 'siguiente_etapa' and proyecto.etapa_actual < 8:
                proyecto.etapa_actual += 1
                proyecto.full_clean()
                proyecto.save()
                messages.success(
                    request, f'Obra avanzada a: {proyecto.get_etapa_actual_display()}'
                )
            elif accion == 'cerrar_obra':
                proyecto.estatus = Proyecto.Estatus.CERRADO
                proyecto.full_clean()
                proyecto.save()
                messages.success(
                    request, 'Proyecto cerrado oficialmente con constancia de terminación verificada.'
                )
        except ValidationError as exc:
            for errores in exc.message_dict.values():
                for err in errores:
                    messages.error(request, err)
    return redirect('proyecto_detail', pk=proyecto.pk)


@rol_requerido('arquitecto')
def proyecto_eliminar(request, pk):
    proyecto = get_object_or_404(Proyecto, pk=pk)
    if request.method == 'POST':
        try:
            nombre = proyecto.nombre_obra
            proyecto.delete()
            messages.success(request, f'Proyecto "{nombre}" eliminado.')
            return redirect('proyecto_list')
        except ValidationError as exc:
            messages.error(request, exc.message)
    return redirect('proyecto_detail', pk=proyecto.pk)


@rol_requerido('arquitecto', 'auxiliar')
def tramite_crear(request, proyecto_pk):
    proyecto = get_object_or_404(Proyecto, pk=proyecto_pk)
    if request.method == 'POST':
        form = TramiteForm(request.POST)
        if form.is_valid():
            tramite = form.save(commit=False)
            tramite.proyecto = proyecto
            tramite.save()
            messages.success(request, 'Trámite agregado al checklist del proyecto.')
        else:
            messages.error(request, 'Revisa los datos del trámite.')
    return redirect('proyecto_detail', pk=proyecto.pk)


@rol_requerido('arquitecto', 'auxiliar')
def tramite_cambiar_estatus(request, tramite_pk):
    tramite = get_object_or_404(Tramite, pk=tramite_pk)
    if request.method == 'POST':
        nuevo_estatus = request.POST.get('estatus')
        if nuevo_estatus in dict(Tramite.Estatus.choices):
            tramite.estatus = nuevo_estatus
            tramite.full_clean()
            tramite.save()
            messages.success(
                request, f'Trámite "{tramite.tipo_tramite}" marcado como {tramite.get_estatus_display()}.'
            )
    return redirect('proyecto_detail', pk=tramite.proyecto.pk)


@rol_requerido('arquitecto', 'auxiliar')
def documento_subir(request, proyecto_pk):
    proyecto = get_object_or_404(Proyecto, pk=proyecto_pk)
    if request.method == 'POST':
        form = DocumentoUploadForm(request.POST, request.FILES, proyecto=proyecto)
        if form.is_valid():
            archivo = form.cleaned_data['archivo']
            etapa = form.cleaned_data['etapa']
            try:
                nombre_original, ruta_storage = subir_documento_expediente(
                    proyecto.pk, etapa, archivo
                )
                doc = form.save(commit=False)
                doc.proyecto = proyecto
                doc.nombre_archivo = nombre_original
                doc.ubicacion = ruta_storage
                doc.save()
                messages.success(
                    request, f'Documento "{nombre_original}" indexado en el expediente digital.'
                )
            except Exception as exc:
                messages.error(request, f'Error al subir archivo a Supabase Storage: {exc}')
        else:
            messages.error(request, 'Formulario de documento inválido.')
    return redirect('proyecto_detail', pk=proyecto.pk)


@login_required
def documento_descargar(request, documento_pk):
    doc = get_object_or_404(Documento, pk=documento_pk)
    try:
        url_firmada = obtener_url_descarga_temporal(doc.ubicacion)
        if url_firmada:
            return redirect(url_firmada)
        messages.error(request, 'No fue posible generar el enlace de descarga en Supabase.')
    except Exception as exc:
        messages.error(request, f'Error de conexión con Supabase Storage: {exc}')
    return redirect('proyecto_detail', pk=doc.proyecto.pk)


@rol_requerido('arquitecto', 'auxiliar')
def pago_registrar(request, proyecto_pk):
    proyecto = get_object_or_404(Proyecto, pk=proyecto_pk)
    if request.method == 'POST':
        form = PagoForm(request.POST)
        if form.is_valid():
            pago = form.save(commit=False)
            pago.proyecto = proyecto
            pago.full_clean()
            pago.save()
            messages.success(request, f'Movimiento por ${pago.monto:,.2f} registrado.')
        else:
            for field, errors in form.errors.items():
                for err in errors:
                    messages.error(request, f'{field}: {err}')
    return redirect('proyecto_detail', pk=proyecto.pk)


@rol_requerido('arquitecto', 'auxiliar')
def exportar_pagos_csv(request, proyecto_pk):
    proyecto = get_object_or_404(Proyecto, pk=proyecto_pk)
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="estado_cuenta_proyecto_{proyecto.pk}.csv"'
    writer = csv.writer(response)
    writer.writerow(['Fecha', 'Tipo de Movimiento', 'Concepto', 'Monto'])
    for p in proyecto.pagos.all():
        writer.writerow([p.fecha, p.get_tipo_movimiento_display(), p.concepto, p.monto])
    return response


@login_required
def bitacora_incidencias_view(request):
    rol = obtener_rol_usuario(request.user)
    empleado = _obtener_o_crear_empleado_usuario(request.user)
    q = request.GET.get('q', '').strip()

    if request.method == 'POST':
        tipo_registro = request.POST.get('tipo_registro')
        if tipo_registro == 'bitacora':
            if rol not in ('arquitecto', 'maestro'):
                messages.error(request, 'Solo el Arquitecto o Maestro de Obra registran bitácora.')
                return redirect('bitacora_incidencias')
            form_b = BitacoraForm(request.POST)
            if form_b.is_valid():
                bit = form_b.save(commit=False)
                bit.empleado = empleado
                bit.save()
                messages.success(request, 'Avance registrado en la bitácora de obra.')
                return redirect('bitacora_incidencias')
        elif tipo_registro == 'incidencia':
            if rol not in ('arquitecto', 'maestro'):
                messages.error(request, 'Solo el Arquitecto o Maestro de Obra reportan incidencias.')
                return redirect('bitacora_incidencias')
            form_i = IncidenciaForm(request.POST)
            if form_i.is_valid():
                inc = form_i.save(commit=False)
                inc.empleado = empleado
                inc.save()
                messages.success(
                    request, 'Incidencia y conocimiento técnico documentados en la base del despacho.'
                )
                return redirect('bitacora_incidencias')

    bitacoras = Bitacora.objects.select_related('proyecto', 'empleado').all()
    incidencias = Incidencia.objects.select_related('proyecto', 'empleado').all()

    if q:
        incidencias = incidencias.filter(
            Q(titulo_tecnico__icontains=q)
            | Q(descripcion__icontains=q)
            | Q(solucion__icontains=q)
            | Q(leccion_aprendida__icontains=q)
            | Q(proyecto__nombre_obra__icontains=q)
        )
        bitacoras = bitacoras.filter(
            Q(descripcion_avance__icontains=q) | Q(proyecto__nombre_obra__icontains=q)
        )

    context = {
        'rol': rol,
        'q': q,
        'bitacoras': bitacoras[:25],
        'incidencias': incidencias,
        'form_bitacora': BitacoraForm(),
        'form_incidencia': IncidenciaForm(),
    }
    return render(request, 'gestion/bitacora_incidencias.html', context)


@rol_requerido('arquitecto', 'auxiliar')
def contacto_list(request):
    q = request.GET.get('q', '').strip()
    tipo = request.GET.get('tipo', '').strip()

    if request.method == 'POST':
        form = ContactoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Contacto agregado al directorio compartido del despacho.')
            return redirect('contacto_list')
    else:
        form = ContactoForm()

    contactos = Contacto.objects.prefetch_related('asignaciones_proyecto__proyecto').all()
    if q:
        contactos = contactos.filter(
            Q(nombre__icontains=q) | Q(especialidad__icontains=q) | Q(telefono__icontains=q)
        )
    if tipo:
        contactos = contactos.filter(tipo=tipo)

    return render(
        request,
        'gestion/contacto_list.html',
        {'contactos': contactos, 'form': form, 'q': q, 'tipo': tipo},
    )


@rol_requerido('arquitecto', 'auxiliar')
def proyecto_asignar_contacto(request, proyecto_pk):
    proyecto = get_object_or_404(Proyecto, pk=proyecto_pk)
    if request.method == 'POST':
        form = ProyectoContactoForm(request.POST)
        if form.is_valid():
            asignacion = form.save(commit=False)
            asignacion.proyecto = proyecto
            try:
                asignacion.save()
                messages.success(request, 'Contacto vinculado a la obra.')
            except Exception:
                messages.warning(request, 'Este contacto ya está asignado a este proyecto.')
    return redirect('proyecto_detail', pk=proyecto.pk)


@login_required
def archivero_buscar(request):
    rol = obtener_rol_usuario(request.user)
    q = request.GET.get('q', '')
    return JsonResponse({'results': buscar_en_archivero(q, rol)})
