"""
Cifra o texto final, o NIF, o enderezo e o teléfono dos contratos aceptados.

Faise en tres pasos para non perder os contratos que xa existen:
1. Os campos pasan a ser de texto longo (o cifrado ocupa máis ca o dato orixinal).
2. Ciframos os valores que xa están gardados.
3. Os campos pasan a ser CampoCifrado, que cifra ao gardar e descifra ao ler.
"""

from django.db import migrations, models

import querocan.cifrado

CAMPOS = ("texto_final", "nif", "enderezo", "telefono")


def _transformar(apps, funcion):
    # Usamos update() porque o modelo non deixa modificar un contrato con save()
    AceptacionContrato = apps.get_model("adopcions", "AceptacionContrato")
    for fila in AceptacionContrato.objects.values("pk", *CAMPOS):
        valores = {campo: funcion(fila[campo]) for campo in CAMPOS}
        AceptacionContrato.objects.filter(pk=fila["pk"]).update(**valores)


def cifrar_existentes(apps, schema_editor):
    _transformar(apps, querocan.cifrado.cifrar)


def descifrar_existentes(apps, schema_editor):
    _transformar(apps, querocan.cifrado.descifrar)


class Migration(migrations.Migration):
    dependencies = [
        ("adopcions", "0002_itemchecklist_modelocontrato_aceptacioncontrato"),
    ]

    operations = [
        migrations.AlterField(
            model_name="aceptacioncontrato",
            name="nif",
            field=models.TextField(verbose_name="NIF/NIE"),
        ),
        migrations.AlterField(
            model_name="aceptacioncontrato",
            name="enderezo",
            field=models.TextField(verbose_name="enderezo"),
        ),
        migrations.AlterField(
            model_name="aceptacioncontrato",
            name="telefono",
            field=models.TextField(verbose_name="teléfono"),
        ),
        migrations.RunPython(cifrar_existentes, descifrar_existentes),
        migrations.AlterField(
            model_name="aceptacioncontrato",
            name="texto_final",
            field=querocan.cifrado.CampoCifrado(verbose_name="texto aceptado"),
        ),
        migrations.AlterField(
            model_name="aceptacioncontrato",
            name="nif",
            field=querocan.cifrado.CampoCifrado(verbose_name="NIF/NIE"),
        ),
        migrations.AlterField(
            model_name="aceptacioncontrato",
            name="enderezo",
            field=querocan.cifrado.CampoCifrado(verbose_name="enderezo"),
        ),
        migrations.AlterField(
            model_name="aceptacioncontrato",
            name="telefono",
            field=querocan.cifrado.CampoCifrado(verbose_name="teléfono"),
        ),
    ]
