from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def obtener_rol_usuario(user) -> str | None:
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return 'arquitecto'
    perfil = getattr(user, 'perfil_empleado', None)
    return perfil.rol if perfil else None


def rol_requerido(*roles_permitidos):
    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            rol = obtener_rol_usuario(request.user)
            if rol in roles_permitidos:
                return view_func(request, *args, **kwargs)
            messages.error(
                request,
                "Tu perfil operativo no tiene permisos para acceder a esta sección.",
            )
            return redirect('dashboard')
        return _wrapped_view
    return decorator
