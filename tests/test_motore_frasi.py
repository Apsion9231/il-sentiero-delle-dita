"""Test di core/motore_frasi.py."""
import random

import config
import pytest
from core.lezioni import TOKEN_INVIO, Lezione, Lezioni, carica_lezioni
from core.motore_frasi import CORRETTO, ERRATO, MotoreFrasi


class Orologio:
    def __init__(self, t: float = 0.0):
        self.t = t

    def __call__(self) -> float:
        return self.t


@pytest.fixture
def lezioni_finte() -> Lezioni:
    """Lezione controllata: frase con INVIO ('ab®c') e una seconda frase ('de')."""
    frase1 = "ab" + config.SIMBOLO_INVIO + "c"
    return Lezioni([Lezione(numero=1, tasti_introdotti="", frasi=(frase1, "de"))])


@pytest.fixture(scope="module")
def lezioni_reali() -> Lezioni:
    return carica_lezioni()


# --- avanzamento e colorazione ----------------------------------------------
def test_avanzamento_token(lezioni_finte):
    m = MotoreFrasi(lezioni_finte, 1)
    assert m.token == ["a", "b", TOKEN_INVIO, "c"]
    assert m.token_corrente == "a"
    assert m.premi_carattere("a") == CORRETTO
    assert m.posizione == 1
    assert m.token_corrente == "b"


def test_errore_blocca_avanzamento(lezioni_finte):
    m = MotoreFrasi(lezioni_finte, 1)
    m.premi_carattere("a")
    assert m.premi_carattere("x") == ERRATO
    assert m.posizione == 1  # non avanza
    assert m.errori == 1
    assert m.ultimo_errato == "x"
    # Ripetendo il token corretto si avanza.
    assert m.premi_carattere("b") == CORRETTO
    assert m.posizione == 2


# --- gestione INVIO ----------------------------------------------------------
def test_invio_richiesto(lezioni_finte):
    m = MotoreFrasi(lezioni_finte, 1)
    m.premi_carattere("a")
    m.premi_carattere("b")
    assert m.attende_invio is True
    # Un carattere qualsiasi al posto di Invio e' errore.
    assert m.premi_carattere("z") == ERRATO
    assert m.posizione == 2
    # premi_invio avanza.
    assert m.premi_invio() == CORRETTO
    assert m.token_corrente == "c"


def test_invio_sbagliato_non_registra_carattere(lezioni_finte):
    m = MotoreFrasi(lezioni_finte, 1)
    # Atteso 'a', premo Invio: errore, ma nessun carattere sbagliato da mostrare.
    assert m.premi_invio() == ERRATO
    assert m.ultimo_errato is None
    assert m.posizione == 0


# --- completamento frase -----------------------------------------------------
def test_completa_frase(lezioni_finte):
    m = MotoreFrasi(lezioni_finte, 1)
    m.premi_carattere("a")
    m.premi_carattere("x")  # errore
    m.premi_carattere("b")
    m.premi_carattere("q")  # errore (atteso invio)
    m.premi_invio()
    assert not m.frase_completata
    assert m.premi_carattere("c") == CORRETTO
    assert m.frase_completata
    r = m.risultato_frase()
    assert r.corretti == 4
    assert r.errori == 2
    assert r.tipo == "frasi"


def test_digita_dopo_completamento_innocuo(lezioni_finte):
    m = MotoreFrasi(lezioni_finte, 1)
    for t in ("a", "b"):
        m.premi_carattere(t)
    m.premi_invio()
    m.premi_carattere("c")
    assert m.frase_completata
    prima = (m.corretti, m.errori)
    m.premi_carattere("z")
    assert (m.corretti, m.errori) == prima


# --- navigazione -------------------------------------------------------------
def test_navigazione_frasi(lezioni_finte):
    m = MotoreFrasi(lezioni_finte, 1)
    assert m.numero_frasi == 2
    assert m.indice_frase == 0
    assert m.prossima_frase() is True
    assert m.indice_frase == 1
    assert m.token == ["d", "e"]
    # Oltre l'ultima frase non si va.
    assert m.prossima_frase() is False
    assert m.indice_frase == 1
    # Indietro fino alla prima.
    assert m.frase_precedente() is True
    assert m.indice_frase == 0
    assert m.frase_precedente() is False


def test_navigazione_resetta_stato(lezioni_finte):
    m = MotoreFrasi(lezioni_finte, 1)
    m.premi_carattere("a")
    m.premi_carattere("x")
    m.prossima_frase()
    assert m.posizione == 0
    assert m.corretti == 0
    assert m.errori == 0
    assert m.ultimo_errato is None


# --- ordine casuale delle frasi ---------------------------------------------
class RngRovescia(random.Random):
    """Generatore finto il cui `shuffle` rovescia invece di mescolare.

    Serve a provare che `mescola=True` chiami davvero `shuffle`: un ordine
    rovesciato e' inequivocabile, e non dipende dall'algoritmo di `random`, che
    fra una versione di Python e l'altra puo' produrre permutazioni diverse a
    parita' di seme.
    """

    def shuffle(self, x, *args, **kwargs) -> None:
        x.reverse()


def test_mescola_e_una_permutazione():
    frasi = ("uno", "due", "tre", "quattro")
    lez = Lezioni([Lezione(numero=1, tasti_introdotti="", frasi=frasi)])
    m = MotoreFrasi(lez, 1, mescola=True, rng=random.Random(0))
    ordine = [m.frase_testo]
    while m.prossima_frase():
        ordine.append(m.frase_testo)
    assert sorted(ordine) == sorted(frasi)  # nessuna frase persa o duplicata


def test_mescola_chiama_davvero_shuffle():
    """Senza questo, togliere `shuffle` da MotoreFrasi non farebbe cadere niente.

    L'assert sulla permutazione qui sopra e' vero anche per l'ordine del file:
    passava anche con un `shuffle` che non faceva nulla (revisione del
    5 settembre 2026).
    """
    frasi = ("uno", "due", "tre", "quattro")
    lez = Lezioni([Lezione(numero=1, tasti_introdotti="", frasi=frasi)])
    m = MotoreFrasi(lez, 1, mescola=True, rng=RngRovescia(0))
    ordine = [m.frase_testo]
    while m.prossima_frase():
        ordine.append(m.frase_testo)
    assert ordine == list(reversed(frasi))


def test_evita_ripetere_la_stessa_frase_al_rientro():
    import random
    frasi = ("uno", "due", "tre", "quattro")
    lez = Lezioni([Lezione(numero=1, tasti_introdotti="", frasi=frasi)])
    primo = MotoreFrasi(lez, 1, mescola=True, rng=random.Random(0)).frase_testo
    # Stesso seme -> stesso ordine, ma con `evita` la prima frase cambia.
    secondo = MotoreFrasi(lez, 1, mescola=True, rng=random.Random(0), evita=primo)
    assert secondo.frase_testo != primo


def test_default_mantiene_ordine_file():
    frasi = ("uno", "due", "tre")
    lez = Lezioni([Lezione(numero=1, tasti_introdotti="", frasi=frasi)])
    m = MotoreFrasi(lez, 1)  # senza mescola: ordine del file
    assert m.frase_testo == "uno"


# --- tempo / bpm -------------------------------------------------------------
def test_bpm_frase(lezioni_finte):
    orologio = Orologio(0.0)
    m = MotoreFrasi(lezioni_finte, 1, orologio=orologio)
    m.premi_carattere("a")  # avvia cronometro a t=0
    m.premi_carattere("b")
    m.premi_invio()
    orologio.t = 30.0
    m.premi_carattere("c")  # completa a t=30
    r = m.risultato_frase()
    assert r.durata_s == 30.0
    # 4 corretti, ma la prima ha fatto partire il cronometro: 3 in 30 s = 6 bpm
    # (fino al 23 ottobre 2026 dava 8, R25).
    assert r.bpm == 6.0


def test_bpm_due_battute_a_un_secondo_fanno_60():
    """Il caso del revisore (R25): prima dava 120."""
    orologio = Orologio(0.0)
    lez = Lezioni([Lezione(numero=1, tasti_introdotti="", frasi=("as",))])
    m = MotoreFrasi(lez, 1, orologio=orologio)
    m.premi_carattere("a")
    orologio.t = 1.0
    m.premi_carattere("s")
    assert m.risultato_frase().bpm == 60.0


def test_bpm_se_la_prima_battuta_e_sbagliata_le_giuste_contano_tutte():
    """Il cronometro l'ha fatto partire un errore: le due giuste stanno nel tempo."""
    orologio = Orologio(0.0)
    lez = Lezioni([Lezione(numero=1, tasti_introdotti="", frasi=("as",))])
    m = MotoreFrasi(lez, 1, orologio=orologio)
    m.premi_carattere("x")
    orologio.t = 1.0
    m.premi_carattere("a")
    orologio.t = 2.0
    m.premi_carattere("s")
    assert m.risultato_frase().bpm == 60.0


# --- integrazione con dati reali --------------------------------------------
def test_nel_corpus_vero_non_c_e_piu_nessun_invio(lezioni_reali):
    """Dal 23 agosto 2026 nessuna frase contiene il ® (richiesta dell'educatrice).

    Il motore continua a saperlo tokenizzare -- lo verificano i test sintetici qui
    sopra -- ma sui dati veri non ne incontra piu' nemmeno uno.
    """
    for numero in lezioni_reali.numeri:
        m = MotoreFrasi(lezioni_reali, numero)
        for _ in range(m.numero_frasi):
            assert TOKEN_INVIO not in m.token, f"lezione {numero}: {m.frase_testo!r}"
            m.prossima_frase()
