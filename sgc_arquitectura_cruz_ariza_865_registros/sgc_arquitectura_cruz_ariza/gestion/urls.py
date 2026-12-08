from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('clientes/', views.cliente_list, name='cliente_list'),
    path('clientes/nuevo/', views.cliente_create_or_edit, name='cliente_create'),
    path('clientes/<int:pk>/editar/', views.cliente_create_or_edit, name='cliente_edit'),
    path('proyectos/', views.proyecto_list, name='proyecto_list'),
    path('proyectos/nuevo/', views.proyecto_create_or_edit, name='proyecto_create'),
    path('proyectos/<int:pk>/', views.proyecto_detail, name='proyecto_detail'),
    path('proyectos/<int:pk>/editar/', views.proyecto_create_or_edit, name='proyecto_edit'),
    path('proyectos/<int:pk>/etapa/', views.proyecto_avanzar_etapa, name='proyecto_avanzar_etapa'),
    path('proyectos/<int:pk>/eliminar/', views.proyecto_eliminar, name='proyecto_eliminar'),
    path('proyectos/<int:proyecto_pk>/tramites/', views.tramite_crear, name='tramite_crear'),
    path('tramites/<int:tramite_pk>/estatus/', views.tramite_cambiar_estatus, name='tramite_cambiar_estatus'),
    path('proyectos/<int:proyecto_pk>/documentos/', views.documento_subir, name='documento_subir'),
    path('documentos/<int:documento_pk>/descargar/', views.documento_descargar, name='documento_descargar'),
    path('proyectos/<int:proyecto_pk>/pagos/', views.pago_registrar, name='pago_registrar'),
    path('proyectos/<int:proyecto_pk>/pagos/exportar-csv/', views.exportar_pagos_csv, name='exportar_pagos_csv'),
    path('proyectos/<int:proyecto_pk>/contactos/', views.proyecto_asignar_contacto, name='proyecto_asignar_contacto'),
    path('bitacora-incidencias/', views.bitacora_incidencias_view, name='bitacora_incidencias'),
    path('directorio/', views.contacto_list, name='contacto_list'),
    path('archivero/buscar/', views.archivero_buscar, name='archivero_buscar'),
]
