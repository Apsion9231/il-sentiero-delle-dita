"""Test dell'hover sulla scelta dell'avatar (11 settembre 2026).

Segnalazione di Riccardo provando l'app: col TAB il focus si accendeva sulle due
frecce, col mouse sopra le stesse frecce non si accendeva niente. In tutto il
resto dell'app hover = focus (regola di Fase 2, voluta dall'educatrice), quindi
qui l'incoerenza era un difetto vero.

Si collauda quello che non farebbe cadere niente:
  - il puntatore sopra una freccia non accendeva la cornice;
  - l'annuncio vocale ripetuto a ogni pixel di movimento (il MOUSEMOTION arriva
    a raffica: senza il confronto con la zona precedente, la voce balbetta);
  - la cornice che resta accesa su una freccia dopo che il puntatore se n'e'
    andato -- e' cosi' che si finisce con DUE cornici accese insieme quando il
    puntatore arriva su Indietro, che e' la confusione che si sta togliendo.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from ui import avatar, tema
from ui.scena_crea_profilo import ScenaCreaProfilo

SCHERMO = (1280, 720)


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    pygame.quit()
    tema.crea_font.cache_clear()


class SuoniFinti:
    def __init__(self):
        self.annunci: list[tuple[str, ...]] = []
        self.eventi: list[str] = []

    def annuncia(self, *slugs: str, fallback: str | None = None,
                 antirimbalzo: float = 0.0, protetta: bool = False,
                 cede: bool = False) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str, *, protetta: bool = False) -> None:
        self.eventi.append(evento)


class AppFinta:
    def __init__(self):
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(SCHERMO)
        alt = SCHERMO[1]
        self.font_titolo = tema.crea_font(tema.px_da_frazione(alt, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(alt, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(tema.px_da_frazione(alt, config.FRAZIONE_FONT_PICCOLO))


def _scena_avatar() -> ScenaCreaProfilo:
    scena = ScenaCreaProfilo(AppFinta())
    scena.nome = "Ada"
    scena.fase = "avatar"
    return scena


def _muovi(scena: ScenaCreaProfilo, pos) -> None:
    scena.gestisci_evento(pygame.event.Event(pygame.MOUSEMOTION, pos=pos,
                                             rel=(0, 0), buttons=(0, 0, 0)))


def _zone(scena: ScenaCreaProfilo):
    return scena._zone_avatar(SCHERMO)


def test_il_puntatore_sopra_una_freccia_accende_il_focus():
    """Il difetto segnalato: hover = focus in tutto il resto dell'app."""
    scena = _scena_avatar()
    zone = _zone(scena)
    for indice in (0, 1):           # freccia sinistra, freccia destra
        scena.focus_avatar = -1
        _muovi(scena, zone[indice][0].center)
        assert scena.focus_avatar == indice, f"zona {indice}"


def test_il_puntatore_sull_avatar_accende_la_sua_zona():
    scena = _scena_avatar()
    _muovi(scena, _zone(scena)[2][0].center)
    assert scena.focus_avatar == 2


def test_muovere_il_mouse_non_cambia_l_avatar_scelto():
    """Hover accende il focus, non attiva: l'avatar lo cambia il clic."""
    scena = _scena_avatar()
    zone = _zone(scena)
    for _ in range(5):
        _muovi(scena, zone[1][0].center)
    assert scena.sel_avatar == 0


def test_l_annuncio_non_riparte_a_ogni_pixel_di_movimento():
    """MOUSEMOTION arriva a raffica: la voce deve parlare una volta sola."""
    scena = _scena_avatar()
    rect = _zone(scena)[0][0]
    scena.app.suoni.annunci.clear()
    for dx in range(6):             # sei pixel dentro la stessa freccia
        _muovi(scena, (rect.centerx + dx, rect.centery))
    assert len(scena.app.suoni.annunci) == 1


def test_uscire_dalla_freccia_spegne_la_cornice():
    """Se restasse accesa, sopra Indietro se ne vedrebbero DUE insieme."""
    scena = _scena_avatar()
    zone = _zone(scena)
    _muovi(scena, zone[0][0].center)
    assert scena.focus_avatar == 0
    # Un punto vuoto della schermata: in basso a sinistra non c'e' nessuna zona.
    vuoto = (4, SCHERMO[1] - 4)
    assert not any(rect.collidepoint(vuoto) for rect, _ in zone)
    _muovi(scena, vuoto)
    assert scena.focus_avatar == -1


def test_una_sola_zona_alla_volta_ha_il_focus():
    """Le tre zone non si sovrappongono e il focus ne tiene una sola."""
    scena = _scena_avatar()
    zone = _zone(scena)
    _muovi(scena, zone[0][0].center)
    _muovi(scena, zone[1][0].center)
    assert scena.focus_avatar == 1

    # ...e a schermo la cornice accesa e' una sola: la freccia col focus.
    superficie = pygame.Surface(SCHERMO)
    scena.disegna(superficie)
    fuoco = tuple(tema.COLORE_FOCUS)
    accesa = [
        indice for indice in (0, 1)
        if any(superficie.get_at((x, zone[indice][0].top - tema.FOCUS_SPORGENZA_PX))[:3] == fuoco
               for x in range(zone[indice][0].left, zone[indice][0].right))
    ]
    assert accesa == [1]


def test_il_clic_lascia_la_cornice_dove_sta_il_puntatore():
    scena = _scena_avatar()
    zone = _zone(scena)
    scena.gestisci_evento(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, button=1, pos=zone[1][0].center))
    assert scena.focus_avatar == 1
    assert scena.sel_avatar == 1 % len(avatar.AVATAR_SCELTA)


# --- quali avatar si scelgono (E8, D5: 24 ottobre 2026) -----------------------
def test_si_scelgono_solo_i_sei_animali():
    """La guida e il rifugista non sono piu' nella scelta: sfogliando tutto il
    giro si incontrano i sei animali, e nient'altro."""
    scena = _scena_avatar()
    visti = []
    for _ in range(len(avatar.AVATAR_SCELTA) + 2):
        visti.append(avatar.AVATAR_SCELTA[scena.sel_avatar])
        scena._muovi_avatar("dx")
    assert set(visti) == {"marmotta", "stambecco", "aquila", "orso", "lupo", "cervo"}
    assert scena.app.suoni.annunci and all(
        a[0] not in ("guida", "programmatore") for a in scena.app.suoni.annunci)


def test_i_due_personaggi_restano_disegni_dei_giochi():
    assert {"guida", "programmatore"} <= set(avatar.AVATAR_DISEGNI)
    assert set(avatar.AVATAR_SCELTA) < set(avatar.AVATAR_DISEGNI)


# --- il "Benvenuto" non si fa tagliare (R16 del revisore, 24 ottobre 2026) -----
class _RegistroVoce:
    """Al posto dei suoni veri: segna gli annunci, ignora tutto il resto."""

    def __init__(self):
        self.annunci: list[tuple[str, ...]] = []
        self.protetti: list[tuple[str, ...]] = []

    def annuncia(self, *slugs, fallback=None, antirimbalzo=0.0, protetta=False, cede=False):
        self.annunci.append(slugs)
        if protetta:
            self.protetti.append(slugs)

    def __getattr__(self, nome):
        return lambda *a, **k: None


def test_dopo_la_creazione_l_ultima_voce_e_il_benvenuto():
    """Prima `_crea` diceva "benvenuto", poi tornava un attimo alla home, che
    rientrando leggeva "Il sentiero delle dita" come clip protetta sullo stesso
    canale: il bambino sentiva il nome del programma al posto del saluto. Ora la
    home non rientra, e il benvenuto e' l'ultima voce chiesta -- protetto, cosi'
    il nome di un pulsante sotto il puntatore non lo copre."""
    from main import App
    from ui.scena_profili import ScenaProfili
    from ui.scena_profilo import ScenaProfilo

    app = App(schermo_intero=False, dimensione=(320, 240))
    sotto = list(app._stack)          # App apre gia' da sola la home
    assert sotto and isinstance(sotto[-1], ScenaProfili)
    crea = ScenaCreaProfilo(app)
    app.push(crea)
    crea.nome, crea.fase = "Ada", "avatar"

    app.suoni = _RegistroVoce()
    crea._crea()

    assert app.suoni.annunci[-1] == ("benvenuto",)
    assert ("il_sentiero_delle_dita",) not in app.suoni.annunci
    assert ("benvenuto",) in app.suoni.protetti
    # La home resta sotto, il menu del bambino prende il posto di "Nuovo profilo".
    assert app._stack[:-1] == sotto and isinstance(app._stack[-1], ScenaProfilo)
    assert app.profilo_attivo.nome == "Ada"
