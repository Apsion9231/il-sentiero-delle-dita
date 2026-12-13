"""Test di core/statistiche.py."""
from core.statistiche import Risultato, calcola_bpm


def test_bpm_base():
    assert calcola_bpm(20, 60) == 20.0
    assert calcola_bpm(40, 60) == 40.0
    assert calcola_bpm(10, 30) == 20.0


def test_bpm_durata_nulla_o_negativa():
    assert calcola_bpm(20, 0) == 0.0
    assert calcola_bpm(20, -5) == 0.0


def test_bpm_battute_nulle():
    assert calcola_bpm(0, 60) == 0.0


def test_risultato_totale_e_accuratezza():
    r = Risultato(tipo="frasi", lezione=1, corretti=18, errori=2, bpm=36.0, durata_s=30.0)
    assert r.totale_battute == 20
    assert r.accuratezza == 0.9


def test_risultato_accuratezza_senza_battute():
    r = Risultato(tipo="caratteri", lezione=1, corretti=0, errori=0)
    assert r.accuratezza == 1.0
    assert r.totale_battute == 0
