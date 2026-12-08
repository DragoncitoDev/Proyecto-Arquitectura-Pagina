from django import forms
from .models import (
    Cliente,
    Proyecto,
    Tramite,
    Documento,
    Pago,
    Bitacora,
    Incidencia,
    Contacto,
    ProyectoContacto,
)


class EstiloBootstrapMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs['class'] = 'checkbox'
            elif isinstance(widget, forms.Select):
                widget.attrs['class'] = 'select'
            elif isinstance(widget, forms.Textarea):
                widget.attrs['class'] = 'textarea'
            else:
                widget.attrs['class'] = 'input'


class ClienteForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ['nombre', 'telefono', 'correo', 'domicilio', 'fuente_referencia']
        widgets = {
            'domicilio': forms.Textarea(attrs={'rows': 2}),
        }


class ProyectoForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Proyecto
        fields = [
            'cliente',
            'nombre_obra',
            'ubicacion',
            'etapa_actual',
            'fecha_inicio',
            'fecha_fin_estimada',
            'estatus',
        ]
        widgets = {
            'ubicacion': forms.Textarea(attrs={'rows': 2}),
            'fecha_inicio': forms.DateInput(attrs={'type': 'date'}),
            'fecha_fin_estimada': forms.DateInput(attrs={'type': 'date'}),
        }


class TramiteForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Tramite
        fields = ['etapa', 'tipo_tramite', 'dependencia', 'folio', 'fecha_ingreso', 'estatus']
        widgets = {
            'fecha_ingreso': forms.DateInput(attrs={'type': 'date'}),
            'tipo_tramite': forms.TextInput(attrs={'placeholder': 'Ej. Licencia de Construcción Mayor'}),
            'dependencia': forms.TextInput(attrs={'placeholder': 'Ej. Secretaría de Desarrollo Urbano'}),
        }


class DocumentoUploadForm(EstiloBootstrapMixin, forms.ModelForm):
    archivo = forms.FileField(
        label='Archivo digital (PDF, DWG, JPG, PNG)',
        help_text='Se almacenará de forma segura en Supabase Storage.',
    )

    class Meta:
        model = Documento
        fields = ['etapa', 'tramite', 'tipo']

    def __init__(self, *args, proyecto=None, **kwargs):
        super().__init__(*args, **kwargs)
        if proyecto is not None:
            self.fields['tramite'].queryset = Tramite.objects.filter(proyecto=proyecto)
            self.fields['tramite'].required = False


class PagoForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Pago
        fields = ['tipo_movimiento', 'concepto', 'monto', 'fecha']
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'concepto': forms.TextInput(attrs={'placeholder': 'Ej. Raya semanal cuadrilla cimentación'}),
            'monto': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01'}),
        }


class BitacoraForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Bitacora
        fields = ['proyecto', 'fecha', 'descripcion_avance', 'cumplido_en_tiempo']
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'descripcion_avance': forms.Textarea(
                attrs={
                    'rows': 3,
                    'placeholder': 'Detalla niveles, plomos, escuadras, dosificación de concreto o acuerdos en sitio...',
                }
            ),
        }


class IncidenciaForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Incidencia
        fields = [
            'proyecto',
            'fecha',
            'titulo_tecnico',
            'descripcion',
            'solucion',
            'leccion_aprendida',
            'resuelta',
        ]
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}),
            'descripcion': forms.Textarea(attrs={'rows': 2}),
            'solucion': forms.Textarea(
                attrs={'rows': 2, 'placeholder': '¿Cómo se resolvió técnicamente en obra?'}
            ),
            'leccion_aprendida': forms.Textarea(
                attrs={
                    'rows': 2,
                    'placeholder': 'Regla o criterio estructural reutilizable para futuros proyectos...',
                }
            ),
        }


class ContactoForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = Contacto
        fields = ['nombre', 'tipo', 'telefono', 'especialidad']


class ProyectoContactoForm(EstiloBootstrapMixin, forms.ModelForm):
    class Meta:
        model = ProyectoContacto
        fields = ['contacto', 'rol_en_obra']
