from est01 import baseline


def test_regla_simple_reconoce_negaciones_de_ejemplo():
    _, ev = baseline.clasificar("Paciente de 60 años. DM tipo 2. HbA1c 8 %. Sin insulina. No participa en otros estudios.", 1)
    assert ev["insulina"].estado == "no_cumple"
    assert ev["otro_estudio"].estado == "no_cumple"


def test_regla_simple_no_lee_numeros():
    resultado, _ = baseline.clasificar(
        "Paciente de 85 años. Diabetes tipo 2. HbA1c 12 %. Sin insulina. No participa en otros estudios.", 1
    )
    assert resultado == "candidato"
