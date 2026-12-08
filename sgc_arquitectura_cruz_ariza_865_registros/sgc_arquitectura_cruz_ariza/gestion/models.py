from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Empleado(models.Model):
    class Rol(models.TextChoices):
        ARQUITECTO = 'arquitecto', 'Arquitecto Titular'
        AUXILIAR = 'auxiliar', 'Auxiliar Administrativa'
        MAESTRO = 'maestro', 'Maestro de Obra / Oficial'

    id_empleado = models.AutoField(primary_key=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='perfil_empleado',
        help_text='Usuario de acceso al sistema asociado a este colaborador.',
    )
    nombre = models.CharField(max_length=150)
    rol = models.CharField(max_length=20, choices=Rol.choices)
    telefono = models.CharField(max_length=25, blank=True)

    class Meta:
        db_table = 'empleado'
        verbose_name = 'Empleado'
        verbose_name_plural = 'Empleados'
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} ({self.get_rol_display()})"


class Cliente(models.Model):
    class FuenteReferencia(models.TextChoices):
        RECOMENDACION = 'recomendacion', 'Recomendación directa (boca en boca)'
        CLIENTE_PREVIO = 'cliente_previo', 'Cliente recurrente'
        OTRO = 'otro', 'Otro medio'

    id_cliente = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    telefono = models.CharField(max_length=25)
    correo = models.EmailField(blank=True)
    domicilio = models.TextField()
    fuente_referencia = models.CharField(
        max_length=30,
        choices=FuenteReferencia.choices,
        default=FuenteReferencia.RECOMENDACION,
    )

    class Meta:
        db_table = 'cliente'
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Contacto(models.Model):
    class TipoContacto(models.TextChoices):
        PROVEEDOR = 'proveedor', 'Proveedor de materiales'
        LABORATORIO = 'laboratorio', 'Laboratorio de mecánica de suelos / concretos'
        CONTRATISTA = 'contratista', 'Maestro de obra / Contratista'
        GESTOR = 'gestor', 'Dependencia / Gestor externo'

    id_contacto = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=150)
    tipo = models.CharField(max_length=30, choices=TipoContacto.choices)
    telefono = models.CharField(max_length=25)
    especialidad = models.CharField(max_length=120, blank=True)

    class Meta:
        db_table = 'contacto'
        verbose_name = 'Contacto'
        verbose_name_plural = 'Directorio de Contactos'
        ordering = ['nombre']

    def __str__(self):
        esp = f" - {self.especialidad}" if self.especialidad else ""
        return f"{self.nombre} ({self.get_tipo_display()}{esp})"


class Proyecto(models.Model):
    class Etapa(models.IntegerChoices):
        ETAPA_1 = 1, '1. Estudio preliminar y programa de necesidades'
        ETAPA_2 = 2, '2. Anteproyecto y recepción documental'
        ETAPA_3 = 3, '3. Alineamiento, número oficial y uso de suelo'
        ETAPA_4 = 4, '4. Proyecto ejecutivo completo'
        ETAPA_5 = 5, '5. Gestión ambiental y licencia de construcción'
        ETAPA_6 = 6, '6. Contratación de servicios básicos'
        ETAPA_7 = 7, '7. Ejecución y supervisión de obra en campo'
        ETAPA_8 = 8, '8. Cierre y constancia de terminación'

    class Estatus(models.TextChoices):
        ACTIVO = 'activo', 'En curso'
        PAUSADO = 'pausado', 'Pausado'
        CERRADO = 'cerrado', 'Cerrado / Entregado'

    id_proyecto = models.AutoField(primary_key=True)
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT,
        db_column='id_cliente',
        related_name='proyectos',
    )
    nombre_obra = models.CharField(max_length=180)
    ubicacion = models.TextField()
    etapa_actual = models.PositiveSmallIntegerField(
        choices=Etapa.choices,
        default=Etapa.ETAPA_1,
    )
    fecha_inicio = models.DateField(default=timezone.localdate)
    fecha_fin_estimada = models.DateField(null=True, blank=True)
    estatus = models.CharField(
        max_length=20,
        choices=Estatus.choices,
        default=Estatus.ACTIVO,
    )
    contactos = models.ManyToManyField(
        Contacto,
        through='ProyectoContacto',
        related_name='proyectos',
        blank=True,
    )

    class Meta:
        db_table = 'proyecto'
        verbose_name = 'Proyecto'
        verbose_name_plural = 'Proyectos'
        ordering = ['-id_proyecto']

    def __str__(self):
        return f"{self.nombre_obra} ({self.cliente.nombre})"

    @property
    def porcentaje_avance(self) -> int:
        if self.estatus == self.Estatus.CERRADO:
            return 100
        return int((self.etapa_actual / 8) * 100)

    def tiene_constancia_terminacion(self) -> bool:
        doc_existe = self.documentos.filter(
            tipo=Documento.TipoDocumento.CONSTANCIA_TERMINACION
        ).exists()
        tramite_aprobado = self.tramites.filter(
            etapa=self.Etapa.ETAPA_8,
            estatus=Tramite.Estatus.APROBADO,
        ).exists()
        return doc_existe or tramite_aprobado

    def tiene_historial_asociado(self) -> bool:
        return (
            self.tramites.exists()
            or self.documentos.exists()
            or self.pagos.exists()
            or self.bitacoras.exists()
            or self.incidencias.exists()
        )

    def clean(self):
        super().clean()
        if self.fecha_fin_estimada and self.fecha_inicio:
            if self.fecha_fin_estimada < self.fecha_inicio:
                raise ValidationError({
                    'fecha_fin_estimada': 'La fecha estimada de término no puede ser anterior a la fecha de inicio.'
                })

        if self.pk:
            anterior = Proyecto.objects.get(pk=self.pk)
            if self.etapa_actual > anterior.etapa_actual + 1:
                raise ValidationError({
                    'etapa_actual': (
                        f"El proyecto debe avanzar ordenadamente etapa por etapa. "
                        f"Etapa actual: {anterior.etapa_actual}; siguiente permitida: {anterior.etapa_actual + 1}."
                    )
                })

        if self.estatus == self.Estatus.CERRADO:
            if self.etapa_actual != self.Etapa.ETAPA_8:
                raise ValidationError({
                    'estatus': 'Para cerrar un proyecto primero debe alcanzar la Etapa 8 (Cierre y constancia de terminación).'
                })
            if not self.pk or not self.tiene_constancia_terminacion():
                raise ValidationError({
                    'estatus': (
                        'Regla de integridad: No se puede marcar el proyecto como cerrado sin haber '
                        'cargado la Constancia Oficial de Terminación en el expediente o aprobado el trámite de Etapa 8.'
                    )
                })

    def delete(self, *args, **kwargs):
        if self.tiene_historial_asociado():
            raise ValidationError(
                'No es posible eliminar un proyecto que ya cuenta con trámites, documentos, pagos, bitácora o incidencias registradas.'
            )
        return super().delete(*args, **kwargs)


class ProyectoContacto(models.Model):
    proyecto = models.ForeignKey(
        Proyecto,
        on_delete=models.CASCADE,
        db_column='id_proyecto',
        related_name='asignaciones_contacto',
    )
    contacto = models.ForeignKey(
        Contacto,
        on_delete=models.PROTECT,
        db_column='id_contacto',
        related_name='asignaciones_proyecto',
    )
    rol_en_obra = models.CharField(
        max_length=120,
        help_text='Ej. Suministro de concreto premezclado, Estudio de mecánica de suelos, Maestro albañil.',
    )

    class Meta:
        db_table = 'proyecto_contacto'
        verbose_name = 'Contacto asignado a obra'
        verbose_name_plural = 'Contactos asignados a obra'
        constraints = [
            models.UniqueConstraint(
                fields=['proyecto', 'contacto'],
                name='uq_proyecto_contacto',
            )
        ]

    def __str__(self):
        return f"{self.contacto.nombre} -> {self.proyecto.nombre_obra} ({self.rol_en_obra})"


class Tramite(models.Model):
    class Estatus(models.TextChoices):
        PENDIENTE = 'pendiente', 'Pendiente'
        EN_PROCESO = 'en proceso', 'En proceso'
        APROBADO = 'aprobado', 'Aprobado'
        RECHAZADO = 'rechazado', 'Rechazado'

    id_tramite = models.AutoField(primary_key=True)
    proyecto = models.ForeignKey(
        Proyecto,
        on_delete=models.PROTECT,
        db_column='id_proyecto',
        related_name='tramites',
    )
    etapa = models.PositiveSmallIntegerField(choices=Proyecto.Etapa.choices)
    tipo_tramite = models.CharField(max_length=160)
    dependencia = models.CharField(max_length=160)
    folio = models.CharField(max_length=80, blank=True)
    fecha_ingreso = models.DateField(null=True, blank=True)
    estatus = models.CharField(
        max_length=20,
        choices=Estatus.choices,
        default=Estatus.PENDIENTE,
    )

    class Meta:
        db_table = 'tramite'
        verbose_name = 'Trámite'
        verbose_name_plural = 'Trámites'
        ordering = ['etapa', 'id_tramite']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(estatus__in=['pendiente', 'en proceso', 'aprobado', 'rechazado']),
                name='chk_tramite_estatus_valido',
            )
        ]

    def __str__(self):
        return f"[Etapa {self.etapa}] {self.tipo_tramite} - {self.get_estatus_display()}"


class Documento(models.Model):
    class TipoDocumento(models.TextChoices):
        ESCRITURAS = 'escrituras', 'Escrituras del terreno'
        INE = 'ine', 'Identificación oficial (INE)'
        PREDIAL = 'predial', 'Boleta predial al corriente'
        ESTUDIO_SUELOS = 'estudio_suelos', 'Estudio de mecánica de suelos / Topografía'
        ANTEPROYECTO = 'anteproyecto', 'Anteproyecto aprobado'
        PLANO_EJECUTIVO = 'plano_ejecutivo', 'Plano arquitectónico / estructural / instalaciones'
        LICENCIA_OBRA = 'licencia_obra', 'Licencia de construcción / Plan de residuos'
        CONTRATO_SERVICIOS = 'contrato_servicios', 'Contrato de agua / energía eléctrica'
        CONSTANCIA_TERMINACION = 'constancia_terminacion', 'Constancia oficial de terminación de obra'
        EVIDENCIA_OBRA = 'evidencia_obra', 'Evidencia fotográfica / minuta de obra'
        OTRO = 'otro', 'Otro documento del expediente'

    id_documento = models.AutoField(primary_key=True)
    proyecto = models.ForeignKey(
        Proyecto,
        on_delete=models.PROTECT,
        db_column='id_proyecto',
        related_name='documentos',
    )
    tramite = models.ForeignKey(
        Tramite,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='id_tramite',
        related_name='documentos',
    )
    etapa = models.PositiveSmallIntegerField(
        choices=Proyecto.Etapa.choices,
        default=Proyecto.Etapa.ETAPA_2,
    )
    tipo = models.CharField(max_length=40, choices=TipoDocumento.choices)
    nombre_archivo = models.CharField(max_length=255)
    ubicacion = models.TextField(help_text='Ruta interna en bucket de Supabase Storage.')
    fecha = models.DateField(default=timezone.localdate)

    class Meta:
        db_table = 'documento'
        verbose_name = 'Documento'
        verbose_name_plural = 'Documentos'
        ordering = ['etapa', '-fecha', '-id_documento']

    def __str__(self):
        return f"{self.get_tipo_display()} - {self.nombre_archivo}"


class Pago(models.Model):
    class TipoMovimiento(models.TextChoices):
        INGRESO_CLIENTE = 'ingreso', 'Anticipo / Abono del cliente'
        RAYA_SEMANAL = 'raya', 'Pago de raya semanal (cuadrilla)'
        MATERIAL = 'material', 'Compra de material'
        TRAMITE_DERECHOS = 'derechos', 'Pago de derechos / licencias'
        OTRO_GASTO = 'otro_gasto', 'Otro gasto de obra'

    id_pago = models.AutoField(primary_key=True)
    proyecto = models.ForeignKey(
        Proyecto,
        on_delete=models.PROTECT,
        db_column='id_proyecto',
        related_name='pagos',
    )
    tipo_movimiento = models.CharField(
        max_length=20,
        choices=TipoMovimiento.choices,
        default=TipoMovimiento.RAYA_SEMANAL,
    )
    concepto = models.CharField(max_length=220)
    monto = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    fecha = models.DateField(default=timezone.localdate)

    class Meta:
        db_table = 'pago'
        verbose_name = 'Pago / Movimiento'
        verbose_name_plural = 'Pagos y Gastos'
        ordering = ['-fecha', '-id_pago']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(monto__gt=0),
                name='chk_pago_monto_positivo',
            )
        ]

    def clean(self):
        super().clean()
        if self.monto is not None and self.monto <= 0:
            raise ValidationError({'monto': 'El monto del pago debe ser mayor a cero ($0.00).'})

    def __str__(self):
        return f"{self.concepto} - ${self.monto:,.2f} ({self.fecha})"


class Bitacora(models.Model):
    id_bitacora = models.AutoField(primary_key=True)
    proyecto = models.ForeignKey(
        Proyecto,
        on_delete=models.PROTECT,
        db_column='id_proyecto',
        related_name='bitacoras',
    )
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.PROTECT,
        db_column='id_empleado',
        related_name='bitacoras',
    )
    fecha = models.DateField(default=timezone.localdate)
    descripcion_avance = models.TextField(
        help_text='Registro de niveles, plomos, escuadras, dosificación de mezclas, colados y acuerdos en sitio.'
    )
    cumplido_en_tiempo = models.BooleanField(
        default=True,
        help_text='Indica si la actividad semanal programada se cumplió conforme al plan.',
    )

    class Meta:
        db_table = 'bitacora'
        verbose_name = 'Registro de Bitácora'
        verbose_name_plural = 'Bitácora de Obra'
        ordering = ['-fecha', '-id_bitacora']

    def __str__(self):
        return f"Bitácora {self.proyecto.nombre_obra} ({self.fecha})"


class Incidencia(models.Model):
    id_incidencia = models.AutoField(primary_key=True)
    proyecto = models.ForeignKey(
        Proyecto,
        on_delete=models.PROTECT,
        db_column='id_proyecto',
        related_name='incidencias',
    )
    empleado = models.ForeignKey(
        Empleado,
        on_delete=models.PROTECT,
        db_column='id_empleado',
        related_name='incidencias',
    )
    titulo_tecnico = models.CharField(
        max_length=180,
        help_text='Ej. Resolución estructural de claro de 8 m sin columnas intermedias.',
    )
    descripcion = models.TextField(
        help_text='Descripción del imprevisto constructivo, condición de suelo o cambio solicitado por el cliente.'
    )
    solucion = models.TextField(
        blank=True,
        help_text='Solución estructural o constructiva aplicada en campo.',
    )
    leccion_aprendida = models.TextField(
        blank=True,
        help_text='Criterio técnico reutilizable para futuras obras del despacho (Externalización Nonaka-Takeuchi).',
    )
    fecha = models.DateField(default=timezone.localdate)
    resuelta = models.BooleanField(default=False)

    class Meta:
        db_table = 'incidencia'
        verbose_name = 'Incidencia / Lección Aprendida'
        verbose_name_plural = 'Incidencias y Lecciones Aprendidas'
        ordering = ['resuelta', '-fecha', '-id_incidencia']

    def save(self, *args, **kwargs):
        if self.solucion.strip() and self.leccion_aprendida.strip():
            self.resuelta = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.titulo_tecnico} ({self.proyecto.nombre_obra})"
