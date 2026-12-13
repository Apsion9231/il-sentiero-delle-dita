"""Test di core/motore_caratteri.py."""
import random
from collections import Counter

import pytest

from core.estrazione import pesi_con_quota, quota_della_lezione
from core.lezioni import carica_lezioni
from core.motore_caratteri import CORRETTO, ERRATO, MotoreCaratteri


class Orologio:
    """Orologio finto e controllabile per test deterministici del tempo."""

    def __init__(self, t: float = 0.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


@pytest.fixture(scope="module")
def lezioni():
    return carica_lezioni()


def completa_correttamente(motore: MotoreCaratteri) -> None:
    """Digita sempre il carattere atteso finche' l'esercizio non finisce."""
    guardia = 0
    while not motore.finito:
        assert motore.digita(motore.carattere_mostrato) == CORRETTO
        guardia += 1
        assert guardia <= 1000, "loop di sicurezza"


# --- estrazione pesata -------------------------------------------------------
def test_tasto_nuovo_esce_piu_spesso(lezioni):
    # Lezione 2: pool = {a,s,d,f,l} + i quattro nuovi {e,i,m,o}, che insieme
    # escono meta' delle volte (config.QUOTA_TASTI_NUOVI, dal 22 ottobre 2026:
    # prima un peso fisso 4, che qui dava il 76%).
    nuovi = lezioni.caratteri_nuovi(2)
    vecchi = lezioni.caratteri_fino_a(1)
    motore = MotoreCaratteri(lezioni, 2, rng=random.Random(0))
    tiri = 40000
    conteggio = Counter()
    for _ in range(tiri):
        conteggio[motore._estrai()] += 1
    freq = sum(conteggio[c] for c in nuovi) / tiri
    assert abs(freq - 0.5) < 0.03, f"freq nuovi = {freq}, attesa 0.5"
    # Ogni tasto nuovo esce piu' spesso di ogni tasto gia' noto.
    assert min(conteggio[c] for c in nuovi) > max(conteggio[c] for c in vecchi)


def test_lezione_1_tutti_nuovi(lezioni):
    # Alla lezione 1 tutti i caratteri sono nuovi: pesi uguali.
    motore = MotoreCaratteri(lezioni, 1, rng=random.Random(1))
    assert set(motore._popolazione) == set("asdfl")
    assert len(set(motore._pesi)) == 1  # tutti nuovi -> tutti lo stesso peso



@pytest.mark.parametrize("numero", range(1, 16))
def test_tasti_e_giochi_pescano_allo_stesso_modo(lezioni, numero):
    """La linea comune (R10, 22 ottobre 2026): a ogni lezione i Tasti hanno gli
    stessi pesi che i giochi chiedono a `pesi_con_quota`."""
    motore = MotoreCaratteri(lezioni, numero, rng=random.Random(numero))
    giochi = pesi_con_quota(motore._popolazione, lezioni.caratteri_nuovi(numero),
                            quota_della_lezione(numero))
    assert motore._pesi == giochi, numero


@pytest.mark.parametrize("numero", range(2, 15))
def test_dalla_2_alla_14_i_nuovi_sono_meta_delle_lettere(lezioni, numero):
    """Contato estraendo, nei Tasti: circa 5 lettere su 10 sono tasti nuovi."""
    motore = MotoreCaratteri(lezioni, numero, rng=random.Random(numero))
    nuovi = lezioni.caratteri_nuovi(numero)
    uscite = [motore._estrai() for _ in range(4000)]
    assert abs(sum(c in nuovi for c in uscite) / len(uscite) - 0.5) < 0.03


def test_alla_lezione_15_la_chiocciola_esce_una_volta_su_quattro(lezioni):
    """Col vecchio peso 4 la @ era il 4% delle lettere dei Tasti."""
    motore = MotoreCaratteri(lezioni, 15, rng=random.Random(15))
    uscite = [motore._estrai() for _ in range(4000)]
    assert abs(uscite.count("@") / len(uscite) - 0.25) < 0.03


def test_mai_due_lettere_uguali_di_fila(lezioni):
    # Lezione 3 ha piu' caratteri distinti: nessun target ripetuto consecutivo.
    for seme in range(8):
        motore = MotoreCaratteri(lezioni, 3, rng=random.Random(seme), obiettivo=40)
        sequenza = []
        while not motore.finito:
            sequenza.append(motore.corrente)
            motore.digita(motore.carattere_mostrato)
        assert all(a != b for a, b in zip(sequenza, sequenza[1:])), sequenza


# --- terminazione a 20 -------------------------------------------------------
def test_termina_a_20_corretti(lezioni):
    motore = MotoreCaratteri(lezioni, 3, rng=random.Random(2))
    completa_correttamente(motore)
    assert motore.finito
    assert motore.corretti == 20
    r = motore.risultato()
    assert r.corretti == 20
    assert r.tipo == "caratteri"
    assert r.lezione == 3


def test_obiettivo_personalizzato(lezioni):
    motore = MotoreCaratteri(lezioni, 1, rng=random.Random(3), obiettivo=5)
    completa_correttamente(motore)
    assert motore.corretti == 5


# --- gestione errore ---------------------------------------------------------
def test_errore_non_avanza_e_memorizza(lezioni):
    motore = MotoreCaratteri(lezioni, 1, rng=random.Random(4))
    atteso = motore.carattere_mostrato
    sbagliato = next(c for c in "asdfl" if c != atteso)
    assert motore.digita(sbagliato) == ERRATO
    assert motore.errori == 1
    assert motore.corretti == 0
    assert motore.ultimo_errato == sbagliato
    # Il carattere corrente non cambia dopo un errore.
    assert motore.carattere_mostrato == atteso
    # Dopo un corretto, ultimo_errato si azzera.
    assert motore.digita(atteso) == CORRETTO
    assert motore.ultimo_errato is None


def test_digita_dopo_fine_e_innocuo(lezioni):
    motore = MotoreCaratteri(lezioni, 1, rng=random.Random(5), obiettivo=1)
    motore.digita(motore.carattere_mostrato)
    assert motore.finito
    prima = (motore.corretti, motore.errori)
    motore.digita("z")
    assert (motore.corretti, motore.errori) == prima


# --- opzione maiuscolo -------------------------------------------------------
def test_maiuscolo_mostra_maiuscolo(lezioni):
    motore = MotoreCaratteri(lezioni, 1, rng=random.Random(6), maiuscolo=True)
    assert motore.carattere_mostrato.isupper()


def test_maiuscolo_accetta_minuscolo(lezioni):
    # Il bambino preme il tasto senza Shift: accettazione case-insensitive.
    motore = MotoreCaratteri(lezioni, 1, rng=random.Random(6), maiuscolo=True)
    mostrato = motore.carattere_mostrato
    assert motore.digita(mostrato.lower()) == CORRETTO


def test_maiuscolo_accetta_anche_maiuscolo(lezioni):
    motore = MotoreCaratteri(lezioni, 1, rng=random.Random(6), maiuscolo=True)
    mostrato = motore.carattere_mostrato
    assert motore.digita(mostrato) == CORRETTO


# --- tempo / bpm -------------------------------------------------------------
def test_bpm_con_orologio_iniettato(lezioni):
    orologio = Orologio(0.0)
    motore = MotoreCaratteri(
        lezioni, 1, rng=random.Random(7), obiettivo=20, orologio=orologio
    )
    # La prima battuta (t=0) avvia il cronometro.
    while motore.corretti < 19:
        motore.digita(motore.carattere_mostrato)
    orologio.t = 60.0  # 60 s trascorsi prima dell'ultima battuta corretta
    motore.digita(motore.carattere_mostrato)
    assert motore.finito
    r = motore.risultato()
    assert r.durata_s == 60.0
    # 20 giuste, ma la prima ha fatto partire il cronometro: 19 in 60 s (R25).
    assert r.bpm == 19.0
