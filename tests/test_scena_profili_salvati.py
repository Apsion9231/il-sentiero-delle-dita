"""Test della schermata "Profili salvati" (`ui/scena_profili_salvati.py`).

Dalla paginazione a tre tessere per pagina (29 agosto 2026, richiesta di
Riccardo: oltre tre profili la griglia andava a due righe e le tessere si
rimpicciolivano). Le cose che si collaudano sono quelle che NON farebbero
cadere niente da sole: un profilo perso fra due pagine, una freccia "avanti"
ancora presente sull'ultima pagina, una tessera che cambia misura da una
pagina all'altra, o il limite tolto (`config.MAX_PROFILI`) che lascia in giro
qualche resto.

Si parte SEMPRE dalla scena, mai da `ui/widget.py` (stessa regola di
`tests/test_scena_scelta_gioco.py`).
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import profili
from ui import tema
from ui.scena_profili_salvati import ScenaProfiliSalvati, _TESSERE_PER_PAGINA

RISOLUZIONI = [(1920, 1080), (1280, 720)]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    pygame.quit()
    tema.crea_font.cache_clear()  # vedi archivio/test_scena_crediti.py


class SuoniFinti:
    def __init__(self):
        self.annunci: list[tuple] = []
        self.eventi: list[str] = []

    def annuncia(self, *slugs, **kw) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str, **kw) -> None:
        self.eventi.append(evento)


class AppFinta:
    def __init__(self, n_profili: int, size=(1920, 1080)):
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(size)
        self.profili = [profili.Profilo(nome=f"Bimbo{i + 1}", avatar="marmotta")
                        for i in range(n_profili)]
        self.profilo_attivo = None
        self.aperte: list = []
        h = size[1]
        self.font_titolo = tema.crea_font(int(h * config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(int(h * config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(int(h * config.FRAZIONE_FONT_PICCOLO))

    def push(self, scena) -> None:
        self.aperte.append(scena)

    def ricarica_profili(self) -> None:
        pass


def _scena(n_profili: int, size=(1920, 1080)) -> tuple[AppFinta, ScenaProfiliSalvati]:
    app = AppFinta(n_profili, size)
    return app, ScenaProfiliSalvati(app)


def _tessere_a_schermo(scena) -> list:
    """I profili DAVVERO mostrati dalla pagina corrente, in ordine."""
    return [dato for tipo, dato in scena.voci if tipo == "profilo"]


# --- il limite tolto -----------------------------------------------------
def test_max_profili_non_esiste_piu():
    assert not hasattr(config, "MAX_PROFILI")


# --- niente pagine per pochi profili --------------------------------------
@pytest.mark.parametrize("n", [0, 1, 2, 3])
def test_fino_a_tre_profili_una_pagina_sola_senza_frecce(n):
    _, scena = _scena(n)
    assert scena._pagine() == 1
    tipi = [t for t, _ in scena.voci]
    assert "sx" not in tipi and "dx" not in tipi
    assert _tessere_a_schermo(scena) == scena.app.profili


# --- la paginazione non perde nessuno -------------------------------------
@pytest.mark.parametrize("n", [4, 5, 6, 7, 10])
def test_tutte_le_pagine_coprono_tutti_i_profili_senza_perderne_nessuno(n):
    app, scena = _scena(n)
    visti = []
    for pagina in range(scena._pagine()):
        scena.pagina = pagina
        scena._costruisci_voci()
        visti += _tessere_a_schermo(scena)
    assert visti == app.profili


def test_ogni_pagina_ha_al_piu_tre_tessere():
    _, scena = _scena(10)
    for pagina in range(scena._pagine()):
        scena.pagina = pagina
        scena._costruisci_voci()
        assert len(_tessere_a_schermo(scena)) <= _TESSERE_PER_PAGINA


def test_la_prima_pagina_non_ha_la_freccia_indietro():
    _, scena = _scena(7)
    tipi = [t for t, _ in scena.voci]
    assert "sx" not in tipi
    assert "dx" in tipi


def test_lultima_pagina_non_ha_la_freccia_avanti():
    _, scena = _scena(7)
    scena.pagina = scena._pagine() - 1
    scena._costruisci_voci()
    tipi = [t for t, _ in scena.voci]
    assert "dx" not in tipi
    assert "sx" in tipi


def test_una_pagina_di_mezzo_ha_entrambe_le_frecce():
    _, scena = _scena(7)  # tre pagine: 3+3+1
    scena.pagina = 1
    scena._costruisci_voci()
    tipi = [t for t, _ in scena.voci]
    assert "sx" in tipi and "dx" in tipi


# --- la tessera non cambia misura da una pagina all'altra ------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_tessera_ha_la_stessa_misura_su_tutte_le_pagine(size):
    _, scena = _scena(7, size)
    lati = set()
    for pagina in range(scena._pagine()):
        scena.pagina = pagina
        scena._costruisci_voci()
        for rect, i in scena._zone(size):
            if scena.voci[i][0] == "profilo":
                lati.add(rect.width)
    assert len(lati) == 1, f"tessere di misure diverse fra pagine: {lati}"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_frecce_restano_dentro_lo_schermo(size):
    _, scena = _scena(7, size)
    scena.pagina = 1
    scena._costruisci_voci()
    larghezza, altezza = size
    schermo = pygame.Rect(0, 0, larghezza, altezza)
    for rect, i in scena._zone(size):
        if scena.voci[i][0] in ("sx", "dx"):
            assert schermo.contains(rect), f"freccia fuori schermo: {rect}"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_frecce_non_si_sovrappongono_alla_tessera_vicina(size):
    """Segnalazione di Riccardo su uno screenshot: la freccia avanti mangiava
    il bordo dell'ultima tessera. Il margine deve reggere la cornice di focus
    di CHIUNQUE dei due sia a fuoco -- ma mai di tutti e due insieme, perche'
    il focus e' uno solo per volta: gonfiare entrambi i rettangoli nello
    stesso controllo chiederebbe il doppio dello spazio che serve davvero."""
    _, scena = _scena(7, size)  # tre pagine: la prima ha solo "dx"
    scena._costruisci_voci()
    margine = tema.FOCUS_SPORGENZA_PX + tema.FOCUS_BORDO_PX
    rette = {i: rect for rect, i in scena._zone(size)}
    tessere = [rette[i] for i, (t, _) in enumerate(scena.voci) if t == "profilo"]
    frecce = [rette[i] for i, (t, _) in enumerate(scena.voci) if t in ("sx", "dx")]
    for freccia in frecce:
        for tessera in tessere:
            # la freccia a fuoco (cornice sporgente) contro la tessera ferma...
            assert not freccia.inflate(margine * 2, margine * 2).colliderect(tessera), (
                f"freccia a fuoco {freccia} invade la tessera ferma {tessera}")
            # ...e la tessera a fuoco contro la freccia ferma.
            assert not tessera.inflate(margine * 2, margine * 2).colliderect(freccia), (
                f"tessera a fuoco {tessera} invade la freccia ferma {freccia}")


# --- girare pagina -----------------------------------------------------------
def test_girare_avanti_e_indietro_torna_alla_pagina_di_partenza():
    _, scena = _scena(7)
    assert scena.pagina == 0
    scena._gira(+1)
    assert scena.pagina == 1
    scena._gira(+1)
    assert scena.pagina == 2
    scena._gira(-1)
    scena._gira(-1)
    assert scena.pagina == 0


def test_girare_oltre_lultima_pagina_non_si_muove_e_suona_bloccato():
    app, scena = _scena(7)
    scena.pagina = scena._pagine() - 1
    scena._costruisci_voci()
    scena._gira(+1)
    assert scena.pagina == scena._pagine() - 1
    assert "elemento_bloccato" in app.suoni.eventi


def test_girare_prima_della_prima_pagina_non_si_muove_e_suona_bloccato():
    app, scena = _scena(7)
    scena._gira(-1)
    assert scena.pagina == 0
    assert "elemento_bloccato" in app.suoni.eventi


# --- eliminare un profilo sull'ultima pagina riporta indietro --------------
def test_eliminare_lultimo_profilo_di_una_pagina_riporta_alla_pagina_prima():
    app, scena = _scena(7)  # pagine: [1-3][4-6][7]
    scena.pagina = 2
    scena._costruisci_voci()
    app.profili.pop()  # sparisce Bimbo7, la terza pagina resta vuota
    scena._costruisci_voci()
    assert scena.pagina == 1


# --- ogni zona cliccabile punta a una voce che esiste davvero --------------
@pytest.mark.parametrize("n", [2, 7])
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_ogni_zona_punta_a_un_indice_valido_della_voci(n, size):
    _, scena = _scena(n, size)
    for _, i in scena._zone(size):
        assert 0 <= i < len(scena.voci)


def test_letichetta_vocale_delle_frecce():
    _, scena = _scena(7)
    scena.pagina = 1
    scena._costruisci_voci()
    tipo_a_indice = {t: i for i, (t, _) in enumerate(scena.voci)}
    assert scena._etichetta_vocale(tipo_a_indice["sx"]) == "indietro"
    assert scena._etichetta_vocale(tipo_a_indice["dx"]) == "avanti"


# --- eliminare: quando non riesce, e i nomi lunghi (R23, 24 ottobre 2026) ----------
def _in_conferma(app, scena):
    scena.modalita = "elimina"
    scena._costruisci_voci()
    scena.selezione = 0
    scena._attiva()          # tocca il primo profilo: si apre la conferma
    assert scena.modalita == "conferma"
    app.suoni.eventi.clear()


def test_se_l_eliminazione_non_riesce_non_suona_la_conferma(monkeypatch):
    """Prima il suono di "fatto" partiva comunque, anche col file bloccato."""
    app, scena = _scena(2)
    _in_conferma(app, scena)
    monkeypatch.setattr(profili, "elimina_profilo", lambda *a, **k: False)
    scena._risolvi_conferma("si")
    assert "profilo_creato" not in app.suoni.eventi
    assert app.suoni.eventi == ["errore"]
    # La conferma resta aperta, su "No", e lo dice a schermo.
    assert scena.modalita == "conferma" and scena.fallita
    assert scena.voci[scena.selezione][0] == "no"


def test_la_conferma_fallita_si_vede_scritta():
    """Il suono da solo non basta: il titolo deve cambiare."""
    app, scena = _scena(2)
    _in_conferma(app, scena)
    prima = pygame.Surface((1920, 1080))
    scena.disegna(prima)
    scena.fallita = True
    dopo = pygame.Surface((1920, 1080))
    scena.disegna(dopo)
    alto = pygame.Rect(0, 0, 1920, int(1080 * 0.30))
    assert pygame.image.tobytes(prima.subsurface(alto), "RGB") != \
        pygame.image.tobytes(dopo.subsurface(alto), "RGB")


def test_quando_riesce_suona_la_conferma_come_prima(monkeypatch):
    app, scena = _scena(2)
    _in_conferma(app, scena)
    monkeypatch.setattr(profili, "elimina_profilo", lambda *a, **k: True)
    scena._risolvi_conferma("si")
    assert app.suoni.eventi == ["profilo_creato"]
    assert scena.modalita == "scegli" and not scena.fallita


@pytest.mark.parametrize("nome", ["Massimiliano", "MMMMMMMMMMMM", "WWWWWWWWWWWW"])
@pytest.mark.parametrize("id_font", config.FONT_IDS)
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_togli_e_un_nome_di_dodici_lettere_restano_nella_tessera(size, id_font, nome):
    """Dodici lettere sono il massimo che "Nuovo profilo" accetta. Si guarda il
    DISEGNO: nella fascia del nome, fuori dalla tessera, non ci deve essere
    nessun pixel del colore della scritta."""
    tema.applica_font(id_font)
    try:
        app = AppFinta(0, size)
        app.profili = [profili.Profilo(nome=nome, avatar="marmotta")]
        scena = ScenaProfiliSalvati(app)
        scena.modalita = "elimina"
        scena._costruisci_voci()
        scena.selezione = len(scena.voci) - 1   # il focus su "Annulla", non sulla tessera
        superficie = pygame.Surface(size)
        scena.disegna(superficie)
        (rect, _), = [(r, i) for r, i in scena._zone(size) if scena.voci[i][0] == "profilo"]
        cy = rect.bottom - int(rect.height * 0.13)
        h = app.font_corpo.get_height()
        rosso = tuple(tema.COLORE_ERRORE)[:3]
        fuori = [
            x for y in range(cy - h // 2, cy + h // 2, 2)
            for x in list(range(0, rect.left - 2)) + list(range(rect.right + 2, size[0]))
            if tuple(superficie.get_at((x, y)))[:3] == rosso
        ]
        assert not fuori, f"la scritta esce dalla tessera di {len(fuori)} pixel"
    finally:
        tema.applica_font(config.FONT_IDS[0])
