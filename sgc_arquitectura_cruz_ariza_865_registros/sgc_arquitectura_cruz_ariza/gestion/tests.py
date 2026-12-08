import json
from decimal import Decimal
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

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


class ArchiveroHibridoTests(TestCase):
    def setUp(self):
        self.user_arq = User.objects.create_user(
            username='arq_test',
            password='Password123!',
            first_name='Arq. Cruz',
            is_superuser=True,
        )
        self.emp_arq = Empleado.objects.create(
            user=self.user_arq,
            nombre='Arq. Cruz',
            rol=Empleado.Rol.ARQUITECTO,
        )
        self.user_maestro = User.objects.create_user(
            username='maestro_test',
            password='Password123!',
            first_name='Maestro José',
        )
        self.emp_maestro = Empleado.objects.create(
            user=self.user_maestro,
            nombre='Maestro José',
            rol=Empleado.Rol.MAESTRO,
        )

        self.cliente = Cliente.objects.create(
            nombre='Ing. Roberto Ramírez',
            telefono='222-111-2233',
            domicilio='Lomas de Angelópolis, Puebla',
        )
        self.contacto = Contacto.objects.create(
            nombre='Concretos del Sur',
            tipo=Contacto.TipoContacto.PROVEEDOR,
            telefono='222-333-4455',
            especialidad='Concreto estructural',
        )
        self.proyecto = Proyecto.objects.create(
            cliente=self.cliente,
            nombre_obra='Residencial Lomas de Angelópolis',
            ubicacion='Lote 12, Manzana 4, Puebla',
            etapa_actual=Proyecto.Etapa.ETAPA_4,
            estatus=Proyecto.Estatus.ACTIVO,
        )
        self.tramite = Tramite.objects.create(
            proyecto=self.proyecto,
            etapa=Proyecto.Etapa.ETAPA_3,
            tipo_tramite='Alineamiento y número oficial',
            dependencia='Desarrollo Urbano',
            estatus=Tramite.Estatus.APROBADO,
        )
        self.doc = Documento.objects.create(
            proyecto=self.proyecto,
            tramite=self.tramite,
            etapa=Proyecto.Etapa.ETAPA_4,
            tipo=Documento.TipoDocumento.PLANO_EJECUTIVO,
            nombre_archivo='Plano_Arquitectonico_General.dwg',
            ubicacion='proyectos/1/etapa_4/Plano_Arquitectonico_General.dwg',
        )
        self.pago = Pago.objects.create(
            proyecto=self.proyecto,
            tipo_movimiento=Pago.TipoMovimiento.INGRESO_CLIENTE,
            concepto='Anticipo inicial de proyecto',
            monto=Decimal('50000.00'),
        )
        self.bitacora = Bitacora.objects.create(
            proyecto=self.proyecto,
            empleado=self.emp_arq,
            descripcion_avance='Revisión de armado de losa de cimentación.',
            cumplido_en_tiempo=True,
        )
        self.incidencia = Incidencia.objects.create(
            proyecto=self.proyecto,
            empleado=self.emp_arq,
            titulo_tecnico='Claro de 8m sin columna intermedia',
            descripcion='Ajuste estructural en estancia.',
            solucion='Viga IPR 12x6',
            leccion_aprendida='Validar peralte estructural antes de colar trabes.',
        )

        self.client = Client()
        self.client.force_login(self.user_arq)

    def test_dashboard_incluye_selector_y_ambos_disenos(self):
        resp = self.client.get(reverse('dashboard'))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('ui-mode-switch', html)
        self.assertIn('only-actual', html)
        self.assertIn('only-archivero', html)
        self.assertIn('arch-view-carousel', html)
        self.assertIn('archivero-drawers-data', html)

        gavetas = resp.context['archivero_gavetas']
        self.assertEqual(len(gavetas), 5)
        self.assertEqual(gavetas[0]['number'], '01')
        self.assertEqual(gavetas[0]['folders'][0]['title'], 'Residencial Lomas de Angelópolis')
        self.assertEqual(
            gavetas[0]['folders'][0]['files'][0]['name'],
            'Plano_Arquitectonico_General.dwg',
        )

    def test_proyecto_list_incluye_carrusel_filtrado(self):
        resp = self.client.get(reverse('proyecto_list') + '?q=Lomas')
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('pry-coverflow-track', html)
        self.assertIn('archivero-proyectos-data', html)
        self.assertEqual(len(resp.context['archivero_proyectos']), 1)

    def test_proyecto_detail_incluye_vista_carpeta(self):
        resp = self.client.get(reverse('proyecto_detail', args=[self.proyecto.pk]))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode('utf-8')
        self.assertIn('proyecto-detail-files-grid', html)
        self.assertIn('proyecto-detail-docs-data', html)
        docs = resp.context['documentos_archivero']
        self.assertEqual(len(docs), 1)
        self.assertEqual(docs[0]['type'], 'cad')

    def test_buscador_global_archivero_respeta_rol(self):
        resp = self.client.get(reverse('archivero_buscar') + '?q=Roberto')
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.content.decode('utf-8'))
        tipos = {r['type'] for r in data['results']}
        self.assertIn('folder', tipos)
        self.assertIn('user', tipos)

        # Maestro no debe recibir registros de cartera de clientes en la búsqueda
        self.client.force_login(self.user_maestro)
        resp_m = self.client.get(reverse('archivero_buscar') + '?q=Concretos')
        self.assertEqual(resp_m.status_code, 200)
        data_m = json.loads(resp_m.content.decode('utf-8'))
        self.assertEqual(data_m['results'], [])

    def test_vistas_secundarias_y_rol_maestro_renderizan_correctamente(self):
        for url_name in ('bitacora_incidencias', 'cliente_list', 'contacto_list', 'proyecto_create', 'cliente_create'):
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f"Falló {url_name}")
            self.assertIn('ui-mode-switch', resp.content.decode('utf-8'))

        self.client.force_login(self.user_maestro)
        resp_m = self.client.get(reverse('dashboard'))
        self.assertEqual(resp_m.status_code, 200)
        gavetas_m = resp_m.context['archivero_gavetas']
        self.assertEqual(len(gavetas_m), 5)
        self.assertEqual(gavetas_m[4]['title'], 'ARCHIVO GENERAL DE OBRAS')
