"""CA3: los datos personales se ocultan antes de procesar."""

import re

import pytest

from est01.pii import anonimizar, detectar_pii

RE_CONTACTO = re.compile(r"Datos de contacto: ([^,]+), (?:teléfono|correo) (.+?)\.$")


def _datos_personales(notas):
    """Extrae del paquete los nombres, teléfonos y correos inventados (solo para la prueba)."""
    encontrados = {}
    for n in notas.values():
        m = RE_CONTACTO.search(n.texto)
        if m:
            encontrados[n.nota_id] = [m.group(1), m.group(2)]
    return encontrados


def test_hay_diez_notas_con_datos_personales(notas):
    assert len(_datos_personales(notas)) == 10


def test_ningun_dato_personal_sobrevive(notas):
    for nota_id, valores in _datos_personales(notas).items():
        texto = anonimizar(notas[nota_id].texto).texto
        for v in valores:
            assert v not in texto, f"{nota_id} filtra {v!r}"
        assert detectar_pii(texto) == []


def test_notas_sin_datos_personales_no_cambian(notas):
    personales = _datos_personales(notas)
    for n in notas.values():
        if n.nota_id not in personales:
            assert anonimizar(n.texto).texto == n.texto


@pytest.mark.parametrize(
    "texto, oculto",
    [
        ("RUT 12.345.678-0, control.", "12.345.678-0"),
        ("Rut: 9876543-K.", "9876543-K"),
        ("RUT 15.111.222-k", "15.111.222-k"),
        ("Llamar al 9 8765 4321 en la tarde.", "9 8765 4321"),
        ("Fono +56 2 2345 6789.", "2345 6789"),
        ("Teléfono +56987654321.", "987654321"),
        ("Escribir a ana.perez+uc@dominio-ficticio.cl", "ana.perez+uc@dominio-ficticio.cl"),
        ("Acompañada por Sra. María José Soto Díaz.", "María José Soto Díaz"),
        ("Nombre: Pedro Pablo Araya de la Fuente, 61 años.", "Pedro Pablo Araya de la Fuente"),
    ],
)
def test_formatos_variados(texto, oculto):
    resultado = anonimizar(texto).texto
    assert oculto not in resultado


def test_rut_con_digito_verificador_invalido_igual_se_oculta():
    assert "11.111.111-5" not in anonimizar("RUT 11.111.111-5").texto


def test_no_oculta_datos_clinicos():
    texto = "HbA1c 8,4 %, VFG estimada 72 mL/min, metformina 1000 mg cada 12 horas, diagnosticada en marzo de 2020."
    assert anonimizar(texto).texto == texto
