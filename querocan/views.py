"""Vistas xerais do proxecto que non pertencen a ningunha app concreta."""

from django.db import connection
from django.http import JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from .cookies import gardar_aviso_aceptado
from .redireccions import destino_seguro


def saude(request):
    """Comproba que a aplicación responde e que a base de datos está accesible.

    Útil para saber dun vistazo se o contorno de Docker arrancou ben.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return JsonResponse({"estado": "ok", "base_de_datos": connection.vendor})


@require_POST
def aceptar_aviso_cookies(request):
    """Garda a cookie do aviso e volve á páxina desde a que se premeu «Entendido»."""
    resposta = redirect(destino_seguro(request, "volver") or "contido:landing")
    return gardar_aviso_aceptado(request, resposta)
