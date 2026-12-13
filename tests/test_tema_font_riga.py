"""Test di `ui/tema.py::FontRiga`: una riga alta quanto i glifi che contiene.

Nasce dalla prova a mano di Riccardo del 24 ottobre 2026: con Luciole la "d"
dell'esercizio Tasti usciva dal bordo alto del riquadro, e nella frase "la vite"
la "i" stava piu' in basso delle altre lettere. Il file di Luciole dichiara
un'ascesa piu' bassa del puntino della "i" e delle accentate; SDL_ttf sposta
allora in giu' le scritte che ne contengono uno, e restituisce superfici piu'
alte di `get_height` con l'inchiostro tutto in cima (`note/schermate/
impostazioni-e-avatar.md`, "La prova a mano di Riccardo").

Si parte dalla scena dove si puo' (la lettera del Tasti), e dal widget che
disegna la frase (`widget.disegna_frase`) per l'allineamento.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core.lezioni import carica_lezioni
from ui import tema, widget
from ui.scena_caratteri import ScenaCaratteri

SCHERMO = (1920, 1080)
# Lettere senza discendenti: la riga piu' bassa del loro inchiostro e' la
# linea di base (piu' o meno l'overshoot delle tonde, che e' uguale per tutte).
SENZA_DISCENDENTI = "lavitedhbkx"


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    # Fondo BIANCO: un test sul nero non prova niente (CLAUDE.md, "Test").
    tema.applica_palette("nero_bianco")
    yield
    tema.applica_palette("bianco_nero")
    tema.applica_font(config.FONT_IDS[0])
    pygame.quit()
    tema.crea_font.cache_clear()


@pytest.fixture
def font_attivo(request):
    tema.applica_font(request.param)
    yield request.param
    tema.applica_font(config.FONT_IDS[0])


def _font(id_font: str, px: int) -> tema.FontRiga:
    return tema.FontRiga(str(config.FONT_DISPONIBILI[id_font]["file"]), px)


def _base(img: pygame.Surface) -> int:
    return img.get_bounding_rect().bottom


@pytest.mark.parametrize("px", [24, 60, 145])
@pytest.mark.parametrize("id_font", config.FONT_IDS)
def test_ogni_lettera_da_sola_sta_sulla_stessa_riga(id_font, px):
    """Disegnate una alla volta, le lettere hanno la stessa linea di base. Con
    Luciole la "i" scendeva di 7 px a corpo 100."""
    font = _font(id_font, px)
    basi = {c: _base(font.render(c, True, (0, 0, 0))) for c in SENZA_DISCENDENTI}
    assert max(basi.values()) - min(basi.values()) <= max(1, px // 50), basi


@pytest.mark.parametrize("px", [24, 60, 145])
@pytest.mark.parametrize("id_font", config.FONT_IDS)
def test_la_superficie_e_alta_quanto_dice_il_font(id_font, px):
    """Superficie, `get_height` e `size` dicono la stessa altezza per ogni
    carattere della riga, e nessun glifo viene tagliato."""
    font = _font(id_font, px)
    if not font.corretto:
        pytest.skip("il font contiene gia' tutta la riga: e' quello di pygame")
    for c in tema.CARATTERI_DELLA_RIGA:
        img = font.render(c, True, (0, 0, 0))
        assert img.get_height() == font.get_height() == font.size(c)[1], c
        _, _, basso, alto, _ = font.metrics(c)[0]
        inchiostro = img.get_bounding_rect()
        # La scatola di FreeType sborda dall'inchiostro di un paio di pixel
        # (l'arrotondamento): un glifo tagliato ne perderebbe molti di piu'.
        assert inchiostro.height >= alto - basso - max(2, px // 30), c


@pytest.mark.parametrize("id_font", config.FONT_IDS)
def test_una_maiuscola_accentata_non_viene_tagliata(id_font):
    """Fuori dalla riga, ma dalla tastiera non esce: se compare lo stesso, la
    riga si alza per quella scritta, senza tagliare l'accento."""
    font = _font(id_font, 100)
    img = font.render("È", True, (0, 0, 0))
    _, _, basso, alto, _ = font.metrics("È")[0]
    assert img.get_bounding_rect().height >= alto - basso - 1


@pytest.mark.parametrize("px", [40, 100, 145])
def test_con_liberation_non_cambia_niente(px):
    """Il default non ha bisogno della correzione: gli stessi pixel di pygame."""
    percorso = str(config.FONT_DISPONIBILI["arial"]["file"])
    nostro, nudo = tema.FontRiga(percorso, px), pygame.font.Font(percorso, px)
    assert not nostro.corretto
    for testo in ("la vite", "dhbì", "Gj|È€"):
        a = nostro.render(testo, True, (0, 0, 0))
        b = nudo.render(testo, True, (0, 0, 0))
        assert pygame.image.tobytes(a, "RGBA") == pygame.image.tobytes(b, "RGBA")
    assert nostro.get_height() == nudo.get_height()


def test_luciole_ha_bisogno_della_correzione():
    """Se un giorno il file di Luciole cambiasse, i test qui sopra smetterebbero
    di provare la correzione pur continuando a passare."""
    assert _font("luciole", 100).corretto


def test_lo_sfondo_e_la_tavolozza_si_conservano():
    """Con lo sfondo la superficie e' piena del suo colore; senza antialias e'
    a tavolozza, col colore chiave."""
    font = _font("luciole", 60)
    piena = font.render("li", True, (0, 0, 0), (255, 255, 255))
    assert piena.get_at((0, 0))[:3] == (255, 255, 255)
    assert piena.get_height() == font.get_height()
    secca = font.render("li", False, (0, 0, 0))
    assert secca.get_height() == font.get_height()
    assert secca.get_bounding_rect().height > 0


# --- dalla scena ----------------------------------------------------------------
class _AppFinta:
    def __init__(self):
        self.lezioni = carica_lezioni()
        self.schermo = pygame.Surface(SCHERMO)
        self.profilo_attivo = None


@pytest.mark.parametrize("font_attivo", config.FONT_IDS, indirect=True)
@pytest.mark.parametrize("carattere", list("dhbilfàìù$/("))
def test_la_lettera_del_tasti_sta_dentro_il_riquadro(font_attivo, carattere):
    """Nessun pixel della lettera fuori dalla cornice: con Luciole la "d" ne
    usciva dal bordo alto."""
    scena = ScenaCaratteri(_AppFinta(), 15)
    sup = pygame.Surface(SCHERMO)
    sup.fill(tema.COLORE_SFONDO)
    scena._disegna_riquadro_lettera(sup, carattere)
    rect = widget.riquadro(config.RIQUADRO_LETTERA_TASTI, SCHERMO)
    maschera = pygame.mask.from_threshold(
        sup, pygame.Color(*tema.COLORE_PRIMARIO), (8, 8, 8, 255))
    dentro = pygame.mask.Mask(SCHERMO)
    dentro.draw(pygame.mask.Mask(rect.size, fill=True), rect.topleft)
    fuori = maschera.count() - maschera.overlap_area(dentro, (0, 0))
    assert maschera.overlap_area(dentro, (0, 0)) > 0
    assert fuori == 0, f"{carattere}: {fuori} pixel fuori dal riquadro"


@pytest.mark.parametrize("font_attivo", config.FONT_IDS, indirect=True)
def test_la_frase_disegnata_lettera_per_lettera_sta_sulla_riga(font_attivo):
    """La frase delle Frasi si disegna un glifo alla volta, ognuno col suo
    colore: la "i" di "la vite" non deve stare piu' in basso delle altre."""
    font = tema.crea_font(120)
    sup = pygame.Surface((1600, 400))
    basi = {}
    x = 100
    for c in "la vite":
        sup.fill(tema.COLORE_SFONDO)
        widget.disegna_frase(sup, [(c, tema.COLORE_PRIMARIO)], font, x, 200, 1400)
        maschera = pygame.mask.from_threshold(
            sup, pygame.Color(*tema.COLORE_PRIMARIO), (8, 8, 8, 255))
        if c != " ":
            # Tutti i pezzi: il puntino della "i" e' un pezzo a se'.
            basi[c] = max(r.bottom for r in maschera.get_bounding_rects())
    assert max(basi.values()) - min(basi.values()) <= 2, basi
