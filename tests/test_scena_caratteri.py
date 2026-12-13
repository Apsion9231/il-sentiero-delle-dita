"""Test del feedback sonoro dell'esercizio Tasti.

Segnalazione dell'educatrice: "manca feedback sonoro alla digitazione (giusta o
sbagliata) delle lettere". Mancava solo meta': l'errore suonava, la battuta
giusta no -- era l'unico ramo di `_digita` senza `riproduci`, e un ramo mancante
non si vede rileggendo il codice.

Qui si verifica il caso per caso, piu' l'annuncio vocale che deve distinguere la
maiuscola dalla minuscola (l'altra segnalazione: `A` e `a` suonavano identiche).
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from audio.suoni import slugs_lettera
from core.lezioni import carica_lezioni
from ui import tema
from ui.scena_caratteri import ScenaCaratteri

SCHERMO = (1280, 720)


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    pygame.quit()
    tema.crea_font.cache_clear()  # vedi la nota in archivio/test_scena_crediti.py


class SuoniFinti:
    def __init__(self):
        self.annunci: list[tuple[str, ...]] = []
        self.eventi: list[str] = []

    def annuncia(self, *slugs: str, fallback: str | None = None,
                 antirimbalzo: float = 0.0, protetta: bool = False,
                 cede: bool = False) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str) -> None:
        self.eventi.append(evento)


class AppFinta:
    def __init__(self):
        self.lezioni = carica_lezioni()
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(SCHERMO)
        self.profilo_attivo = None
        # I tre font che App prepara: servono a chi collauda il disegno.
        alt = SCHERMO[1]
        self.font_titolo = tema.crea_font(tema.px_da_frazione(alt, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(alt, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(tema.px_da_frazione(alt, config.FRAZIONE_FONT_PICCOLO))


def scena(numero: int = 1) -> ScenaCaratteri:
    return ScenaCaratteri(AppFinta(), numero)


def _sbagliata(atteso: str) -> str:
    return "z" if atteso != "z" else "a"


# --- feedback per battuta -----------------------------------------------------
def test_la_battuta_giusta_suona():
    s = scena()
    s.app.suoni.eventi.clear()
    s._digita(s.motore.corrente)
    assert s.app.suoni.eventi == ["corretto"]


def test_la_battuta_sbagliata_suona_diverso():
    s = scena()
    s.app.suoni.eventi.clear()
    s._digita(_sbagliata(s.motore.corrente))
    assert s.app.suoni.eventi == ["errore"]


def test_ogni_battuta_ha_il_suo_suono():
    """Nessuna battuta resta muta, qualunque sia l'esito."""
    s = scena()
    s.app.suoni.eventi.clear()
    for _ in range(10):
        s._digita(_sbagliata(s.motore.corrente))
        s._digita(s.motore.corrente)
    assert len(s.app.suoni.eventi) == 20


def test_l_ultima_battuta_chiude_l_esercizio():
    s = scena()
    for _ in range(config.CARATTERI_PER_ESERCIZIO):
        s._digita(s.motore.corrente)
    assert s.motore.finito
    assert s.fase == "riepilogo"
    assert s.app.suoni.eventi[-2:] == ["corretto", "fine"]


def test_finito_l_esercizio_non_parte_nessun_annuncio_in_coda():
    s = scena()
    for _ in range(config.CARATTERI_PER_ESERCIZIO):
        s._digita(s.motore.corrente)
    assert s._ritardo_voce is None


# --- annuncio vocale ----------------------------------------------------------
def test_la_lettera_si_annuncia_dopo_la_pausa():
    s = scena()
    s._digita(s.motore.corrente)
    assert s._ritardo_voce == config.RITARDO_ANNUNCIO_TASTI_S
    s.app.suoni.annunci.clear()
    s.aggiorna(config.RITARDO_ANNUNCIO_TASTI_S + 0.01)
    assert len(s.app.suoni.annunci) == 1


def test_la_maiuscola_si_annuncia_come_maiuscola():
    # Lezione 8: il MAIUSC destro apre le maiuscole delle lettere di sinistra.
    s = scena(8)
    s.motore.corrente = "A"
    s.app.suoni.annunci.clear()
    s._annuncia_lettera()
    assert s.app.suoni.annunci == [("let_a", "maiuscola")]


def test_la_minuscola_no():
    s = scena(8)
    s.motore.corrente = "a"
    s.app.suoni.annunci.clear()
    s._annuncia_lettera()
    assert s.app.suoni.annunci == [("let_a",)]


def test_anche_i_segni_delle_ultime_lezioni_si_annunciano():
    # Erano i muti: fino a ieri `slug_lettera("@")` tornava None e non usciva voce.
    s = scena(15)
    for carattere, slug in (("@", "let_chiocciola"), ("%", "let_percento"),
                            ("?", "let_interrogativo"), ("è", "let_e_grave")):
        s.motore.corrente = carattere
        s.app.suoni.annunci.clear()
        s._annuncia_lettera()
        assert s.app.suoni.annunci == [(slug,)], carattere


# --- revisione del 23 agosto 2026 (osservazioni dell'educatrice) --------------
def _finisci(s: ScenaCaratteri) -> None:
    """Porta l'esercizio a termine digitando sempre la lettera giusta."""
    while not s.motore.finito:
        s._digita(s.motore.carattere_mostrato)


def test_a_fine_esercizio_si_sente_ottimo_lavoro():
    """Era "Bravo!", scritto e mai detto: ora e' "Ottimo lavoro!" e si legge."""
    s = scena(1)
    s.app.suoni.annunci.clear()
    _finisci(s)
    assert s.fase == "riepilogo"
    assert s.app.suoni.annunci == [("ottimo_lavoro",)]


@pytest.mark.parametrize("sblocco,slug", [
    ("frasi", "sbloccato_frasi"),
    ("gioco", "sbloccato_gioco"),
])
def test_lo_sblocco_si_accoda_a_ottimo_lavoro(sblocco, slug):
    """Due clip e basta: il canale voce ne accoda una sola in piu'.

    Prima erano due annunci separati (uno dalla scena, uno da _accredita_punti) e
    il secondo tagliava il primo.
    """
    s = scena(1)
    s.sblocco = sblocco
    s.app.suoni.annunci.clear()
    s._annuncia_fine()
    assert s.app.suoni.annunci == [("ottimo_lavoro", slug)]


def test_prosegui_e_indietro_si_leggono_a_voce():
    s = scena(1)
    _finisci(s)
    s.app.suoni.annunci.clear()
    s.gestisci_evento(pygame.event.Event(
        pygame.KEYDOWN, key=pygame.K_TAB, mod=0, unicode="", scancode=0))
    assert s.app.suoni.annunci == [("indietro",)]
    # ... e col mouse, che prima cambiava la selezione in silenzio.
    rect = dict((i, r) for r, i in s._zone_riepilogo(SCHERMO))[0]
    s.app.suoni.annunci.clear()
    s.gestisci_evento(pygame.event.Event(
        pygame.MOUSEMOTION, pos=rect.center, rel=(0, 0), buttons=(0, 0, 0)))
    assert s.app.suoni.annunci == [("prosegui",)]


def test_sul_riepilogo_sparisce_l_indietro_globale():
    s = scena(1)
    assert s.mostra_indietro()
    _finisci(s)
    assert not s.mostra_indietro()


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), SCHERMO])
def test_i_contatori_stanno_a_destra_senza_toccare_la_lettera(size):
    """Il vincolo del layout nuovo: la lettera finisce a 0.625, loro partono dopo.

    Erano due scritte in font_piccolo ai due estremi di una riga sopra la
    tastiera; l'educatrice ha chiesto di ingrandirli molto e di metterli
    entrambi nello spazio bianco in alto a destra.
    """
    from ui import widget
    lettera = widget.riquadro(config.RIQUADRO_LETTERA_TASTI, size)
    contatori = widget.riquadro(config.RIQUADRO_CONTATORI_TASTI, size)
    tastiera = widget.riquadro(config.RIQUADRO_TASTIERA_TASTI, size)
    assert contatori.left > lettera.right, size
    assert contatori.bottom <= tastiera.top, size
    assert pygame.Rect(0, 0, *size).contains(contatori), size


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_i_contatori_sono_molto_piu_grandi_di_prima(size):
    """La misura, non l'impressione: erano in font_piccolo (0.040 dell'altezza)."""
    from ui import tema, widget
    contatori = widget.riquadro(config.RIQUADRO_CONTATORI_TASTI, size)
    riga = pygame.Rect(contatori.x, contatori.y, contatori.width, contatori.height // 2)
    massima = f"Corretti: {config.CARATTERI_PER_ESERCIZIO} / {config.CARATTERI_PER_ESERCIZIO}"
    font = widget.font_nel_riquadro(riga, massima)
    piccolo = tema.crea_font(tema.px_da_frazione(size[1], config.FRAZIONE_FONT_PICCOLO))
    assert font.get_height() > piccolo.get_height() * 1.4, size
    # ... e la stringa piu' lunga ci sta comunque dentro.
    assert font.size(massima)[0] <= riga.width, size


def test_la_scena_si_disegna_senza_riquadro_d_errore():
    """Il riquadro nero "Hai premuto: X" non c'e' piu' in nessuna delle due fasi."""
    s = scena(1)
    assert not hasattr(s, "_disegna_riquadro_errore")
    s.motore.digita(_sbagliata(s.motore.carattere_mostrato))
    assert s.motore.ultimo_errato is not None, "il motore lo registra ancora"
    superficie = pygame.Surface(SCHERMO)
    s.disegna(superficie)  # non deve sollevare


# --- l'ingrandimento della lettera (arrivavano da tests/test_scena_crediti.py,
# archiviato il 3 settembre 2026 insieme a ui/scena_crediti.py: questi test non
# riguardano i Crediti, erano solo stati raccolti nello stesso file) ------------
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_la_lettera_dell_esercizio_tasti_e_molto_piu_grande(size):
    """Era rect.height * 0.62 su un riquadro alto 0.170: il glifo galleggiava."""
    from ui import widget

    rect = widget.riquadro(config.RIQUADRO_LETTERA_TASTI, size)
    prima = tema.crea_font(int(widget.riquadro((0.42, 0.030, 0.16, 0.170), size).height * 0.62))
    ora = widget.font_nel_riquadro(
        rect, "a", frazione=config.FRAZIONE_INCHIOSTRO_RIQUADRO_LETTERA
    )
    assert ora.get_height() > prima.get_height() * 1.30


def test_la_lettera_ha_la_stessa_misura_per_ogni_carattere():
    """Una lettera che cambia corpo a ogni battuta sarebbe illeggibile."""
    from ui import widget

    rect = widget.riquadro(config.RIQUADRO_LETTERA_TASTI, (1920, 1080))
    misure = {
        widget.font_nel_riquadro(
            rect, c, frazione=config.FRAZIONE_INCHIOSTRO_RIQUADRO_LETTERA
        ).get_height()
        for c in "aAàMiwZ,."
    }
    assert len(misure) == 1


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_la_lettera_sta_nel_suo_riquadro(size):
    from ui import widget

    rect = widget.riquadro(config.RIQUADRO_LETTERA_TASTI, size)
    font = widget.font_nel_riquadro(
        rect, "M", frazione=config.FRAZIONE_INCHIOSTRO_RIQUADRO_LETTERA
    )
    assert font.get_height() <= rect.height
    assert font.size("M")[0] <= rect.width


def test_il_riquadro_lettera_non_tocca_gli_altri_elementi():
    """Dal 23 agosto 2026 il vincolo in larghezza sono i CONTATORI, non piu' il
    riquadro d'errore (tolto), e in altezza la tastiera: la riga informativa che
    stava a 0.235 non c'e' piu'."""
    x, y, w, h = config.RIQUADRO_LETTERA_TASTI
    assert x + w <= config.RIQUADRO_CONTATORI_TASTI[0]
    assert y + h <= config.RIQUADRO_TASTIERA_TASTI[1]


# --- un evento con piu' caratteri (R17 del piano di ottobre 2026) -------------
def test_un_evento_con_piu_caratteri_accredita_il_giro_una_volta():
    """Con un solo carattere che manca, un TEXTINPUT "giusto+altro" chiudeva il
    giro e poi ci rientrava: punti, sessione e salvataggio due volte."""
    s = scena()
    accrediti = []
    s._accredita_punti = lambda: accrediti.append(1)
    s.motore.corretti = config.CARATTERI_PER_ESERCIZIO - 1
    s.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=s.motore.corrente + "x"))
    assert s.fase == "riepilogo"
    assert accrediti == [1]


# --- la barra spaziatrice su "Prosegui" (R2 del piano di ottobre 2026) --------
def _barra_spaziatrice(s: ScenaCaratteri) -> None:
    """Come la manda pygame: prima il tasto, poi lo spazio come testo."""
    s.gestisci_evento(pygame.event.Event(
        pygame.KEYDOWN, key=pygame.K_SPACE, mod=0, unicode=" ", scancode=0))
    s.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))


def test_prosegui_con_la_barra_non_parte_con_un_errore():
    s = scena(1)
    _finisci(s)
    _barra_spaziatrice(s)
    assert s.fase == "gioca"
    assert s.motore.errori == 0
    assert "errore" not in s.app.suoni.eventi[-1:]


def test_si_scarta_solo_lo_spazio_della_conferma():
    """Uno spazio battuto dopo, a giro in corso, resta un errore."""
    s = scena(1)
    _finisci(s)
    _barra_spaziatrice(s)
    s.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert s.motore.errori == 1


# --- F1 ridice la lettera (R11 del piano di ottobre 2026) ----------------------
def _f1() -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1, mod=0, unicode="", scancode=0)


def test_f1_ridice_la_lettera():
    s = scena(1)
    s.app.suoni.annunci.clear()
    s.gestisci_evento(_f1())
    assert s.app.suoni.annunci == [slugs_lettera(s.motore.corrente)]
    assert s.motore.errori == 0


def test_f1_annulla_l_annuncio_gia_in_attesa():
    """Altrimenti la lettera nuova si sentirebbe due volte di fila."""
    s = scena(1)
    s._digita(s.motore.carattere_mostrato)
    assert s._ritardo_voce is not None
    s.gestisci_evento(_f1())
    s.app.suoni.annunci.clear()
    s.aggiorna(config.RITARDO_ANNUNCIO_TASTI_S + 0.1)
    assert s.app.suoni.annunci == []
