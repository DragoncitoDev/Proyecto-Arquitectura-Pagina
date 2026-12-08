from django.contrib import admin
from .models import (
    Bitacora,
    Cliente,
    Contacto,
    Documento,
    Empleado,
    Incidencia,
    Pago,
    Proyecto,
    ProyectoContacto,
    Tramite,
)


class ProyectoContactoInline(admin.TabularInline):
    model = ProyectoContacto
    extra = 1


@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    list_display = ('id_proyecto', 'nombre_obra', 'cliente', 'etapa_actual', 'estatus', 'fecha_inicio')
    list_filter = ('estatus', 'etapa_actual')
    search_fields = ('nombre_obra', 'ubicacion', 'cliente__nombre')
    inlines = [ProyectoContactoInline]


@admin.register(Incidencia)
class IncidenciaAdmin(admin.ModelAdmin):
    list_display = ('titulo_tecnico', 'proyecto', 'empleado', 'fecha', 'resuelta')
    list_filter = ('resuelta', 'fecha')
    search_fields = ('titulo_tecnico', 'descripcion', 'solucion', 'leccion_aprendida')


admin.site.register(Empleado)
admin.site.register(Cliente)
admin.site.register(Contacto)
admin.site.register(Tramite)
admin.site.register(Documento)
admin.site.register(Pago)
admin.site.register(Bitacora)
