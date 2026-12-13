"""Test della cache degli asset vettoriali (`ui/grafica.py`).

Il primo, e di quelli che valgono un pomeriggio: la cache dei fogli
rasterizzati deve distinguere anche i RITAGLI richiesti, non solo file, palette e
dimensione. Due giochi possono chiedere lo stesso foglio con la stessa palette ma
pezzi diversi — il lupo vuole tutti e sei gli alberi, l'aquila i tre senza neve — e
senza i nomi nella chiave il secondo si ritrova i pezzi del primo.

Il difetto era gia' li' prima del quarto gioco: `giochi/marmotte.py` e
`giochi/orso.py` chiedono `scenografia.svg` con la stessa chiave e ritagli diversi,
e funzionavano solo perche' nella stessa sessione capitava sempre di caricare prima
il piu' ricco dei due. Il quarto gioco l'ha fatto saltare fuori come KeyError; il
caso peggiore pero' non e' quello — e' il pezzo sbagliato disegnato in silenzio.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from ui import grafica, tema

_RUOLI = {"#030603": "tratto", "#59864f": "abete_chiaro", "#426e4b": "abete",
          "#3a6a45": "abete_medio", "#2b5533": "abete_scuro", "#78492c": "tronco"}
_MISURA = (880, 1216)
_TUTTI = {
    "albero_slanciato": (31, 98, 270, 456),
    "albero_falde": (316, 99, 255, 455),
    "albero_slanciato_neve": (31, 646, 270, 454),
}
_ALCUNI = {"albero_slanciato": (31, 98, 270, 456)}


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    yield
    pygame.quit()
    tema.crea_font.cache_clear()  # vedi la nota in archivio/test_scena_crediti.py


def _foglio(ritagli):
    return grafica.foglio("alberi.svg", _RUOLI, tema.PALETTE_GIOCO, ritagli, _MISURA,
                          chiave_palette="test-cache")


def test_la_cache_distingue_i_ritagli_richiesti():
    pochi = _foglio(_ALCUNI)
    tutti = _foglio(_TUTTI)
    assert set(pochi) == set(_ALCUNI)
    assert set(tutti) == set(_TUTTI)
    # E la richiesta ristretta non e' stata sporcata da quella larga, ne' viceversa.
    assert set(_foglio(_ALCUNI)) == set(_ALCUNI)


def test_la_stessa_richiesta_torna_lo_stesso_oggetto():
    """La cache deve continuare a servire: e' quello che tiene il costo a zero
    dal secondo fotogramma in poi."""
    assert _foglio(_TUTTI) is _foglio(dict(_TUTTI))


# --- togli_sfondo / sfronda ---------------------------------------------------
# Le due utilita' nate col quinto gioco, per staccare la baita dal proprio cielo.
# Quello che va verificato non e' che "funzionino" ma le due cose non ovvie: che a
# decidere sia la TOPOLOGIA e non il colore (i vetri delle finestre sono dello
# stesso grigio-azzurro dei monti lontani e devono restare), e che `sfronda` conti
# i pixel invece di misurarne l'estensione.
def _scena_finta() -> pygame.Surface:
    """Un cielo con dentro una casa che ha una finestra del colore del cielo."""
    cielo = (100, 150, 200)
    sup = pygame.Surface((60, 60), pygame.SRCALPHA)
    sup.fill(cielo)
    pygame.draw.rect(sup, (0, 0, 0), pygame.Rect(20, 20, 20, 20))       # casa
    pygame.draw.rect(sup, cielo, pygame.Rect(26, 26, 8, 8))             # vetro
    return sup


def test_togli_sfondo_tiene_i_vetri_e_butta_il_cielo():
    pulita = grafica.togli_sfondo(_scena_finta(), [(100, 150, 200)])
    assert pulita.get_at((2, 2))[3] == 0        # cielo: via
    assert pulita.get_at((21, 21))[3] == 255    # muro: resta
    # Il vetro ha lo STESSO colore del cielo ma non tocca il bordo: resta.
    assert pulita.get_at((30, 30))[:3] == (100, 150, 200)
    assert pulita.get_at((30, 30))[3] == 255


def test_sfronda_toglie_due_filamenti_lontani():
    """Il caso che aveva fatto cadere la prima stesura: due righe sottili a quote
    diverse danno un'estensione grande quanto tutta la colonna, e misurando
    l'estensione invece dei pixel non veniva tolto niente."""
    sup = pygame.Surface((60, 60), pygame.SRCALPHA)
    pygame.draw.rect(sup, (0, 0, 0), pygame.Rect(20, 20, 20, 20))   # il soggetto
    pygame.draw.line(sup, (0, 0, 0), (0, 5), (59, 5))               # filamento alto
    pygame.draw.line(sup, (0, 0, 0), (0, 55), (59, 55))             # filamento basso
    pulita = grafica.sfronda(sup)
    assert pulita.get_at((2, 5))[3] == 0
    assert pulita.get_at((2, 55))[3] == 0
    assert pulita.get_at((25, 25))[3] == 255


# --- polpa e sagoma_ritirata --------------------------------------------------
# Le due maschere che servono a sostituire il CONTENUTO di un soggetto lasciandogli
# la sua sagoma (le facce dei pulcini, giochi/aquila.py). Qui si collaudano su un
# disegno finto, dove si sa in anticipo cosa deve restare e cosa no.
def _soggetto_finto(con_rametto: bool) -> pygame.Surface:
    """Un quadrato con contorno nero spesso su fondo di cielo, e -- se richiesto
    -- una barra che gli passa DAVANTI, come i rametti del nido."""
    sup = pygame.Surface((80, 80))
    sup.fill((146, 199, 224))
    pygame.draw.rect(sup, (17, 17, 17), pygame.Rect(20, 20, 40, 40))
    pygame.draw.rect(sup, (247, 196, 56), pygame.Rect(24, 24, 32, 32))
    if con_rametto:
        # Col SUO contorno, come i rametti veri: senza, il marrone aprirebbe un
        # varco nel contorno del quadrato e non ci sarebbe piu' un "dentro".
        pygame.draw.rect(sup, (17, 17, 17), pygame.Rect(0, 34, 80, 12))
        pygame.draw.rect(sup, (146, 96, 45), pygame.Rect(0, 37, 80, 6))
    return sup


def test_la_polpa_tiene_dentro_il_soggetto_e_fuori_il_contorno():
    dentro = grafica.polpa(_soggetto_finto(False), (17, 17, 17), 4)
    assert dentro.get_at((40, 40)) == 1, "il pieno del soggetto deve starci"
    assert dentro.get_at((21, 40)) == 0, "il contorno nero no"
    assert dentro.get_at((5, 40)) == 0, "il cielo nemmeno"


def test_la_polpa_lascia_fuori_cio_che_passa_davanti():
    """E' quello che tiene i rametti del nido davanti al pulcino: il loro colore
    e' collegato a quello che sta fuori dal contorno, quindi la maschera non li
    prende e chi disegna dentro la maschera non li cancella."""
    dentro = grafica.polpa(_soggetto_finto(True), (17, 17, 17), 4)
    assert dentro.get_at((40, 30)) == 1, "sopra la barra e' pieno di soggetto"
    assert dentro.get_at((40, 40)) == 0, "la barra passa davanti: resta fuori"


def test_la_sagoma_ritirata_toglie_il_contorno_del_soggetto():
    """Serve alla toppa, che non deve portarsi dentro il PROPRIO contorno: se lo
    porta, e la sua sagoma non coincide con quella su cui cade, disegna una
    seconda sagoma dentro la prima."""
    soggetto = pygame.Surface((80, 80), pygame.SRCALPHA)
    pygame.draw.circle(soggetto, (17, 17, 17), (40, 40), 30)
    pygame.draw.circle(soggetto, (247, 196, 56), (40, 40), 24)
    ritagliato = grafica.ritaglia_con(soggetto, grafica.sagoma_ritirata(soggetto, 7))
    bordo = pygame.mask.from_surface(ritagliato, 8)
    interno = bordo.copy()
    interno.invert()
    interno = grafica._gonfia(interno, 1)
    interno.invert()
    bordo.erase(interno, (0, 0))
    neri = sum(ritagliato.get_at((x, y))[:3] == (17, 17, 17)
               for y in range(80) for x in range(80) if bordo.get_at((x, y)))
    assert bordo.count() > 0
    assert neri == 0, "sul bordo della sagoma ritirata non deve restare contorno"
