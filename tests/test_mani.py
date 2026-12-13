"""Test della geometria delle mani sopra la tastiera (Fase 3, ui/mani.py).

Headless: SDL su driver fittizi, nessuna finestra. Non si verifica l'aspetto (per
quello ci sono le rese in "Mock Giochi/Prototipi Mani/"), ma le invarianti che
tengono in piedi il disegno: le nocche sotto la propria colonna e su un arco, i
dorsi separati e interi, e la regola del movimento del dito che sulla fila bassa
non deve scattare.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import dita, tastiera
from ui import mani, tema
from ui.widget_tastiera import TastieraVirtuale

RISOLUZIONI = [(1920, 1080), (1280, 720)]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    pygame.quit()
    tema.crea_font.cache_clear()  # vedi la nota in archivio/test_scena_crediti.py


def _tasti(size):
    rect = pygame.Rect(
        int(size[0] * config.RIQUADRO_TASTIERA_TASTI[0]),
        int(size[1] * config.RIQUADRO_TASTIERA_TASTI[1]),
        int(size[0] * config.RIQUADRO_TASTIERA_TASTI[2]),
        int(size[1] * config.RIQUADRO_TASTIERA_TASTI[3]),
    )
    return TastieraVirtuale().rettangoli(rect)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_ogni_nocca_sta_sotto_la_propria_colonna(size):
    tasti = _tasti(size)
    nocche = mani._nocche(tasti)
    for id_dito in (*mani._DITA_SX, *mani._DITA_DX):
        base = tasti[dita.TASTO_RIPOSO[id_dito]]
        x, y = nocche[id_dito]
        assert x == base.centerx
        assert y > base.bottom, "la nocca deve stare SOTTO il tasto di riposo"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_nocche_stanno_su_un_arco_non_su_una_retta(size):
    # E' la correzione che distingue una mano da un guanto, e va nell'ordine di
    # una mano vera: il MEDIO e' il dito piu' lungo, quindi ha la nocca piu'
    # lontana dai tasti, il MIGNOLO e' il piu' corto e ce l'ha piu' vicina. La
    # prima versione aveva le due proporzioni invertite.
    nocche = mani._nocche(_tasti(size))
    for gruppo in (mani._DITA_SX, mani._DITA_DX):
        quote = {d: nocche[d][1] for d in gruppo}
        medio = next(d for d in gruppo if d.startswith("medio"))
        mignolo = next(d for d in gruppo if d.startswith("mignolo"))
        assert quote[medio] == max(quote.values()), "il medio e' il dito piu' lungo"
        assert quote[mignolo] == min(quote.values()), "il mignolo e' il piu' corto"
        assert len(set(quote.values())) == 4, "quattro quote diverse, non una retta"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_due_pollici_stanno_sulla_barra_spaziatrice(size):
    # Il pollice batte la barra, che e' il tasto piu' frequente di tutti: senza,
    # il pannello insegnerebbe una diteggiatura incompleta.
    tasti = _tasti(size)
    barra = tasti["spazio"]
    nocche = mani._nocche(tasti)
    punte = {d: mani._punta_riposo(d, tasti) for d in mani._POLLICI}
    for id_dito in mani._POLLICI:
        assert barra.left < punte[id_dito].x < barra.right
        assert barra.top <= punte[id_dito].y <= barra.bottom
        assert nocche[id_dito][1] > barra.bottom, "la nocca sta sotto la barra"
    # Uno a sinistra e uno a destra del centro, non tutti e due nello stesso punto.
    assert punte["pollice_sx"].x < barra.centerx < punte["pollice_dx"].x


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_pollici_sono_piu_corti_e_piu_larghi_delle_altre_dita(size):
    # Tozzo e molto inclinato: sono le due cose che distinguono il pollice a colpo
    # d'occhio, e stanno tutte e due nei dizionari di config.
    assert config.FRAZIONE_LUNGHEZZA_DITO["pollice"] < min(
        v for k, v in config.FRAZIONE_LUNGHEZZA_DITO.items() if k != "pollice")
    assert config.FRAZIONE_LARGHEZZA_DITO["pollice"] > max(
        v for k, v in config.FRAZIONE_LARGHEZZA_DITO.items() if k != "pollice")
    assert abs(config.ANGOLO_RIPOSO_DITO["pollice"]) > max(
        abs(v) for k, v in config.ANGOLO_RIPOSO_DITO.items() if k != "pollice")


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_due_mani_sono_identiche_e_separate(size):
    tasti = _tasti(size)
    dorso_sx, dorso_dx = mani._rect_dorsi(tasti)
    corpo_sx, corpo_dx = mani._rect_corpi(tasti)
    assert corpo_sx.right < corpo_dx.left, "le due campate non devono sovrapporsi"
    assert dorso_sx.right < dorso_dx.left, "i due dorsi non devono sovrapporsi"
    # Stessa forma e stessa fascia verticale: le due mani appoggiano allo stesso
    # modo, e un arrotondamento diverso fra le due si vedrebbe.
    assert dorso_sx.size == dorso_dx.size
    assert dorso_sx.top == dorso_dx.top


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_dorsi_stanno_dentro_lo_schermo(size):
    # Col disegno della Fase 2 il polso usciva dal bordo basso (il foglio era in
    # verticale e si scalava per larghezza). Il disegno nuovo e' largo e basso e
    # ci sta tutto: se un giorno tornasse a uscire, e' un errore di ancoraggio.
    tasti = _tasti(size)
    dorso_sx, dorso_dx = mani._rect_dorsi(tasti)
    assert dorso_sx.bottom <= size[1], "il dorso non deve uscire dal bordo basso"
    assert mani.rect_ingombro(tasti).contains(dorso_sx.union(dorso_dx))


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_dorso_copre_la_base_di_tutte_le_dita(size):
    # La giunzione fra dito e dorso non si deve vedere: ogni nocca deve cadere
    # dentro il dorso della propria mano (e' quello che regola
    # FRAZIONE_SOVRAPPOSIZIONE_PALMO).
    tasti = _tasti(size)
    nocche = mani._nocche(tasti)
    for gruppo, dorso in zip((mani._DITA_SX, mani._DITA_DX), mani._rect_dorsi(tasti)):
        for id_dito in gruppo:
            x, y = nocche[id_dito]
            assert dorso.collidepoint(x, y), f"{id_dito}: nocca fuori dal dorso"


def _dito_si_muove(tasti, id_dito, codice):
    """True se `id_dito` lascia il riposo per arrivare sul tasto `codice`."""
    nocca = pygame.Vector2(mani._nocche(tasti)[id_dito])
    riposo = mani._punta_riposo(id_dito, tasti)
    finale = mani._punta_ammessa(nocca, riposo, mani._punto_tasto(tasti[codice]),
                                 (riposo - nocca).length(), mani._angolo_max(id_dito))
    return finale != riposo


def _si_muove(tasti, carattere):
    """True se il dito della LETTERA lascia il riposo (non quello del modificatore)."""
    bersagli = dita.dita_per(carattere)
    codice, _ = dita.tasto_e_modificatore(carattere)
    id_dito = next((d for d, t in bersagli.items() if t == codice), None)
    if id_dito is None:
        return False
    return _dito_si_muove(tasti, id_dito, codice)


def _caratteri_di_riga(riga: int) -> list[str]:
    # Fuori i tasti di RIPOSO: li' il dito preme dov'e' gia' e non si sposta, ed
    # e' quello che verifica test_i_tasti_di_riposo_non_muovono_il_dito.
    riposi = set(dita.TASTO_RIPOSO.values())
    return [t.base for t in tastiera.carica().tasti
            if t.riga == riga and t.bersagliabile and t.base
            and not t.base.isspace() and t.codice not in riposi]


@pytest.mark.parametrize("size", RISOLUZIONI)
@pytest.mark.parametrize("riga", [0, 1, 2, 3])
def test_ogni_fila_muove_il_dito(size, riga):
    # Tutte e quattro, fila bassa compresa: li' il dito si accorcia fino al 55%
    # della sua lunghezza a riposo, che e' quello che fa un dito vero quando si
    # piega in giu'. Prima quella fila restava ferma.
    tasti = _tasti(size)
    for carattere in _caratteri_di_riga(riga):
        assert _si_muove(tasti, carattere), f"{carattere!r} deve muovere il dito"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_maiusc_muove_anche_il_mignolo_che_lo_tiene(size):
    # Con la maiuscola le dita che si muovono devono essere DUE: la lettera e il
    # mignolo della mano opposta sul tasto MAIUSC. Prima ne partiva una sola,
    # perche' MAIUSC chiede 68 gradi e il limite era 45.
    tasti = _tasti(size)
    for carattere, mignolo, tasto_maiusc in (("A", "mignolo_dx", "maiusc_dx"),
                                             ("é", "mignolo_sx", "maiusc_sx")):
        bersagli = dita.dita_per(carattere)
        assert bersagli.get(mignolo) == tasto_maiusc
        assert _dito_si_muove(tasti, mignolo, tasto_maiusc), \
            f"{carattere!r}: {mignolo} deve arrivare su {tasto_maiusc}"
    # E con una maiuscola la cui lettera NON sta sul tasto di riposo si muovono
    # tutte e due le dita, che e' il caso pieno.
    for id_dito, codice in dita.dita_per("T").items():
        assert _dito_si_muove(tasti, id_dito, codice), f"'T': {id_dito} deve muoversi"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_pollice_non_va_su_altgr(size):
    # Il solo caso speciale della regola (config.ANGOLO_MAX_POLLICE): Alt Gr gli
    # chiederebbe 65 gradi e un allungo di 2.36, su un dito che si riconosce
    # proprio per essere corto e tozzo.
    tasti = _tasti(size)
    assert not _dito_si_muove(tasti, "pollice_dx", dita.TASTO_ALTGR)


def test_il_modificatore_parte_prima_della_lettera():
    # La sequenza da insegnare: prima il mignolo su MAIUSC, poi la lettera. A
    # meta' avanzamento il primo e' arrivato e la seconda non e' ancora partita.
    quota = config.FRAZIONE_FASE_MODIFICATORE
    modificatrici = {"mignolo_dx"}
    a_meta = mani._avanzamento_fase("mignolo_dx", quota, modificatrici)
    lettera = mani._avanzamento_fase("mignolo_sx", quota, modificatrici)
    assert a_meta == 1.0, "il modificatore e' gia' sul tasto"
    assert lettera == 0.0, "la lettera non e' ancora partita"
    # E a fine sequenza il modificatore e' ancora giu': MAIUSC si TIENE premuto.
    assert mani._avanzamento_fase("mignolo_dx", 1.0, modificatrici) == 1.0
    assert mani._avanzamento_fase("mignolo_sx", 1.0, modificatrici) == 1.0
    # Senza modificatore il dito parte subito e prende tutta la finestra.
    assert mani._avanzamento_fase("indice_sx", 1.0, set()) == 1.0
    assert mani._avanzamento_fase("indice_sx", 0.0, set()) == 0.0


def test_la_maiuscola_dura_il_doppio_di_una_lettera():
    assert mani.fasi(dita.dita_per("f")) == 1
    assert mani.fasi(dita.dita_per("A")) == 2
    assert mani.fasi(dita.dita_per("@")) == 2
    durata = config.DURATA_ANIMAZIONE_MS / 1000.0
    assert mani.avanzamento(durata, dita.dita_per("f")) == 1.0
    assert mani.avanzamento(durata, dita.dita_per("A")) == pytest.approx(0.5)
    assert mani.avanzamento(2 * durata, dita.dita_per("A")) == 1.0


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_tasti_di_riposo_non_muovono_il_dito(size):
    tasti = _tasti(size)
    for id_dito, codice in dita.TASTO_RIPOSO.items():
        if id_dito.startswith("pollice"):
            continue
        base = tastiera.carica().tasto(codice).base
        assert not _si_muove(tasti, base)


def test_disegna_in_tutte_le_palette_senza_errori():
    tasti = _tasti((1920, 1080))
    superficie = pygame.Surface((1920, 1080))
    for nome in tema.PALETTE_IDS:
        tema.applica_palette(nome)
        for carattere in ("f", "t", "b", "A", "@", "€", " "):
            for avanzamento in (0.0, 0.5, 1.0):
                mani.disegna_mani(superficie, tasti, bersagli=dita.dita_per(carattere),
                                  avanzamento=avanzamento)
    tema.applica_palette("bianco_nero")


def test_carattere_senza_dito_non_alza_eccezioni():
    # Il trattino lungo compare in una frase e non sta su nessun tasto: le mani
    # devono restare a riposo, non sparire ne' rompersi.
    tasti = _tasti((1920, 1080))
    superficie = pygame.Surface((1920, 1080))
    mani.disegna_mani(superficie, tasti, bersagli=dita.dita_per("—"))
