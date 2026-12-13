"""Test della pagina Record giochi (`ui/scena_record.py`).

Sostituisce la schermata Statistiche, che di test non ne aveva nessuno.

Le cose che si collaudano qui sono quelle che NON farebbero cadere niente da
sole: dieci righe che non ci stanno in una schermata (e l'unico rimedio sarebbe
lo scorrimento, cioe' il difetto da cui si parte), un corpo del carattere diverso
da riga a riga, un record letto su una lezione sola invece che su tutte, o uno
zero al posto del trattino dove il gioco non esiste ancora.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import impostazioni, profili
from giochi import elenco
from ui import tema
from ui.scena_record import ScenaRecord

RISOLUZIONI = [(1920, 1080), (1280, 720)]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    tema.applica_font(impostazioni.FONT_DEFAULT)
    pygame.quit()
    tema.svuota_cache_font()  # vedi la nota in archivio/test_scena_crediti.py


@pytest.fixture(autouse=True)
def _font_di_partenza():
    tema.applica_font(impostazioni.FONT_DEFAULT)
    yield
    tema.applica_font(impostazioni.FONT_DEFAULT)


class SuoniFinti:
    def __init__(self):
        self.annunci: list[tuple[str, ...]] = []
        self.eventi: list[str] = []

    def annuncia(self, *slugs: str, **kw) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str, **kw) -> None:
        self.eventi.append(evento)


class AppFinta:
    """Solo cio' che la scena tocca davvero.

    I corpi si ricavano dalle frazioni VERE di config: con corpi fissi si
    collauderebbe un font che l'app non usa mai (lezione di test_scena_tastiere).
    """

    def __init__(self, size=(1280, 720), profilo=None):
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(size)
        self.altezza = size[1]
        self.profilo_attivo = profilo
        h = self.altezza
        self.font_titolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_PICCOLO))


def _profilo(**record) -> profili.Profilo:
    """Profilo in memoria (mai su disco) con dei record gia' messi.

    `record` e' {gioco: {lezione: punti}}.
    """
    p = profili.Profilo(nome="Emi", avatar="marmotta")
    for gioco, per_lezione in record.items():
        for lezione, punti in per_lezione.items():
            p.stato_lezione(lezione).record_giochi[gioco] = punti
    return p


# --- le righe -----------------------------------------------------------------
def test_le_righe_sono_sempre_dieci_anche_a_profilo_vuoto():
    """Il numero di righe non dipende da quanto il bambino ha giocato."""
    assert len(ScenaRecord(AppFinta(profilo=_profilo())).righe()) == config.TOTALE_GIOCHI


def test_le_righe_sono_dieci_anche_senza_nessun_profilo_attivo():
    assert len(ScenaRecord(AppFinta()).righe()) == config.TOTALE_GIOCHI


def test_i_nomi_delle_righe_sono_quelli_dell_elenco():
    righe = ScenaRecord(AppFinta(profilo=_profilo())).righe()
    assert [nome for nome, _ in righe] == [p.titolo for p in elenco.GIOCHI]


def test_il_punteggio_e_il_massimo_su_tutte_le_lezioni():
    """Lo stesso gioco ricade su piu' lezioni: la riga mostra il migliore."""
    profilo = _profilo(marmotte={1: 40, 6: 120, 11: 90})
    righe = ScenaRecord(AppFinta(profilo=profilo)).righe()
    assert righe[0] == (elenco.GIOCHI[0].titolo, "120")


def test_trattino_dove_il_gioco_non_e_mai_stato_giocato():
    """Lo zero direbbe "partita andata male", il trattino non dice niente."""
    profilo = _profilo(marmotte={1: 40})
    righe = ScenaRecord(AppFinta(profilo=profilo)).righe()
    assert righe[1][1] == config.SENZA_RECORD


def test_trattino_su_tutte_le_righe_dei_giochi_che_non_esistono():
    profilo = _profilo(marmotte={1: 40})
    righe = ScenaRecord(AppFinta(profilo=profilo)).righe()
    for i, posto in enumerate(elenco.GIOCHI):
        if posto.chiave is None:
            assert righe[i][1] == config.SENZA_RECORD


def test_il_trattino_ha_un_glifo_nel_font():
    """Un glifo mancante non fa cadere niente: disegna un rettangolo vuoto."""
    for id_font in config.FONT_IDS:
        font = tema.crea_font_di(id_font, 40)
        assert font.size(config.SENZA_RECORD)[0] > 0
        assert font.render(config.SENZA_RECORD, True, (255, 255, 255)).get_bounding_rect().width > 0


# --- geometria: tutto in una schermata, senza scorrere ------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_dieci_righe_stanno_nello_schermo(size):
    """Il motivo per cui questa pagina esiste: niente scorrimento."""
    schermo = pygame.Rect(0, 0, *size)
    for rect in ScenaRecord(AppFinta(size))._zone(size):
        assert schermo.contains(rect)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_righe_non_si_sovrappongono(size):
    zone = ScenaRecord(AppFinta(size))._zone(size)
    assert len(zone) == config.TOTALE_GIOCHI
    for prima, dopo in zip(zone, zone[1:]):
        assert dopo.top > prima.bottom


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_righe_stanno_sotto_il_pulsante_indietro(size):
    """L'Indietro globale sta in alto a sinistra e la prima riga e' larga: se si
    toccassero, il bambino vedrebbe due cose sovrapposte in cima alla pagina."""
    altezza = size[1]
    fondo_indietro = int(altezza * 0.02) + int(altezza * 0.090)
    assert ScenaRecord(AppFinta(size))._zone(size)[0].top > fondo_indietro


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_titolo_non_finisce_sopra_la_prima_riga(size):
    app = AppFinta(size)
    altezza = size[1]
    fondo_titolo = int(altezza * config.CENTRO_Y_TITOLO_RECORD) + app.font_titolo.get_height() // 2
    assert ScenaRecord(app)._zone(size)[0].top > fondo_titolo


# --- il corpo del carattere ---------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_un_corpo_solo_per_tutte_le_righe(size):
    """Dieci corpi diversi si leggerebbero come dieci cose di importanza diversa."""
    scena = ScenaRecord(AppFinta(size))
    zone = scena._zone(size)
    corpi = {scena._font_riga(rect).get_height() for rect in zone}
    assert len(corpi) == 1


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_riga_piu_lunga_ci_sta_dentro(size):
    """Si parte dalla SCENA e non da widget.font_nel_riquadro: se no si collauda
    quella funzione invece del fatto che la schermata la usi."""
    profilo = _profilo(marmotte={1: 9999})
    scena = ScenaRecord(AppFinta(size, profilo))
    rect = scena._zone(size)[0]
    font = scena._font_riga(rect)
    interno = scena._riquadro_interno(rect)
    for nome, punti in scena.righe():
        larghezza = font.size(nome)[0] + font.size("    ")[0] + font.size(punti)[0]
        assert larghezza <= interno.width
        assert font.get_height() <= interno.height


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_carattere_delle_righe_e_piu_grande_del_piccolo(size):
    """"Le scritte piu' grandi possibile": con dieci righe il tetto e' l'altezza
    della riga, ma non si deve scendere sotto il corpo piccolo dell'app."""
    app = AppFinta(size)
    scena = ScenaRecord(app)
    font = scena._font_riga(scena._zone(size)[0])
    assert font.get_height() > app.font_piccolo.get_height()


# --- voce ---------------------------------------------------------------------
def test_entrando_legge_il_titolo_una_volta_sola():
    app = AppFinta()
    ScenaRecord(app).entra()
    assert app.suoni.annunci == [("record_giochi",)]


def test_lo_slug_del_titolo_esiste_nel_manifesto():
    """E' il test che ha gia' scoperto la palette muta: uno slug scritto a mano
    che non ha una clip non fa cadere niente, cala solo il silenzio."""
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    slug = {riga.split(";")[0] for riga in manifesto.splitlines() if riga}
    assert "record_giochi" in slug


# --- niente da scegliere ------------------------------------------------------
def test_la_pagina_non_ha_focus_ne_scorrimento():
    """Non e' un menu: nessuna riga si seleziona, e non c'e' un offset da far
    scorrere. Si esce col pulsante Indietro globale, col TAB (che non ha
    nient'altro da scorrere e ci porta subito) o con Esc."""
    scena = ScenaRecord(AppFinta())
    assert scena.al_confine() is True
    assert scena.mostra_indietro() is True
    assert not hasattr(scena, "selezione")
    assert not hasattr(scena, "offset")


# --- disegno ------------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_si_disegna_in_tutti_i_font_e_in_tutte_le_palette(size):
    profilo = _profilo(marmotte={1: 40, 6: 120}, orso={2: 77})
    for id_font in config.FONT_IDS:
        tema.applica_font(id_font)
        for palette in tema.PALETTE:
            tema.applica_palette(palette)
            ScenaRecord(AppFinta(size, profilo)).disegna(pygame.Surface(size))
    tema.applica_palette("bianco_nero")
