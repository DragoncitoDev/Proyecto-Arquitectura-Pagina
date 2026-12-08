import random
from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from gestion.models import (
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


class Command(BaseCommand):
    help = 'Crea los 3 perfiles del despacho y genera ~820 registros realistas de prueba.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--limpiar',
            action='store_true',
            help='Elimina los registros de negocio previos antes de cargar los datos de prueba.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options.get('limpiar'):
            ProyectoContacto.objects.all().delete()
            Incidencia.objects.all().delete()
            Bitacora.objects.all().delete()
            Pago.objects.all().delete()
            Documento.objects.all().delete()
            Tramite.objects.all().delete()
            Proyecto.objects.all().delete()
            Contacto.objects.all().delete()
            Cliente.objects.all().delete()
            self.stdout.write(self.style.WARNING('Registros previos eliminados.'))

        # 1. Usuarios y Empleados base del despacho (3 perfiles principales + 2 auxiliares/residentes)
        usuarios_config = [
            ('arq_cruz', 'Cruz2026!', 'Cruz Ariza Simon', Empleado.Rol.ARQUITECTO, '222-100-0101', True),
            ('aux_maricruz', 'Auxiliar2026!', 'Maricruz Ariza Reyes', Empleado.Rol.AUXILIAR, '222-100-0102', False),
            ('maestro_obra', 'Maestro2026!', 'Maestro José Hernández', Empleado.Rol.MAESTRO, '222-100-0103', False),
            ('residente_luis', 'Residente2026!', 'Arq. Luis Fernando Morales', Empleado.Rol.ARQUITECTO, '222-100-0104', False),
            ('maestro_raul', 'Maestro2026!', 'Maestro Raúl Ramírez', Empleado.Rol.MAESTRO, '222-100-0105', False),
        ]

        empleados_lista = []
        empleados_por_rol = {}
        for username, password, nombre_completo, rol, tel, is_super in usuarios_config:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': nombre_completo,
                    'is_staff': is_super,
                    'is_superuser': is_super,
                },
            )
            if created:
                user.set_password(password)
                user.save()
            emp, _ = Empleado.objects.get_or_create(
                user=user,
                defaults={'nombre': nombre_completo, 'rol': rol, 'telefono': tel},
            )
            empleados_lista.append(emp)
            empleados_por_rol.setdefault(rol, []).append(emp)

        if Proyecto.objects.count() >= 25:
            self.stdout.write(
                self.style.SUCCESS(
                    'La base de datos ya contiene datos de prueba cargados. Usa --limpiar si deseas regenerarlos.'
                )
            )
            return

        rng = random.Random(202612)
        hoy = date.today()

        # 2. Catálogos realistas de Puebla / Cholula / Atlixco
        nombres_clientes = [
            'Familia Mendoza Ortega', 'Ing. Roberto Ramírez Castrejón', 'Dra. Patricia Valenzuela Soto',
            'Arq. Héctor Domínguez Luna', 'Lic. Mariana Cortés Aguilar', 'Familia Sánchez Delgadillo',
            'Dr. Alejandro Navarro Pérez', 'C.P. Sofía Guzmán Benítez', 'Familia Torres Villalobos',
            'Ing. Carlos Alberto Reyes', 'Mtra. Gabriela Espinosa León', 'Familia Jiménez Palacios',
            'Dr. Fernando Orozco Salgado', 'Lic. Daniela Paredes Ríos', 'Familia Morales Cabrera',
            'Ing. Jorge Luis Hernández', 'Arq. Valeria Bautista Cruz', 'Familia Vargas Montesinos',
            'Dra. Claudia Pacheco Méndez', 'Lic. Eduardo Zamora Flores', 'Familia Herrera Cárdenas',
            'Ing. Ricardo Lozano Peña', 'Mtra. Lorena Fuentes Chávez', 'Familia Ortiz Mejía',
            'Dr. Miguel Ángel Silva', 'Lic. Paola Domínguez Nava', 'Familia Rojas Velasco',
            'Ing. Arturo Cisneros Tapia', 'Dra. Fernanda Solís Bernal', 'Familia Aguilar Márquez',
            'C.P. Mauricio Vázquez Ruiz', 'Lic. Natalia Ibarra Campos', 'Familia Castillo Medina',
            'Ing. Sergio Montoya Ochoa', 'Mtra. Adriana Delgado Juárez', 'Familia Cruz Gallardo',
            'Dr. Ernesto Padilla Mora', 'Lic. Diana Álvarez Ponce', 'Familia Guerrero Camacho',
            'Ing. Hugo Santana Lara', 'Dra. Karla Trevino Esquivel', 'Familia Luna Arellano',
            'Lic. Rodrigo Cervantes Cruz', 'Mtra. Alejandra Rosales Soto', 'Familia Nieto Escobar',
        ]

        colonias_puebla = [
            'Lomas de Angelópolis II, San Andrés Cholula, Pue.',
            'Lomas de Angelópolis III, Santa Clara Ocoyucan, Pue.',
            'Fracc. Zavaleta, Puebla, Pue.',
            'Col. La Paz, Puebla, Pue.',
            'Residencial El Cristo, Atlixco, Pue.',
            'San Pedro Cholula Centro, Pue.',
            'Fracc. Camino Real a Cholula, Puebla, Pue.',
            'Col. Anzures, Puebla, Pue.',
            'Fracc. Las Ánimas, Puebla, Pue.',
            'Residencial Haras Ciudad Ecológica, Puebla, Pue.',
            'Col. Huexotitla, Puebla, Pue.',
            'Fracc. Bosques de Angelópolis, Puebla, Pue.',
            'Residencial La Vista Country Club, San Andrés Cholula, Pue.',
            'Col. El Mirador, Puebla, Pue.',
            'Fracc. Campestre Morillotla, San Andrés Cholula, Pue.',
        ]

        fuentes = [
            Cliente.FuenteReferencia.RECOMENDACION,
            Cliente.FuenteReferencia.RECOMENDACION,
            Cliente.FuenteReferencia.RECOMENDACION,
            Cliente.FuenteReferencia.RECOMENDACION,
            Cliente.FuenteReferencia.CLIENTE_PREVIO,
            Cliente.FuenteReferencia.OTRO,
        ]

        clientes = []
        for idx, nombre in enumerate(nombres_clientes, start=1):
            tel = f"222-{rng.randint(200, 899)}-{rng.randint(1000, 9999)}"
            slug = nombre.lower().replace(' ', '.').replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u').replace('ñ', 'n')
            slug = ''.join(ch for ch in slug if ch.isalnum() or ch == '.')
            c = Cliente.objects.create(
                nombre=nombre,
                telefono=tel,
                correo=f"{slug[:24]}@cliente-ejemplo.mx",
                domicilio=f"Calle {rng.randint(1, 45)} #{rng.randint(100, 950)}, {rng.choice(colonias_puebla)}",
                fuente_referencia=rng.choice(fuentes),
            )
            clientes.append(c)

        # 3. Directorio Compartido de Contactos (25 contactos)
        contactos_data = [
            ('Laboratorio Geotécnico de Puebla', Contacto.TipoContacto.LABORATORIO, 'Mecánica de suelos y pruebas de cilindros f\'c'),
            ('Concretos Premezclados del Sur', Contacto.TipoContacto.PROVEEDOR, 'Concreto estructural y bombeo telescópico'),
            ('Aceros y Perfiles Angelópolis', Contacto.TipoContacto.PROVEEDOR, 'Varilla corrugada, vigas IPR y malla electrosoldada'),
            ('Materiales para Construcción La Paz', Contacto.TipoContacto.PROVEEDOR, 'Cemento, mortero, tabique rojo recocido y agregados'),
            ('Maestro Albañil Rigoberto Mendoza', Contacto.TipoContacto.CONTRATISTA, 'Cimentación, estructura y albañilería gruesa'),
            ('Maestro Fierrero Donaciano Pérez', Contacto.TipoContacto.CONTRATISTA, 'Habilitado y armado de acero estructural'),
            ('Instalaciones Hidrosanitarias Cholula', Contacto.TipoContacto.CONTRATISTA, 'Redes hidráulicas PPR, sanitarias y cisternas'),
            ('Ingeniería Eléctrica Residencial Pue', Contacto.TipoContacto.CONTRATISTA, 'Acometidas CFE, tableros y canalizaciones'),
            ('Cancelería y Aluminio Línea Española', Contacto.TipoContacto.PROVEEDOR, 'Ventanería de aluminio y cristal templado'),
            ('Carpintería Fina San Pedro', Contacto.TipoContacto.CONTRATISTA, 'Puertas de intercomunicación, closets y cocina integral'),
            ('Gestoría Urbana y DRO Puebla', Contacto.TipoContacto.GESTOR, 'Licencias de construcción, alineamientos y terminación'),
            ('Topografía y Geodesia del Valle', Contacto.TipoContacto.LABORATORIO, 'Levantamientos topográficos con estación total y dron'),
            ('Impermeabilizantes y Recubrimientos Sur', Contacto.TipoContacto.PROVEEDOR, 'Impermeabilización prefabricada y aditivos para concreto'),
            ('Pisos, Azulejos y Mármoles Puebla', Contacto.TipoContacto.PROVEEDOR, 'Porcelanatos, piedra natural y recubrimientos'),
            ('Maestro Yesero y Acabados Finos', Contacto.TipoContacto.CONTRATISTA, 'Aplanados de yeso, pasta texturizada y plafones'),
            ('Herrería Estructural y Arquitectónica', Contacto.TipoContacto.CONTRATISTA, 'Portones automatizados, barandales y pérgolas'),
            ('Laboratorio de Control de Calidad R&M', Contacto.TipoContacto.LABORATORIO, 'Ensaye de compresión de concretos y compactación'),
            ('Plomería y Equipos Hidroneumáticos', Contacto.TipoContacto.PROVEEDOR, 'Bombas sumergibles, calentadores solares y tinacos'),
            ('Renta de Maquinaria Ligera Puebla', Contacto.TipoContacto.PROVEEDOR, 'Revolvedoras, vibradores, bailarinas y andamios'),
            ('Excavaciones y Terracerías Atlixco', Contacto.TipoContacto.CONTRATISTA, 'Excavación con retroexcavadora y acarreo de escombro'),
            ('Gestoría Ambiental y Manejo de Residuos', Contacto.TipoContacto.GESTOR, 'Plan de manejo de residuos de construcción (PMR)'),
            ('Iluminación Arquitectónica LED Pue', Contacto.TipoContacto.PROVEEDOR, 'Luminarias empotrables, tiras LED y automatización'),
            ('Pinturas y Acabados Vinílicos del Centro', Contacto.TipoContacto.PROVEEDOR, 'Pintura vinílica, esmaltes y selladores acrílicos'),
            ('Jardinería y Paisajismo Residencial', Contacto.TipoContacto.CONTRATISTA, 'Diseño de áreas verdes y sistemas de riego'),
            ('Fletes y Acarreos Materiales Pue', Contacto.TipoContacto.PROVEEDOR, 'Transporte de agregados, grava, arena y tepetate'),
        ]

        contactos = []
        for nombre_c, tipo_c, esp_c in contactos_data:
            c_obj = Contacto.objects.create(
                nombre=nombre_c,
                tipo=tipo_c,
                telefono=f"222-{rng.randint(210, 899)}-{rng.randint(1000, 9999)}",
                especialidad=esp_c,
            )
            contactos.append(c_obj)

        # 4. Proyectos / Obras (30 proyectos distribuidos en etapas 1 a 8)
        tipos_obra = [
            'Casa Habitación Residencial', 'Residencia Unifamiliar 2 Niveles', 'Vivienda Campestre con Terraza',
            'Remodelación y Ampliación Residencial', 'Casa Contemporánea con Doble Altura',
            'Residencia Minimalista', 'Vivienda Multifamiliar 3 Departamentos', 'Casa Habitación con Jardín Central',
        ]

        proyectos = []
        for i in range(1, 31):
            cliente = clientes[(i - 1) % len(clientes)]
            colonia = rng.choice(colonias_puebla)
            nombre_obra = f"{rng.choice(tipos_obra)} #{i:02d} - {colonia.split(',')[0]}"
            if i <= 6:
                etapa = 8
                estatus = Proyecto.Estatus.CERRADO
                dias_atras = rng.randint(240, 520)
                fecha_inicio = hoy - timedelta(days=dias_atras)
                fecha_fin = fecha_inicio + timedelta(days=rng.randint(180, 240))
            elif i <= 26:
                etapa = rng.randint(2, 8)
                estatus = Proyecto.Estatus.ACTIVO
                dias_atras = rng.randint(20, 210)
                fecha_inicio = hoy - timedelta(days=dias_atras)
                fecha_fin = hoy + timedelta(days=rng.randint(30, 180))
            else:
                etapa = rng.randint(3, 6)
                estatus = Proyecto.Estatus.PAUSADO
                dias_atras = rng.randint(90, 220)
                fecha_inicio = hoy - timedelta(days=dias_atras)
                fecha_fin = hoy + timedelta(days=rng.randint(60, 160))

            p = Proyecto.objects.create(
                cliente=cliente,
                nombre_obra=nombre_obra,
                ubicacion=f"Lote {rng.randint(1, 60)}, Manzana {rng.randint(1, 18)}, {colonia}",
                etapa_actual=etapa,
                fecha_inicio=fecha_inicio,
                fecha_fin_estimada=fecha_fin,
                estatus=estatus,
            )
            proyectos.append(p)

        # 5. Checklist de 8 Trámites por cada proyecto (30 * 8 = 240 trámites)
        plantilla_tramites = [
            (1, 'Estudio de mecánica de suelos y levantamiento topográfico', 'Laboratorio / Despacho'),
            (2, 'Recepción de escrituras, INE y boleta predial', 'Auxiliar Administrativa'),
            (3, 'Alineamiento, número oficial y factibilidad de uso de suelo', 'Secretaría de Desarrollo Urbano'),
            (4, 'Validación de planos arquitectónicos, estructurales e instalaciones', 'Arquitecto Titular'),
            (5, 'Plan de Manejo de Residuos y Licencia de Construcción', 'Medio Ambiente / Desarrollo Urbano'),
            (6, 'Contratación de tomas provisionales de agua y energía eléctrica', 'Organismos Operadores'),
            (7, 'Supervisión estructural y control de calidad en campo', 'Arquitecto / Maestro de Obra'),
            (8, 'Aviso y Constancia Oficial de Terminación de Obra', 'Ayuntamiento'),
        ]

        tramites_bulk = []
        for p in proyectos:
            for etapa_num, tipo_t, dep_t in plantilla_tramites:
                if p.estatus == Proyecto.Estatus.CERRADO or etapa_num < p.etapa_actual:
                    est_t = Tramite.Estatus.APROBADO
                    folio_t = f"FOL-{p.pk:02d}{etapa_num}-{rng.randint(1000, 9999)}"
                    f_ing = p.fecha_inicio + timedelta(days=etapa_num * 12)
                elif etapa_num == p.etapa_actual:
                    est_t = rng.choice([Tramite.Estatus.EN_PROCESO, Tramite.Estatus.PENDIENTE, Tramite.Estatus.APROBADO])
                    folio_t = f"TRM-{p.pk:02d}{etapa_num}-{rng.randint(100, 999)}" if est_t != Tramite.Estatus.PENDIENTE else ''
                    f_ing = hoy - timedelta(days=rng.randint(2, 18)) if est_t != Tramite.Estatus.PENDIENTE else None
                else:
                    est_t = Tramite.Estatus.PENDIENTE
                    folio_t = ''
                    f_ing = None

                tramites_bulk.append(
                    Tramite(
                        proyecto=p,
                        etapa=etapa_num,
                        tipo_tramite=tipo_t,
                        dependencia=dep_t,
                        folio=folio_t,
                        fecha_ingreso=f_ing,
                        estatus=est_t,
                    )
                )
        Tramite.objects.bulk_create(tramites_bulk)

        # 6. Documentos Indexados (150 registros simulando archivos en Supabase Storage)
        tipos_doc_catalogo = [
            (1, Documento.TipoDocumento.ESTUDIO_SUELOS, 'Estudio_Mecanica_Suelos_y_Topografia.pdf'),
            (2, Documento.TipoDocumento.ESCRITURAS, 'Escrituras_Publicas_Terreno_Notaria.pdf'),
            (2, Documento.TipoDocumento.PREDIAL, 'Boleta_Predial_Al_Corriente_2026.pdf'),
            (3, Documento.TipoDocumento.ANTEPROYECTO, 'Anteproyecto_Arquitectonico_Aprobado.pdf'),
            (4, Documento.TipoDocumento.PLANO_EJECUTIVO, 'Planos_Ejecutivos_Arq_Est_Inst_Rev2.dwg'),
            (5, Documento.TipoDocumento.LICENCIA_OBRA, 'Licencia_Construccion_Mayor_Sellada.pdf'),
            (6, Documento.TipoDocumento.CONTRATO_SERVICIOS, 'Contrato_Toma_Agua_y_Medidor_CFE.pdf'),
            (7, Documento.TipoDocumento.EVIDENCIA_OBRA, 'Reporte_Fotografico_Armado_Losa.jpg'),
            (8, Documento.TipoDocumento.CONSTANCIA_TERMINACION, 'Constancia_Oficial_Terminacion_Obra.pdf'),
        ]

        docs_bulk = []
        for p in proyectos:
            docs_disponibles = [d for d in tipos_doc_catalogo if d[0] <= p.etapa_actual]
            if not docs_disponibles:
                docs_disponibles = [tipos_doc_catalogo[0]]
            seleccion = docs_disponibles[:5] if len(docs_disponibles) >= 5 else docs_disponibles
            for etapa_d, tipo_d, nombre_arch in seleccion:
                fecha_doc = p.fecha_inicio + timedelta(days=etapa_d * 10)
                if fecha_doc > hoy:
                    fecha_doc = hoy - timedelta(days=rng.randint(1, 10))
                docs_bulk.append(
                    Documento(
                        proyecto=p,
                        etapa=etapa_d,
                        tipo=tipo_d,
                        nombre_archivo=f"PRY{p.pk:02d}_E{etapa_d}_{nombre_arch}",
                        ubicacion=f"proyectos/{p.pk}/etapa_{etapa_d}/{nombre_arch}",
                        fecha=fecha_doc,
                    )
                )
        Documento.objects.bulk_create(docs_bulk)

        # 7. Pagos, Anticipos y Rayas Semanales (180 movimientos financieros)
        conceptos_gasto = [
            (Pago.TipoMovimiento.RAYA_SEMANAL, 'Raya semanal cuadrilla albañilería y fierreros', (16500, 34000)),
            (Pago.TipoMovimiento.MATERIAL, 'Suministro de concreto premezclado f\'c=250 kg/cm2', (22000, 58000)),
            (Pago.TipoMovimiento.MATERIAL, 'Compra de varilla corrugada 3/8" y 1/2", alambrón y cemento', (14000, 42000)),
            (Pago.TipoMovimiento.MATERIAL, 'Tabique rojo recocido, arena, grava y mortero', (8500, 19500)),
            (Pago.TipoMovimiento.TRAMITE_DERECHOS, 'Pago de derechos municipales de licencia y alineamiento', (9500, 26000)),
            (Pago.TipoMovimiento.OTRO_GASTO, 'Renta de maquinaria ligera, vibrador y acarreo de escombro', (3200, 9800)),
        ]

        pagos_bulk = []
        for p in proyectos:
            # 2 ingresos por proyecto (anticipo + estimación)
            pagos_bulk.append(
                Pago(
                    proyecto=p,
                    tipo_movimiento=Pago.TipoMovimiento.INGRESO_CLIENTE,
                    concepto='Anticipo inicial de proyecto ejecutivo y arranque de obra',
                    monto=Decimal(str(rng.randint(180, 380) * 1000)) + Decimal('0.00'),
                    fecha=p.fecha_inicio,
                )
            )
            f_est = p.fecha_inicio + timedelta(days=35)
            if f_est > hoy:
                f_est = hoy - timedelta(days=rng.randint(1, 15))
            pagos_bulk.append(
                Pago(
                    proyecto=p,
                    tipo_movimiento=Pago.TipoMovimiento.INGRESO_CLIENTE,
                    concepto='Segunda ministración por avance de estructura y muros',
                    monto=Decimal(str(rng.randint(140, 290) * 1000)) + Decimal('0.00'),
                    fecha=f_est,
                )
            )
            # 4 egresos por proyecto
            for g_idx in range(4):
                tipo_m, desc_m, rango_m = rng.choice(conceptos_gasto)
                f_mov = p.fecha_inicio + timedelta(days=(g_idx + 1) * 14)
                if f_mov > hoy:
                    f_mov = hoy - timedelta(days=rng.randint(1, 20))
                monto_val = rng.randint(rango_m[0] // 100, rango_m[1] // 100) * 100
                pagos_bulk.append(
                    Pago(
                        proyecto=p,
                        tipo_movimiento=tipo_m,
                        concepto=desc_m,
                        monto=Decimal(f"{monto_val}.00"),
                        fecha=f_mov,
                    )
                )
        Pago.objects.bulk_create(pagos_bulk)

        # 8. Bitácora de Obra en Campo (120 registros)
        avances_bitacora = [
            'Trazo y nivelación de ejes principales con estación total; verificación de escuadras y bancos de nivel.',
            'Excavación de cepas de cimentación a profundidad de desplante indicada en mecánica de suelos; plantilla de concreto pobre f\'c=100.',
            'Habilitado y armado de acero en zapatas corridas y contratrabes; revisión de recubrimientos y traslapes.',
            'Colado de cimentación con concreto premezclado f\'c=250 kg/cm2; toma de cilindros de prueba para laboratorio.',
            'Desplante de muros de tabique rojo recocido junteado con mortero cemento-arena 1:4; control de plomo e hiladas.',
            'Armado y cimbrado de castillos K-1, dalas de desplante y cerramiento; verificación de estribos a cada 15 cm.',
            'Cimbrado de losa de entrepiso con triplay y puntales metálicos; colocación de vigueta, bovedilla y malla electrosoldada.',
            'Tendido de tubería hidráulica PPR termofusionada y ductería eléctrica poliducto naranja antes de colado de losa.',
            'Colado monolítico de losa de entrepiso; curado continuo con agua durante los primeros 7 días.',
            'Colocación de aplanados finos en muros interiores y exteriores; verificación de pendientes en azotea hacia bajadas pluviales.',
            'Instalación de cancelería de aluminio línea española, cristales templados y pruebas de hermeticidad en ventanas.',
            'Pruebas hidrostáticas en red hidráulica y sanitaria; verificación de funcionamiento de equipo hidroneumático y cisterna.',
        ]

        bitacoras_bulk = []
        for idx_b in range(120):
            p = proyectos[idx_b % len(proyectos)]
            emp = rng.choice(empleados_lista)
            f_bit = hoy - timedelta(days=rng.randint(1, 140))
            if f_bit < p.fecha_inicio:
                f_bit = p.fecha_inicio + timedelta(days=rng.randint(1, 10))
            if f_bit > hoy:
                f_bit = hoy
            bitacoras_bulk.append(
                Bitacora(
                    proyecto=p,
                    empleado=emp,
                    fecha=f_bit,
                    descripcion_avance=rng.choice(avances_bitacora),
                    cumplido_en_tiempo=(rng.random() < 0.92),
                )
            )
        Bitacora.objects.bulk_create(bitacoras_bulk)

        # 9. Incidencias y Lecciones Aprendidas (60 fichas técnicas)
        casos_incidencias = [
            (
                'Resolución estructural de claro amplio de 8.0 m en estancia',
                'El cliente solicitó eliminar columna intermedia en sala-comedor generando un claro libre de 8 metros.',
                'Se diseñó viga de acero IPR peraltada embebida con contraflecha calculada y refuerzo en dados de apoyo.',
                'En claros de hasta 8 m en vivienda residencial, priorizar rigidez y control de deflexión antes que estética; verificar capacidad de carga del suelo en apoyos extremos.',
            ),
            (
                'Estrato de suelo blando (arcilla expansiva) detectado en excavación',
                'Al llegar a -1.40 m en zona sur de Angelópolis se detectó estrato arcilloso con humedad superior al estudio preliminar.',
                'Se realizó mejoramiento de terreno mediante sustitución de 60 cm con tepetate compactado al 95% Proctor en capas de 20 cm.',
                'Siempre validar en campo la resistencia del fondo de cepa con penetrómetro antes de colar plantilla; documentar banco de nivel.',
            ),
            (
                'Ajuste de trayectoria en bajada pluvial por cruce con trabe secundaria',
                'La bajada de aguas pluviales de 4" coincidía con el armado superior de una trabe de carga en eje C.',
                'Se reubicó el paso mediante registro falso en muro divisorio evitando perforar el alma de la trabe estructural.',
                'Cruzar planos hidrosanitarios contra plano estructural en Etapa 4 antes de iniciar cimbrado de losas.',
            ),
            (
                'Control de fisuración térmica en losa de azotea expuesta',
                'Se observaron microfisuras superficiales por evaporación rápida durante colado en horario de alta radiación solar.',
                'Se aplicó membrana de curado acrílica inmediata y sellado elastomérico previo a la impermeabilización prefabricada.',
                'Programar colados de azotea preferentemente antes de las 10:00 AM y exigir curado húmedo continuo mínimo 7 días.',
            ),
            (
                'Modificación de altura de pretiles y ubicación de paneles solares',
                'El propietario solicitó integrar calentador solar y 8 paneles fotovoltaicos sin afectar la fachada principal.',
                'Se elevó el pretil perimetral 35 cm y se dejaron preparaciones hidráulicas y ductos ocultos en cubo de instalaciones.',
                'Incluir desde el anteproyecto (Etapa 2) el cuarto de máquinas y ocultamiento de equipos en azotea.',
            ),
            (
                'Impermeabilización preventiva en muro de colindancia con humedad',
                'El muro colindante norte presentaba transferencia de humedad proveniente del predio vecino.',
                'Se aplicó barrera de vapor asfáltica, aplanado con aditivo hidrófugo integral y chaflán sellado en unión de losa.',
                'Especificar aditivo impermeabilizante integral en morteros de muros de colindancia desde el inicio de albañilería.',
            ),
        ]

        incidencias_bulk = []
        for idx_i in range(60):
            p = proyectos[idx_i % len(proyectos)]
            emp = rng.choice(empleados_lista)
            titulo_base, desc_base, sol_base, lec_base = casos_incidencias[idx_i % len(casos_incidencias)]
            resuelta_flag = idx_i < 52  # 52 resueltas y documentadas, 8 abiertas en revisión
            f_inc = hoy - timedelta(days=rng.randint(1, 130))
            incidencias_bulk.append(
                Incidencia(
                    proyecto=p,
                    empleado=emp,
                    titulo_tecnico=f"{titulo_base} (Caso #{idx_i + 1:02d})",
                    descripcion=desc_base,
                    solucion=sol_base if resuelta_flag else '',
                    leccion_aprendida=lec_base if resuelta_flag else '',
                    fecha=f_inc,
                    resuelta=resuelta_flag,
                )
            )
        Incidencia.objects.bulk_create(incidencias_bulk)

        # 10. Asignación de Contactos / Proveedores a Obras (90 vínculos)
        roles_obra = [
            'Suministro de concreto premezclado y bombeo',
            'Estudio de mecánica de suelos y control de cilindros',
            'Cuadrilla principal de cimentación y albañilería',
            'Instalaciones hidrosanitarias y eléctricas',
            'Suministro de acero estructural y varilla',
        ]
        asignaciones_bulk = []
        for p in proyectos:
            seleccion_contactos = rng.sample(contactos, 3)
            for idx_c, cont in enumerate(seleccion_contactos):
                asignaciones_bulk.append(
                    ProyectoContacto(
                        proyecto=p,
                        contacto=cont,
                        rol_en_obra=roles_obra[idx_c % len(roles_obra)],
                    )
                )
        ProyectoContacto.objects.bulk_create(asignaciones_bulk)

        total_registros = (
            Empleado.objects.count()
            + Cliente.objects.count()
            + Contacto.objects.count()
            + Proyecto.objects.count()
            + Tramite.objects.count()
            + Documento.objects.count()
            + Pago.objects.count()
            + Bitacora.objects.count()
            + Incidencia.objects.count()
            + ProyectoContacto.objects.count()
        )

        self.stdout.write(
            self.style.SUCCESS(
                f'Carga masiva completada: {total_registros} registros operativos generados en la base de datos.'
            )
        )
