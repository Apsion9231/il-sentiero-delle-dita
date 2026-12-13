"""Test della logica di selezione lezione (SelettoreLezioni)."""
import pytest
from core.lezioni import carica_lezioni
from ui.scena_lezioni import SelettoreLezioni


@pytest.fixture(scope="module")
def lezioni():
    return carica_lezioni()


ULTIMA = 15


def test_default_lezione_1(lezioni):
    s = SelettoreLezioni(lezioni)
    assert s.corrente == 1
    assert s.indice == 0
    assert s.totale == ULTIMA


def test_avanti_indietro(lezioni):
    s = SelettoreLezioni(lezioni)
    assert s.avanti() is True
    assert s.corrente == 2
    assert s.indietro() is True
    assert s.corrente == 1
    # Al bordo inferiore non si va oltre.
    assert s.indietro() is False
    assert s.corrente == 1


def test_bordo_superiore(lezioni):
    s = SelettoreLezioni(lezioni, corrente=ULTIMA)
    assert s.avanti() is False
    assert s.corrente == ULTIMA


def test_salta_a_carattere(lezioni):
    s = SelettoreLezioni(lezioni)
    assert s.salta_a_carattere("g") is True
    assert s.corrente == 3
    assert s.salta_a_carattere("a") is True
    assert s.corrente == 1


def test_salta_a_carattere_inesistente(lezioni):
    s = SelettoreLezioni(lezioni)
    assert s.salta_a_carattere("¬") is False  # carattere non presente
    assert s.corrente == 1  # invariato


def test_corrente_fuori_range_ripiega(lezioni):
    s = SelettoreLezioni(lezioni, corrente=999)
    assert s.corrente == 1
