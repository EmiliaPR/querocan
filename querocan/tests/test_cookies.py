"""Probas da cookie propia do aviso de cookies (querocan/cookies.py)."""

import pytest
from django.urls import reverse

from querocan.cookies import DURACION_SEGUNDOS, NOME_COOKIE_AVISO

pytestmark = pytest.mark.django_db

URL_ACEPTAR = reverse("aceptar_aviso_cookies")


def test_sen_cookie_amosase_o_aviso(client):
    resposta = client.get(reverse("contido:landing"))
    assert resposta.context["amosar_aviso_cookies"] is True
    assert "Aviso de cookies" in resposta.content.decode()


def test_aceptar_crea_a_cookie_e_volve_a_paxina(client):
    resposta = client.post(URL_ACEPTAR, {"volver": "/privacidade/"})
    assert resposta.status_code == 302
    assert resposta.url == "/privacidade/"
    cookie = resposta.cookies[NOME_COOKIE_AVISO]
    assert cookie.value == "aceptado"
    assert cookie["max-age"] == DURACION_SEGUNDOS
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "Lax"


def test_coa_cookie_xa_non_se_amosa_o_aviso(client):
    client.post(URL_ACEPTAR)
    resposta = client.get(reverse("contido:landing"))
    assert resposta.context["amosar_aviso_cookies"] is False
    assert "Aviso de cookies" not in resposta.content.decode()


def test_un_valor_manipulado_non_conta(client):
    client.cookies[NOME_COOKIE_AVISO] = "outra-cousa"
    resposta = client.get(reverse("contido:landing"))
    assert resposta.context["amosar_aviso_cookies"] is True


def test_non_redirixe_a_outros_sitios(client):
    resposta = client.post(URL_ACEPTAR, {"volver": "https://malicioso.example/"})
    assert resposta.url == reverse("contido:landing")


def test_so_se_acepta_por_post(client):
    assert client.get(URL_ACEPTAR).status_code == 405
