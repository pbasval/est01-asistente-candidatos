import pytest

from est01.datos import cargar_etiquetas, cargar_notas


@pytest.fixture(scope="session")
def notas():
    return {n.nota_id: n for n in cargar_notas()}


@pytest.fixture(scope="session")
def etiquetas():
    return cargar_etiquetas()
