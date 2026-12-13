"""Test della home (`ui/scena_profili.py`): le etichette delle due tessere.

Il 10 settembre 2026 le tessere sono passate da "Nuovo sentiero"/"Sentieri
salvati" a **"Nuovo profilo"/"Chi si allena oggi?"** (richiesta dell'educatrice).
La seconda e' molto piu' lunga di quella che sostituisce e a corpo fisso NON ci
stava: 519 px contro i 482 della tessera a 1920x1080, 348 contro 321 a 1280x720.

Da qui `ScenaProfili.font_etichetta_tessera`, che misura invece di stimare -- la
stessa cura che il titolo della home aveva gia' -- e sceglie **un corpo solo per
tutte e due**: le tessere stanno affiancate, e misurandole separatamente "Nuovo
profilo" resterebbe grande accanto a una vicina rimpicciolita.

Le regole sempre valide stanno in `CLAUDE.md`.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from ui import tema
from ui.scena_profili import NOMI_TESSERA, ScenaProfili

RISOLUZIONI = [(1920, 1080), (1280, 720)]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    pygame.quit()
    tema.crea_font.cache_clear()


class SuoniFinti:
    def annuncia(self, *slugs, **kw) -> None:
        pass

    def riproduci(self, evento: str, **kw) -> None:
        pass


class AppFinta:
    def __init__(self, size):
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(size)
        self.profili: list = []
        self.profili_corrotti: list = []
        h = size[1]
        self.font_titolo = tema.crea_font(int(h * config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(int(h * config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(int(h * config.FRAZIONE_FONT_PICCOLO))


def _tessere(size):
    """(scena, [rettangoli delle due tessere]) a quella risoluzione."""
    scena = ScenaProfili(AppFinta(size))
    rects = [rect for rect, i in scena._zone(size)
             if scena.voci[i][0] in NOMI_TESSERA]
    assert len(rects) == 2
    return scena, rects


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_l_etichetta_sta_dentro_la_tessera(size):
    """Nessuna delle due etichette sborda dalla tessera che la porta."""
    scena, rects = _tessere(size)
    for rect in rects:
        font = scena.font_etichetta_tessera(rect)
        utile = rect.width * config.FRAZIONE_LARGHEZZA_ETICHETTA_TESSERA
        # Ogni etichetta contro il font di OGNI tessera, non solo della sua:
        # e' questo incrocio a pretendere UN CORPO SOLO per tutte e due. Un test
        # separato "le due tessere hanno lo stesso corpo" non poteva cadere --
        # le tessere sono identiche di misura, quindi qualunque formula per
        # rettangolo da' lo stesso risultato. Provato, e infatti non cadeva.
        for nome in NOMI_TESSERA.values():
            largo = font.size(nome)[0]
            assert largo <= utile, (
                f"{size}: \"{nome}\" e' larga {largo} px, la tessera ne lascia "
                f"{utile:.0f}"
            )


# Un terzo test -- "il corpo non cresce mai oltre `font_corpo`" -- e' stato scritto
# e poi tolto: non poteva cadere. La fascia e' alta quanto `font_corpo`, ma a
# decidere il corpo e' la LARGHEZZA di "Chi si allena oggi?", che morde molto
# prima; raddoppiando apposta il tetto d'altezza il test restava verde. Protegge
# davvero solo un futuro con due etichette corte, e allora si riscrivera'.
