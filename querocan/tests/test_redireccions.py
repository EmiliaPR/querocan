"""Probas do helper de redireccións seguras (querocan/redireccions.py)."""

import pytest
from django.test import RequestFactory

from querocan.redireccions import destino_seguro


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        ("/animais/?tamano=grande", "/animais/?tamano=grande"),
        ("https://malicioso.example/", None),
        ("//malicioso.example/", None),
        ("javascript:alert(1)", None),
        ("", None),
    ],
)
def test_so_acepta_destinos_deste_sitio(valor, esperado):
    request = RequestFactory().post("/", {"volver": valor})
    assert destino_seguro(request, "volver") == esperado


def test_le_tamen_o_get_e_respeta_a_orde_dos_campos():
    request = RequestFactory().get("/", {"next": "/descubrir/"})
    assert destino_seguro(request, "volver", "next") == "/descubrir/"
    assert destino_seguro(request, "volver") is None
