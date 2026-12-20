"""CA2: toda cita aparece literalmente en la nota."""

from est01.citas import numero_en_texto, verificar
from est01.extractor_reglas import extraer
from est01.modelos import Extraccion, HbA1c, Insulina
from est01.pii import anonimizar

TEXTO = "Paciente mujer de 59 años. Exámenes recientes: HbA1c 8,6 %, colesterol LDL 134 mg/dL. Sin insulina."


def test_citas_del_extractor_de_reglas_son_literales(notas):
    for n in notas.values():
        x = extraer(anonimizar(n.texto).texto)
        for criterio in Extraccion.model_fields:
            cita = getattr(x, criterio).cita
            if cita:
                assert cita in n.texto, f"{n.nota_id} {criterio}"


def test_cita_inventada_se_descarta():
    x = Extraccion(hba1c=HbA1c(cita="HbA1c de 8,6 por ciento", valor=8.6))
    verificada, inc = verificar(x, TEXTO)
    assert verificada.hba1c.valor is None
    assert inc and inc[0].criterio == "hba1c"


def test_valor_que_no_esta_en_la_cita_se_descarta():
    x = Extraccion(hba1c=HbA1c(cita="HbA1c 8,6 %", valor=9.1))
    verificada, inc = verificar(x, TEXTO)
    assert verificada.hba1c.valor is None and inc


def test_valor_sin_cita_se_descarta():
    verificada, inc = verificar(Extraccion(insulina=Insulina(estado="no_usa")), TEXTO)
    assert verificada.insulina.estado is None and inc


def test_cita_con_marcador_de_anonimizacion_se_descarta():
    original = "Datos de contacto: Ana Soto Rojas, teléfono +56 9 5550 1234."
    x = Extraccion(insulina=Insulina(cita="Datos de contacto: [NOMBRE]", estado="no_usa"))
    verificada, inc = verificar(x, original)
    assert verificada.insulina.estado is None and inc


def test_cita_valida_se_conserva():
    x = Extraccion(hba1c=HbA1c(cita="HbA1c 8,6 %", valor=8.6))
    verificada, inc = verificar(x, TEXTO)
    assert verificada.hba1c.valor == 8.6 and not inc


def test_numero_en_texto():
    assert numero_en_texto(8.6, "HbA1c 8,6 %")
    assert numero_en_texto(8.6, "HbA1c 8.6%")
    assert numero_en_texto(8.0, "HbA1c 8 %")
    assert numero_en_texto(8.0, "HbA1c 8,0 %")
    assert not numero_en_texto(8.6, "HbA1c 18,6 %")
    assert not numero_en_texto(62, "62,5 kg")
    assert numero_en_texto(2019, "diagnosticada en enero de 2019, hipertensión")
