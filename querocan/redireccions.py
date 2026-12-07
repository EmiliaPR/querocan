"""
Redireccións seguras.

Moitos formularios levan un campo oculto («volver», «next») para regresar á páxina de
onde se veu. Ese valor chega do navegador, así que pode ser manipulado: antes de
usalo comprobamos que apunta a este mesmo sitio (evita redireccións abertas).
"""

from django.utils.http import url_has_allowed_host_and_scheme


def destino_seguro(request, *campos):
    """Primeiro valor de `campos` (en POST ou GET) que apunte a este sitio, ou None."""
    for campo in campos:
        destino = request.POST.get(campo) or request.GET.get(campo)
        if destino and url_has_allowed_host_and_scheme(
            destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return destino
    return None
