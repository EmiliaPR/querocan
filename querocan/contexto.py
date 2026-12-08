"""Variables dispoñibles en todas as plantillas."""

from django.conf import settings

from .cookies import aviso_aceptado


def globais(request):
    return {
        "CONTACTO_EMAIL": settings.CONTACTO_EMAIL,
        # O aviso de cookies amósase ata que a persoa preme «Entendido»
        "amosar_aviso_cookies": not aviso_aceptado(request),
    }
