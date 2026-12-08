"""
Cifrado dos datos persoais sensibles.

Os contrasinais xa os protexe Django: garda só un hash PBKDF2-SHA256 con sal e
moitas iteracións (non se pode recuperar o contrasinal orixinal). Pero hai datos
que si temos que poder ler despois, como o NIF ou o teléfono do contrato de adopción:
eses gárdanse **cifrados** na base de datos.

Usamos Fernet, da libraría `cryptography`: cifrado simétrico AES-128 en modo CBC
con autenticación HMAC-SHA256. A autenticación fai que un valor manipulado na base
de datos non se poida descifrar (dá un erro en vez de devolver datos falsos).

A clave lese de DJANGO_CLAVE_CIFRADO (ver .env.exemplo). Se non está definida,
derívase da SECRET_KEY de Django. Se cambia a clave, os datos xa gardados non se
poden ler, así que en produción hai que gardala ben.
"""

import base64
import hashlib

from cryptography.fernet import Fernet
from django.conf import settings
from django.db import models


def _fernet():
    """Obxecto Fernet coa clave do proxecto."""
    clave = settings.CLAVE_CIFRADO
    if not clave:
        # Fernet necesita 32 bytes en base64: obtémolos co SHA-256 da SECRET_KEY
        resumo = hashlib.sha256(f"querocan-cifrado:{settings.SECRET_KEY}".encode()).digest()
        clave = base64.urlsafe_b64encode(resumo)
    return Fernet(clave)


def cifrar(texto):
    """Cifra un texto e devolve o resultado como texto (base64)."""
    return _fernet().encrypt(texto.encode("utf-8")).decode("ascii")


def descifrar(cifrado):
    """Descifra un texto cifrado con `cifrar`. Erro (InvalidToken) se foi manipulado."""
    return _fernet().decrypt(cifrado.encode("ascii")).decode("utf-8")


class CampoCifrado(models.TextField):
    """Campo de texto que se garda cifrado na base de datos e se le en claro.

    No código úsase como un campo normal (`aceptacion.nif` devolve o NIF), pero na
    táboa só se ve o texto cifrado. Como cada cifrado leva un valor aleatorio, o
    mesmo NIF dá un texto distinto cada vez: non se pode buscar nin filtrar por el.
    """

    def get_prep_value(self, value):
        """Python → base de datos: cifra antes de gardar."""
        value = super().get_prep_value(value)
        if value is None:
            return None
        return cifrar(str(value))

    def from_db_value(self, value, expression, connection):
        """Base de datos → Python: descifra ao ler."""
        if value is None:
            return None
        return descifrar(value)
