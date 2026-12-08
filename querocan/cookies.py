"""
Cookie propia do aviso de cookies.

Ademais das cookies que xestiona Django (a de sesión e a do token CSRF), QueroCan
usa unha cookie propia para lembrar que a persoa xa leu o aviso de cookies e non
amosarllo en cada páxina.

- Creámola na vista `aceptar_aviso_cookies` con `response.set_cookie(...)`.
- Lémola en cada petición con `request.COOKIES` (procesador de contexto `globais`).

É unha cookie técnica: non garda datos persoais, só o valor «aceptado».
"""

NOME_COOKIE_AVISO = "querocan_aviso_cookies"
VALOR_ACEPTADO = "aceptado"
# Dura un ano; despois o aviso volve aparecer
DURACION_SEGUNDOS = 365 * 24 * 60 * 60


def aviso_aceptado(request):
    """True se o navegador xa nos enviou a cookie do aviso co valor correcto."""
    return request.COOKIES.get(NOME_COOKIE_AVISO) == VALOR_ACEPTADO


def gardar_aviso_aceptado(request, response):
    """Engade á resposta a cookie que marca o aviso como lido."""
    response.set_cookie(
        NOME_COOKIE_AVISO,
        VALOR_ACEPTADO,
        max_age=DURACION_SEGUNDOS,
        httponly=True,  # o JavaScript da páxina non a pode ler
        samesite="Lax",  # non se envía en peticións doutros sitios (axuda contra CSRF)
        secure=request.is_secure(),  # en produción (HTTPS) só viaxa cifrada
    )
    return response
