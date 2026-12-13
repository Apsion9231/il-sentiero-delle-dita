"""Test della schermata Percorso (`ui/scena_percorso.py`).

Fino al 24 ottobre 2026 questo file provava soprattutto il disegno della guida
che indica la tastiera; quel disegno e i suoi test sono in `archivio/` (vedi
`archivio/guida_indica.py`). Restano il pannello dell'avatar e l'ingrandimento
della tastiera.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from ui import tema

RISOLUZIONI = [(1920, 1080), (1280, 720)]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    pygame.quit()
    # Vedi archivio/test_scena_crediti.py: la cache dei font sopravvive a pygame.quit() e i
    # suoi Font resterebbero al modulo di test successivo, ormai inutilizzabili.
    tema.crea_font.cache_clear()


@pytest.mark.parametrize("id_avatar", config.AVATAR_PROFILI)
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_l_avatar_entra_nel_pannello(size, id_avatar):
    """In cima alla colonna destra c'e' l'avatar del bambino, scalato col lato
    del pannello: deve entrarci, qualunque animale sia."""
    from core import profili
    from ui.scena_percorso import ScenaPercorso

    class AppFinta:
        def __init__(self, size):
            self.schermo = pygame.Surface(size)
            self.profilo_attivo = profili.Profilo(nome="RIC", avatar=id_avatar)
            altezza = size[1]
            self.font_titolo = tema.crea_font(int(altezza * config.FRAZIONE_FONT_TITOLO))
            self.font_corpo = tema.crea_font(int(altezza * config.FRAZIONE_FONT_CORPO))
            self.font_piccolo = tema.crea_font(int(altezza * config.FRAZIONE_FONT_PICCOLO))
            self.lezioni = None

    class ScenaSpoglia(ScenaPercorso):
        def __init__(self, app):
            self.app = app
            self._misura = None
            self._disegni = {}

    scena = ScenaSpoglia(AppFinta(size))
    pannello = scena._rect_guida(size)
    disegno = scena.disegno_avatar(size)
    assert disegno.get_bounding_rect().width > pannello.width // 3, "disegno minuscolo o vuoto"
    assert disegno.get_width() <= pannello.width
    assert disegno.get_height() <= pannello.height


# --- l'ingrandimento della tastiera (arrivavano da tests/test_scena_crediti.py,
# archiviato il 3 settembre 2026 insieme a ui/scena_crediti.py: questi test non
# riguardano i Crediti, erano solo stati raccolti nello stesso file) ------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_tastiera_del_percorso_e_piu_grande_di_prima(size):
    """Il lato del tasto era 64 px a 1080p e 43 a 720p (fascia larga 0.58)."""
    from ui import widget
    from ui.widget_tastiera import TastieraVirtuale

    tastiera = TastieraVirtuale()
    prima = tastiera.passo(widget.riquadro((0.04, 0.24, 0.58, 0.44), size))
    ora = tastiera.passo(widget.riquadro(config.RIQUADRO_TASTIERA_PERCORSO, size))
    assert ora > prima * 1.08


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_tasti_nuovi_non_vanno_a_capo_piu_di_prima(size):
    """La colonna destra ha pagato la tastiera: non deve pagare troppo.

    A 0.28 di larghezza la riga della lezione 1 ("a  s  d  f  l  SPAZIO", 548 px
    a 1080p) andava a capo, e "SPAZIO" finiva sull'icona della vetta.
    """
    from ui import widget
    from core.lezioni import carica_lezioni

    lezioni = carica_lezioni()
    font = tema.crea_font(tema.px_da_frazione(size[1], config.FRAZIONE_FONT_CORPO))
    prima = int(size[0] * 0.30)
    ora = widget.riquadro(config.RIQUADRO_COLONNA_PERCORSO, size).width
    for numero in lezioni.numeri:
        tasti = lezioni.lezione(numero).tasti_introdotti
        assert len(widget.avvolgi(tasti, font, ora)) <= len(
            widget.avvolgi(tasti, font, prima)
        ), f"lezione {numero}"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_tastiera_del_percorso_sta_nella_sua_fascia(size):
    """Coi tasti quadrati le 5 righe devono entrare nell'altezza della fascia."""
    from ui import widget
    from ui.widget_tastiera import TastieraVirtuale

    tastiera = TastieraVirtuale()
    rect = widget.riquadro(config.RIQUADRO_TASTIERA_PERCORSO, size)
    for _codice, kr in tastiera.disposizione(rect):
        assert rect.contains(kr)


def test_la_tastiera_non_invade_la_colonna_destra():
    x, _y, w, _h = config.RIQUADRO_TASTIERA_PERCORSO
    x_col, _, w_col, _ = config.RIQUADRO_COLONNA_PERCORSO
    assert x + w <= x_col
    assert x_col + w_col <= 1.0


# --- "PAROLE E FRASI" (E3 del piano di ottobre 2026) --------------------------
def _scena_etichette(size):
    """Il Percorso col solo necessario per misurare le etichette dei pulsanti."""
    from ui.scena_percorso import ScenaPercorso

    class AppFinta:
        def __init__(self):
            self.font_piccolo = tema.crea_font(
                tema.px_da_frazione(size[1], config.FRAZIONE_FONT_PICCOLO))

    class ScenaSpoglia(ScenaPercorso):
        def __init__(self):
            self.app = AppFinta()

    return ScenaSpoglia()


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_le_etichette_dei_pulsanti_entrano(size):
    """La piu' lunga e' "PAROLE E FRASI": a 4:3 non entra nel corpo normale."""
    from ui.scena_percorso import _ETICHETTE

    scena = _scena_etichette(size)
    larghezza = scena._zone_bottoni(size)[0][0].width
    font = scena._font_etichette(larghezza)
    for testo in _ETICHETTE.values():
        assert font.size(testo)[0] < larghezza, (size, testo)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_a_16_9_le_etichette_restano_del_corpo_di_prima(size):
    scena = _scena_etichette(size)
    larghezza = scena._zone_bottoni(size)[0][0].width
    assert scena._font_etichette(larghezza) is scena.app.font_piccolo
