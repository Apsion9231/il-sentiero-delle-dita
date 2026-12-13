"""Test della CORNICE DI FOCUS, il segnale "sei qui" (22 agosto 2026).

Fino a qui la selezione si vedeva da due cose: la cornice e un marcatore "> "
davanti al testo. L'educatrice ha fatto togliere il marcatore ("confonde il
bambino"), quindi la cornice e' rimasta **sola** -- e con lei ogni difetto che
prima passava inosservato perche' c'era il testo a rimediare.

Si collauda quello che non farebbe cadere niente:
  - una palette nuova senza il ruolo `focus`, o con un focus illeggibile sul
    proprio fondo (il giallo su bianco fa 1,4:1: la cornice sparisce e nessun
    test tradizionale se ne accorge);
  - il focus uguale al primario, che era il difetto di partenza in tre palette
    su cinque -- si vedeva la cornice ma non si distingueva dal bordo;
  - DUE cornici accese insieme (scena + pulsante Indietro), che e' esattamente
    la confusione che si stava togliendo;
  - il pulsante Indietro che tinge anche la SCRITTA invece della sola cornice.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from ui import tema, widget

RISOLUZIONI = [(1920, 1080), (1280, 720)]

# Soglia della redline del progetto: ogni tinta piena sta almeno a 7:1.
CONTRASTO_MINIMO = 7.0


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    yield
    tema.applica_palette("colori")
    pygame.quit()
    # La cache dei font e' di modulo e sopravvive a pygame.quit(): senza questo
    # il modulo di test successivo si ritrova Font inutilizzabili.
    tema.svuota_cache_font()


def _luminanza(rgb) -> float:
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrasto(a, b) -> float:
    la, lb = _luminanza(a), _luminanza(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def test_il_calcolo_del_contrasto_e_giusto():
    # Il metro prima delle misure: se sbaglia lui, tutti i test sotto mentono.
    assert contrasto((255, 255, 255), (0, 0, 0)) == pytest.approx(21.0, abs=0.01)
    assert contrasto((0, 0, 0), (0, 0, 0)) == pytest.approx(1.0, abs=0.01)


# --- il ruolo `focus` in ogni palette ----------------------------------------
def test_ogni_palette_dichiara_il_proprio_focus():
    # Senza il ruolo la palette ripiegherebbe su `evidenza` e nessuno se ne
    # accorgerebbe: quella e' una tinta da CAMPITURA (i tasti accesi), non da
    # cornice, ed era uguale al primario in tre palette su cinque.
    for pid in tema.PALETTE_IDS:
        assert "focus" in tema.PALETTE[pid], pid


@pytest.mark.parametrize("pid", tema.PALETTE_IDS)
def test_il_focus_si_legge_sul_proprio_fondo(pid):
    """La misura che ha bocciato il giallo su bianco (1,4:1).

    Una cornice sotto contrasto non fa cadere niente: si disegna, semplicemente
    non si vede. E' l'unico segnale di selezione rimasto, quindi qui si misura.
    """
    tema.applica_palette(pid)
    c = contrasto(tema.COLORE_FOCUS, tema.COLORE_SFONDO)
    assert c >= CONTRASTO_MINIMO, f"{pid}: focus a {c:.2f}:1 sul fondo"


@pytest.mark.parametrize("pid", [p for p in tema.PALETTE_IDS if p != "giallo_nero"])
def test_nelle_palette_a_colori_il_focus_non_e_il_primario(pid):
    """La richiesta dell'educatrice: "un colore diverso da quello attuale".

    L'unica esclusa e' la monocromatica, dove il colore non deve mai portare
    informazione e il focus si riconosce dalla FORMA (una seconda cornice).
    """
    tema.applica_palette(pid)
    assert tema.COLORE_FOCUS != tema.COLORE_PRIMARIO, pid


def test_nella_monocromatica_il_focus_resta_il_primario():
    # L'eccezione e' voluta (decisione di Riccardo) e va difesa: qualcuno
    # potrebbe "sistemarla" per uniformita' con le altre quattro.
    tema.applica_palette("giallo_nero")
    assert tema.COLORE_FOCUS == tema.COLORE_PRIMARIO


# --- la cornice: spessore, sporgenza, soppressione ---------------------------
def test_spessore_e_sporgenza_sono_misure_distinte():
    # Erano legate (la sporgenza era FOCUS_BORDO_PX*2): ingrossare la riga
    # spingeva la cornice piu' in fuori, e a 1280x720 lo spazio e' contato.
    assert tema.FOCUS_BORDO_PX > 0 and tema.FOCUS_SPORGENZA_PX > 0
    # La cornice non deve mangiarsi il bordo del pulsante: fra i due resta aria.
    assert tema.FOCUS_SPORGENZA_PX > tema.FOCUS_BORDO_PX


def test_la_cornice_sta_dove_deve_e_ha_lo_spessore_giusto():
    tema.applica_palette("bianco_nero")
    sup = pygame.Surface((400, 200))
    sup.fill(tema.COLORE_SFONDO)
    rect = pygame.Rect(100, 60, 200, 80)
    widget.disegna_focus(sup, rect)

    x = rect.centerx
    colonna = [sup.get_at((x, y))[:3] for y in range(200)]
    accesi = [y for y, c in enumerate(colonna) if c == tuple(tema.COLORE_FOCUS)]
    assert accesi, "la cornice non e' stata disegnata"
    # Il bordo alto comincia esattamente a FOCUS_SPORGENZA_PX sopra il pulsante
    assert accesi[0] == rect.top - tema.FOCUS_SPORGENZA_PX
    # ...ed e' spesso FOCUS_BORDO_PX (la prima corsa contigua di pixel accesi).
    corsa = 1
    while corsa < len(accesi) and accesi[corsa] == accesi[corsa - 1] + 1:
        corsa += 1
    assert corsa == tema.FOCUS_BORDO_PX


def test_la_cornice_a_filo_dello_schermo_rientra_invece_di_tagliarsi():
    """Il "Ripeti frase" delle Frasi sfora di 1 px a 1280x720.

    Quella schermata e' CHIUSA e non si tocca, quindi a cedere e' la cornice:
    se sporge si sposta dentro, e resta spessa quanto deve. Vale per ogni
    pulsante a filo, presente e futuro, senza rifare il conto dei margini.
    """
    tema.applica_palette("bianco_nero")
    sup = pygame.Surface((400, 200))
    sup.fill(tema.COLORE_SFONDO)
    # Pulsante col bordo basso a filo: la cornice sporgerebbe sotto lo schermo.
    rect = pygame.Rect(100, 200 - 80 - 2, 200, 80)
    widget.disegna_focus(sup, rect)

    x = rect.centerx
    accesi = [y for y in range(200)
              if sup.get_at((x, y))[:3] == tuple(tema.COLORE_FOCUS)]
    assert accesi, "la cornice non e' stata disegnata"
    assert max(accesi) <= 199, "la cornice esce dalla superficie"
    # Il bordo BASSO c'e' tutto: e' quello che si sarebbe perso col taglio.
    corse = 1
    for i in range(1, len(accesi)):
        if accesi[i] != accesi[i - 1] + 1:
            corse += 1
    assert corse == 2, "manca uno dei due bordi (alto/basso)"
    coda = 1
    for i in range(len(accesi) - 1, 0, -1):
        if accesi[i] == accesi[i - 1] + 1:
            coda += 1
        else:
            break
    assert coda == tema.FOCUS_BORDO_PX, "il bordo basso e' stato tagliato"


def test_focus_fuori_scena_spegne_la_cornice_della_scena():
    """Il difetto scoperto guardando la resa: due cornici accese insieme.

    Col focus sul pulsante Indietro la scena sotto continuava a evidenziare la
    propria voce, quindi il bambino vedeva DUE riquadri accesi e non sapeva
    quale fosse quello buono.
    """
    tema.applica_palette("bianco_nero")
    rect = pygame.Rect(100, 60, 200, 80)

    acceso = pygame.Surface((400, 200))
    acceso.fill(tema.COLORE_SFONDO)
    widget.disegna_focus(acceso, rect)

    spento = pygame.Surface((400, 200))
    spento.fill(tema.COLORE_SFONDO)
    widget.FOCUS_FUORI_SCENA = True
    try:
        widget.disegna_focus(spento, rect)
    finally:
        widget.FOCUS_FUORI_SCENA = False

    vuoto = pygame.Surface((400, 200))
    vuoto.fill(tema.COLORE_SFONDO)
    assert pygame.image.tobytes(spento, "RGB") == pygame.image.tobytes(vuoto, "RGB")
    assert pygame.image.tobytes(acceso, "RGB") != pygame.image.tobytes(vuoto, "RGB")


def test_il_pulsante_disegna_la_cornice_solo_da_selezionato():
    tema.applica_palette("bianco_nero")
    rect = pygame.Rect(100, 60, 200, 80)
    font = tema.crea_font(24)
    rese = {}
    for sel in (False, True):
        sup = pygame.Surface((400, 200))
        sup.fill(tema.COLORE_SFONDO)
        widget.disegna_pulsante(sup, rect, "PROVA", font, selezionato=sel)
        rese[sel] = sup
    fuori = pygame.Rect(0, 0, 400, 200)
    accesi = {
        sel: any(
            rese[sel].get_at((x, y))[:3] == tuple(tema.COLORE_FOCUS)
            for x in range(fuori.width) for y in range(fuori.height)
        )
        for sel in (False, True)
    }
    assert accesi[True] and not accesi[False]


def test_il_testo_del_pulsante_non_porta_mai_il_marcatore():
    """Il "> " davanti alla voce selezionata e' stato tolto il 22 agosto 2026.

    Si confrontano le due rese al netto della cornice: il TESTO deve stare negli
    stessi pixel, selezionato o no. Col marcatore si spostava a destra.
    """
    tema.applica_palette("bianco_nero")
    rect = pygame.Rect(100, 60, 200, 80)
    font = tema.crea_font(24)
    interno = rect.inflate(-8, -8)   # dentro il bordo, dove c'e' solo il testo
    rese = []
    for sel in (False, True):
        sup = pygame.Surface((400, 200))
        sup.fill(tema.COLORE_SFONDO)
        widget.disegna_pulsante(sup, rect, "PROVA", font, selezionato=sel)
        rese.append(pygame.image.tobytes(sup.subsurface(interno), "RGB"))
    assert rese[0] == rese[1]


# --- il pulsante Indietro -----------------------------------------------------
class _AppFinta:
    """Il minimo che serve a far girare App._disegna_indietro."""

    def __init__(self, size):
        import main

        self.altezza = size[1]
        self.schermo = pygame.Surface(size)
        self.font_indietro = tema.crea_font(
            tema.px_da_frazione(size[1], config.FRAZIONE_FONT_INDIETRO))
        self._stack = [None, None]      # > 1: il pulsante e' visibile
        self.scena_attiva = None        # nessuna scena: nessun veto sul pulsante
        self._hover_indietro = False
        self._focus_indietro = False
        self._rect_indietro = main.App._rect_indietro.__get__(self)
        self._indietro_visibile = main.App._indietro_visibile.__get__(self)
        self._disegna_indietro = main.App._disegna_indietro.__get__(self)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_indietro_colora_la_cornice_ma_non_la_scritta(size):
    """La correzione chiesta dall'educatrice sul pulsante Indietro.

    Era l'unico punto dell'app in cui l'evidenza tingeva anche il testo e la
    freccia. Qui si guarda DENTRO il pulsante: li' non deve finire un solo
    pixel del colore di focus, che vive solo sulla cornice esterna.
    """
    tema.applica_palette("colori")   # focus bianco, primario rosso: ben distinti
    app = _AppFinta(size)
    app._focus_indietro = True
    app.schermo.fill(tema.COLORE_SFONDO)
    app._disegna_indietro()

    rect = app._rect_indietro()
    dentro = rect.inflate(-6, -6)    # dentro il bordo del pulsante
    intrusi = [
        (x, y) for x in range(dentro.left, dentro.right)
        for y in range(dentro.top, dentro.bottom)
        if app.schermo.get_at((x, y))[:3] == tuple(tema.COLORE_FOCUS)
    ]
    assert not intrusi, f"{size}: colore di focus dentro il pulsante: {intrusi[:5]}"
    # ...e la cornice c'e' davvero, se no il test sopra passerebbe per niente.
    fuori = rect.inflate(tema.FOCUS_SPORGENZA_PX * 2, tema.FOCUS_SPORGENZA_PX * 2)
    assert any(
        app.schermo.get_at((x, fuori.top + 1))[:3] == tuple(tema.COLORE_FOCUS)
        for x in range(fuori.left, fuori.right)
    )


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_cornice_di_indietro_sta_dentro_lo_schermo(size):
    app = _AppFinta(size)
    rect = app._rect_indietro()
    fuori = rect.inflate(tema.FOCUS_SPORGENZA_PX * 2, tema.FOCUS_SPORGENZA_PX * 2)
    assert pygame.Rect(0, 0, *size).contains(fuori), (size, fuori)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_indietro_e_cresciuto_del_20_percento(size):
    """+20% chiesto dall'educatrice, su rettangolo E scritta.

    Il confronto e' con le misure di prima (altezza 0.075 dell'altezza schermo,
    corpo 0.040): sono scritte qui perche' il test dica *da cosa* e' cresciuto.
    """
    app = _AppFinta(size)
    rect = app._rect_indietro()
    prima_alt = int(size[1] * 0.075)
    assert rect.height == pytest.approx(prima_alt * 1.2, rel=0.02)
    assert rect.width == pytest.approx(int(prima_alt * 1.2) * 3.4, rel=0.02)
    corpo_prima = tema.px_da_frazione(size[1], config.FRAZIONE_FONT_PICCOLO)
    corpo_ora = tema.px_da_frazione(size[1], config.FRAZIONE_FONT_INDIETRO)
    assert corpo_ora == pytest.approx(corpo_prima * 1.2, rel=0.03)


def test_il_corpo_di_indietro_non_e_quello_condiviso():
    # font_piccolo lo usano decine di schermate: ingrandire quello avrebbe
    # ingrandito il testo in tutta l'app invece che nel solo pulsante.
    assert config.FRAZIONE_FONT_INDIETRO != config.FRAZIONE_FONT_PICCOLO


# --- il veto delle scene sul pulsante Indietro (23 agosto 2026) --------------
class _ScenaFinta:
    """Una scena che puo' dire di no al pulsante Indietro globale."""

    def __init__(self, mostra: bool):
        self._mostra = mostra

    def mostra_indietro(self) -> bool:
        return self._mostra

    def al_confine(self) -> bool:
        return True

    def assumi_focus(self) -> None:
        pass


def _app_con(scena):
    app = _AppFinta(RISOLUZIONI[0])
    app._stack = [None, scena]
    app.scena_attiva = scena
    return app


def test_una_scena_puo_nascondere_l_indietro_globale():
    """I riepiloghi di fine esercizio hanno gia' un Indietro grande al centro."""
    import main

    for mostra in (True, False):
        app = _app_con(_ScenaFinta(mostra))
        app._indietro_visibile = main.App._indietro_visibile.__get__(app)
        assert app._indietro_visibile() is mostra


def test_dove_e_nascosto_non_prende_ne_focus_ne_clic():
    """Se il pulsante non si vede, non deve nemmeno rispondere."""
    import main

    app = _app_con(_ScenaFinta(False))
    for nome in ("_indietro_visibile", "_rect_indietro", "_evento_indietro",
                 "_evento_tab_indietro"):
        setattr(app, nome, getattr(main.App, nome).__get__(app))
    app.suoni = type("S", (), {"annuncia": lambda *a, **k: None})()
    app.pop = lambda: pytest.fail("il pulsante nascosto non deve tornare indietro")
    rect = app._rect_indietro()
    clic = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center)
    assert app._evento_indietro(clic) is False
    tab = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB, mod=0,
                             unicode="", scancode=0)
    assert app._evento_tab_indietro(tab) is False
    assert app._focus_indietro is False
