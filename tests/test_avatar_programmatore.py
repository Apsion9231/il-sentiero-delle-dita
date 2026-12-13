"""Test dell'ottavo avatar, "il programmatore" (29 agosto 2026).

Headless: SDL su driver fittizi, nessuna finestra. Stesso trattamento della guida
in `tests/test_scena_percorso.py`: non si verifica l'aspetto, ma la cosa che si
romperebbe in silenzio -- una tinta del ricalco lasciata fuori da
`_RUOLI_PROGRAMMATORE`. Un colore non mappato non fa cadere niente: resta il
colore del disegno, e nella palette MONOCROMATICA, dove ogni campitura deve
andare sul primario, diventa una macchia colorata in una schermata che di colori
non ne ha.
"""
import os
import re

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from ui import avatar, tema
from ui.avatar import _FOGLIO_PROGRAMMATORE, _RITAGLI_PROGRAMMATORE, _RUOLI_PROGRAMMATORE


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


def _programmatore(palette: dict, chiave: str) -> pygame.Surface:
    from ui import grafica

    return grafica.foglio(
        "avatar_programmatore.svg", _RUOLI_PROGRAMMATORE, palette,
        _RITAGLI_PROGRAMMATORE, _FOGLIO_PROGRAMMATORE,
        chiave_palette=chiave, con_fori=("programmatore",), colore_fori=palette["bianco"],
    )["programmatore"]


def _tinte(superficie: pygame.Surface) -> dict[tuple, int]:
    """Colore RGB -> quanti pixel opachi, sul disegno intero."""
    conteggio: dict[tuple, int] = {}
    for x in range(superficie.get_width()):
        for y in range(superficie.get_height()):
            r, g, b, a = superficie.get_at((x, y))
            if a > 200:
                conteggio[(r, g, b)] = conteggio.get((r, g, b), 0) + 1
    return conteggio


def test_e_un_disegno_ma_non_un_avatar_da_scegliere():
    # Dal 24 ottobre 2026 (E8, D5) il rifugista non si sceglie piu' come avatar
    # del profilo, ma resta il personaggio della parete.
    assert "programmatore" in avatar.AVATAR_DISEGNI
    assert "programmatore" not in avatar.AVATAR_SCELTA
    # Nome a schermo/voce "il rifugista" dal 3 settembre 2026; id e asset restano
    # "programmatore" (i profili salvati lo referenziano per id).
    assert avatar.nome_avatar("programmatore") == "il rifugista"


def test_ogni_ruolo_esiste_nella_palette_del_programmatore():
    for ruolo in set(_RUOLI_PROGRAMMATORE.values()):
        assert ruolo in tema.PALETTE_PROGRAMMATORE


def test_nessuna_campitura_del_file_resta_fuori_dai_ruoli():
    # Si guardano i colori DICHIARATI NEL FILE, non i pixel del raster (vedi lo
    # stesso test sulla guida per il motivo).
    testo = (config.CARTELLA_GRAFICA / "avatar_programmatore.svg").read_text(encoding="utf-8")
    testo = re.sub(r"<sodipodi:namedview.*?/>", "", testo, flags=re.S)
    dichiarati = {c.lower() for c in re.findall(r"fill[:=]\"?\s*(#[0-9a-fA-F]{6})", testo)}
    assert dichiarati, "nessun fill trovato: il ricalco e' cambiato di forma"
    assert dichiarati == set(_RUOLI_PROGRAMMATORE), (
        f"nel file ma senza ruolo: {sorted(dichiarati - set(_RUOLI_PROGRAMMATORE))}; "
        f"con ruolo ma non nel file: {sorted(set(_RUOLI_PROGRAMMATORE) - dichiarati)}"
    )


def test_in_monocromatica_il_disegno_non_ha_colori():
    # Soglia 20 invece dei 12 di test_scena_percorso: il ricalco e' molto piu'
    # ricco di quello della guida (barba a ciocche, dettagli della fotocamera,
    # lacci delle scarpe), quindi ha piu' perimetro e piu' pixel di
    # antialiasing sul bordo fra "linea" e le campiture. Un ruolo scappato dalla
    # mappa produrrebbe uno scarto di decine di punti su un canale intero (il
    # verde o il blu del colore originale, che qui non hanno alcun posto sulla
    # scala nero->primario): 20 lo becca comunque, la sola antialiasing no.
    tema.applica_palette("giallo_nero")
    try:
        assert tema.ILLUSTRAZIONI_MONO
        pr = tema.COLORE_PRIMARIO
        fuori = []
        for (r, g, b), n in _tinte(_programmatore(tema.palette_programmatore(), tema.chiave_programmatore())).items():
            t = r / pr[0] if pr[0] else 0
            atteso = (pr[0] * t, pr[1] * t, pr[2] * t)
            if max(abs(c - a) for c, a in zip((r, g, b), atteso)) > 20:
                fuori.append(((r, g, b), n))
        assert not fuori, f"tinte fuori dalla scala del primario: {fuori[:6]}"
    finally:
        tema.applica_palette("bianco_nero")


def test_le_aree_chiuse_sono_richiuse():
    # Il ricalco toglie il bianco ovunque (cinghie chiare, bianco degli occhi):
    # senza chiudi_fori resterebbero buchi da cui si vede il pannello sotto.
    P = tema.palette_programmatore()
    disegno = _programmatore(P, tema.chiave_programmatore())
    assert _tinte(disegno).get(tuple(P["bianco"][:3]), 0) > 0


@pytest.mark.parametrize("lato", [400, 1200])
def test_il_disegno_entra_nel_riquadro_richiesto(lato):
    disegno = avatar.superficie_avatar("programmatore", lato)
    assert max(disegno.get_width(), disegno.get_height()) <= lato


def test_avatar_sconosciuto_ripiega_sulla_marmotta():
    # Profili vecchi possono avere un id che non esiste (ne', per ora, il
    # contrario: la marmotta c'e' sempre). Vale anche per il nuovo avatar.
    assert avatar.superficie_avatar("boh", 300) is avatar.superficie_avatar("marmotta", 300)
