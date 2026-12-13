"""Test delle serigrafie della tastiera virtuale (24 ottobre 2026).

Con Luciole i simboli impilati di un tasto si accavallavano ("!" sul "1", "("
dentro l'"8", la "|" attraverso la "\\"), un po' anche con Liberation. Ogni tasto
con piu' incisioni ora misura il proprio corpo
(`ui/widget_tastiera.py::corpi_serigrafie`); le lettere non scendono mai.
La storia: `note/tastiera-e-mani.md`, "Le serigrafie si misurano tasto per tasto".
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
import pytest

import config
from ui import tema, widget_tastiera
from ui.widget_tastiera import TastieraVirtuale

# I lati dei tasti che si vedono davvero: le Frasi a 1080p (101), il Tasti a
# 1080p (~84), il Tasti a 720p (~60) e la tastiera piccola della lezione (~40).
LATI = [101, 84, 60, 40]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("nero_bianco")
    yield
    tema.applica_palette("bianco_nero")
    tema.applica_font(config.FONT_IDS[0])
    pygame.quit()
    tema.crea_font.cache_clear()


@pytest.fixture(params=config.FONT_IDS)
def font_attivo(request):
    tema.applica_font(request.param)
    yield request.param
    tema.applica_font(config.FONT_IDS[0])


def _tasti(tastiera):
    tasti = tastiera.tasti.values() if isinstance(tastiera.tasti, dict) else tastiera.tasti
    return [t for t in tasti if t.stile != "speciale"]


def _distanza(posati) -> int:
    """Lo spazio verticale piu' piccolo fra l'inchiostro di due serigrafie dello
    stesso tasto, misurato spostando una maschera finche' tocca l'altra: un
    metodo diverso dalla convoluzione del codice, apposta."""
    maschere = [(pygame.mask.from_surface(img, 1), pos) for img, pos in posati]
    peggiore = 10 ** 6
    for n, (a, pa) in enumerate(maschere):
        for b, pb in maschere[n + 1:]:
            for d in range(0, 40):
                tocca = any(
                    a.overlap(b, (pb.x - pa.x + dx, pb.y - pa.y + dy))
                    for dx in range(-d, d + 1) for dy in (-d, d)
                ) or any(
                    a.overlap(b, (pb.x - pa.x + dx, pb.y - pa.y + dy))
                    for dy in range(-d, d + 1) for dx in (-d, d)
                )
                if tocca:
                    peggiore = min(peggiore, d)
                    break
    return peggiore


@pytest.mark.parametrize("lato", LATI)
def test_due_serigrafie_dello_stesso_tasto_non_si_toccano(font_attivo, lato):
    """Fra l'inchiostro di due incisioni dello stesso tasto resta almeno
    SPAZIO_SERIGRAFIE del lato (minimo 2 px), in tutti e tre i caratteri."""
    tastiera = TastieraVirtuale()
    corpo = int(lato * config.FRAZIONE_FONT_SERIGRAFIA)
    kr = pygame.Rect(0, 0, lato, lato)
    spazio = max(2, round(lato * config.SPAZIO_SERIGRAFIE))
    for tasto in _tasti(tastiera.tastiera):
        if len(tasto.glifi) < 2:
            continue
        corpi = widget_tastiera.corpi_serigrafie(
            tasto.glifi, kr.size, corpo, tastiera.tastiera.corpi_relativi)
        posati = widget_tastiera._posa(tasto.glifi, corpi, kr, (255, 255, 255))
        assert _distanza(posati) >= spazio, [t for _, t in tasto.glifi]


@pytest.mark.parametrize("lato", LATI)
def test_le_lettere_non_scendono_mai(font_attivo, lato):
    """Un tasto con un'incisione sola tiene il corpo del 100 %: e' il motivo per
    cui la misura e' tasto per tasto e non per tutta la tastiera."""
    tastiera = TastieraVirtuale()
    corpo = int(lato * config.FRAZIONE_FONT_SERIGRAFIA)
    for tasto in _tasti(tastiera.tastiera):
        if len(tasto.glifi) != 1:
            continue
        (ruolo, _), = tasto.glifi
        atteso = max(8, int(corpo * tastiera.tastiera.corpi_relativi.get(ruolo, 1.0)))
        assert widget_tastiera.corpi_serigrafie(
            tasto.glifi, (lato, lato), corpo, tastiera.tastiera.corpi_relativi) == (atteso,)


def test_la_tastiera_si_disegna_in_tutti_i_caratteri_alla_stessa_misura():
    """Disegna la stessa tastiera, alla stessa misura, nei tre caratteri uno
    dopo l'altro: e' il caso in cui una chiave di cache senza il carattere
    darebbe a Luciole i corpi misurati su Liberation. Lo scopre la sentinella
    delle chiavi di cache (tests/conftest.py)."""
    tastiera = TastieraVirtuale()
    sup = pygame.Surface((1600, 500))
    rect = sup.get_rect().inflate(-40, -40)
    codice = next(iter(tastiera.tastiera.codici_di("|")))
    kr = dict(tastiera.disposizione(rect))[codice]
    tasto = tastiera.tastiera.tasto(codice)
    corpi = {}
    try:
        for id_font in config.FONT_IDS:
            tema.applica_font(id_font)
            font = tema.crea_font(60)
            sup.fill(tema.COLORE_SFONDO)
            tastiera.disegna(sup, rect, font)
            corpo = min(int(kr.height * config.FRAZIONE_FONT_SERIGRAFIA), font.get_height())
            corpi[id_font] = widget_tastiera.corpi_serigrafie(
                tasto.glifi, kr.size, corpo, tastiera.tastiera.corpi_relativi)
    finally:
        tema.applica_font(config.FONT_IDS[0])
    # Il tasto "|\" scende di piu' con Luciole che con Liberation: se la cache
    # non distinguesse i caratteri, i corpi sarebbero uguali.
    assert corpi["luciole"] != corpi["arial"]
