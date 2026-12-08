"""Probas do cifrado de datos sensibles (querocan/cifrado.py) e da súa migración."""

import pytest
from cryptography.fernet import Fernet, InvalidToken
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from adopcions import estados
from adopcions.models import AceptacionContrato
from querocan.cifrado import cifrar, descifrar


def test_cifrar_e_descifrar_devolve_o_orixinal():
    assert descifrar(cifrar("12345678Z")) == "12345678Z"
    assert descifrar(cifrar("Rúa do Príncipe, 1")) == "Rúa do Príncipe, 1"


def test_o_texto_cifrado_non_contén_o_orixinal_e_cambia_cada_vez():
    primeiro, segundo = cifrar("12345678Z"), cifrar("12345678Z")
    assert "12345678Z" not in primeiro
    assert primeiro != segundo  # Fernet engade un valor aleatorio en cada cifrado


def test_un_valor_manipulado_non_se_descifra():
    cifrado = cifrar("12345678Z")
    manipulado = cifrado[:-5] + ("A" if cifrado[-5] != "A" else "B") + cifrado[-4:]
    with pytest.raises(InvalidToken):
        descifrar(manipulado)


def test_usa_a_clave_da_configuracion(settings):
    settings.CLAVE_CIFRADO = Fernet.generate_key()
    cifrado = cifrar("segredo")
    settings.CLAVE_CIFRADO = Fernet.generate_key()
    with pytest.raises(InvalidToken):
        descifrar(cifrado)


@pytest.mark.django_db(transaction=True)
def test_a_migracion_cifra_os_contratos_que_xa_existian(adoptante_con_perfil, crear_can):
    """Un contrato gardado en claro antes da migración 0003 queda cifrado despois."""
    # O can e a solicitude non cambian coa migración: créanse cos modelos actuais
    solicitude = estados.crear_solicitude(adoptante_con_perfil, crear_can())

    antes = [("adopcions", "0002_itemchecklist_modelocontrato_aceptacioncontrato")]
    executor = MigrationExecutor(connection)
    executor.migrate(antes)
    try:
        # Co esquema antigo, o contrato gárdase en claro
        apps_antigas = executor.loader.project_state(antes).apps
        ModeloAntigo = apps_antigas.get_model("adopcions", "ModeloContrato")
        AceptacionAntiga = apps_antigas.get_model("adopcions", "AceptacionContrato")
        AceptacionAntiga.objects.create(
            solicitude_id=solicitude.pk,
            modelo=ModeloAntigo.objects.create(version=99, texto="Contrato de {nif}"),
            texto_final="Contrato de 12345678Z",
            hash_sha256="0" * 64,
            nome="Uxía",
            nif="12345678Z",
            enderezo="Rúa Nova 1",
            telefono="600111222",
            email="u@exemplo.gal",
        )

        executor = MigrationExecutor(connection)
        executor.migrate([("adopcions", "0003_cifrar_datos_contrato")])

        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT texto_final, nif, enderezo, telefono FROM adopcions_aceptacioncontrato"
            )
            texto, nif, enderezo, telefono = cursor.fetchone()
        assert nif != "12345678Z"
        assert descifrar(texto) == "Contrato de 12345678Z"
        assert descifrar(nif) == "12345678Z"
        assert descifrar(enderezo) == "Rúa Nova 1"
        assert descifrar(telefono) == "600111222"
        # E o modelo actual leo en claro
        assert AceptacionContrato.objects.get().nif == "12345678Z"
    finally:
        # Deixa a base de datos coas migracións ao día para as outras probas
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
