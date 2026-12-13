"""Test della schermata di fine partita, comune ai dieci minigiochi (Fase 3).

Fino al 10 settembre 2026 otto giochi scrivevano e dicevano "Bravo!" e due
"Ottimo lavoro!". L'educatrice ha chiesto la seconda dappertutto, ed e' anche
quella che le due schermate d'esercizio usavano gia'. Nello stesso giro e' nata
la clip "Nuovo record!", che si accoda al titolo quando il record cade.

Il punto delicato non e' la sostituzione ma il fatto che la logica di fine
partita sia scritta **dieci volte, una per gioco**, esattamente come il confronto
dell'input: `giochi/gioco_base.py` ora tiene la voce (`annuncia_fine`), ma la
scritta la disegna ognuno per conto suo. Qui si verifica che i dieci non possano
divergere di nuovo in silenzio -- e che il titolo, che e' piu' del doppio piu'
largo di "Bravo!", ci stia a schermo.
"""
import os
import re
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from giochi import elenco
from giochi.gioco_base import GiocoBase
from ui import tema

RADICE = Path(__file__).resolve().parent.parent
RISOLUZIONI = [(1920, 1080), (1280, 720)]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    tema.applica_font(config.FONT_IDS[0])
    pygame.quit()
    tema.crea_font.cache_clear()


def _sorgenti() -> list[Path]:
    """Il file di ognuno dei dieci giochi, preso dall'elenco autorevole."""
    moduli = {posto.classe.__module__ for posto in elenco.GIOCHI if posto.esiste}
    percorsi = [RADICE / (nome.replace(".", "/") + ".py") for nome in sorted(moduli)]
    assert len(percorsi) == config.TOTALE_GIOCHI, percorsi
    return percorsi


# --- la voce ------------------------------------------------------------------
class SuoniFinti:
    def __init__(self):
        self.annunci: list[tuple] = []

    def annuncia(self, *slugs, **kwargs):
        self.annunci.append((slugs, kwargs.get("fallback")))


class GiocoFinto(GiocoBase):
    """Il minimo per far girare `annuncia_fine`: e' logica, non una scena."""

    def __init__(self, record_battuto: bool, vite: int | None = None):
        self.app = type("AppFinta", (), {"suoni": SuoniFinti()})()
        self.record_battuto = record_battuto
        if vite is not None:
            self.vite = vite


def test_senza_record_si_sente_solo_ottimo_lavoro():
    g = GiocoFinto(record_battuto=False)
    g.annuncia_fine()
    slugs, fallback = g.app.suoni.annunci[0]
    assert [s for s in slugs if s] == [config.SLUG_FINE_PARTITA]
    assert fallback == "fine"


def test_col_record_battuto_si_accoda_nuovo_record():
    g = GiocoFinto(record_battuto=True)
    g.annuncia_fine()
    slugs, _ = g.app.suoni.annunci[0]
    assert [s for s in slugs if s] == [config.SLUG_FINE_PARTITA, config.SLUG_NUOVO_RECORD]


def test_a_vite_finite_si_sente_e_si_legge_riprovaci():
    """E16: "se si perdono le vite esce comunque ottimo lavoro: meglio riprovaci"."""
    g = GiocoFinto(record_battuto=False, vite=0)
    g.annuncia_fine()
    slugs, _ = g.app.suoni.annunci[0]
    assert [s for s in slugs if s] == [config.SLUG_RIPROVA]
    assert g.titolo_fine() == config.TITOLO_RIPROVA


def test_a_vite_finite_col_record_resta_ottimo_lavoro():
    """Un record e' un successo anche a vite finite (Riccardo, 22 ottobre 2026)."""
    g = GiocoFinto(record_battuto=True, vite=0)
    g.annuncia_fine()
    slugs, _ = g.app.suoni.annunci[0]
    assert [s for s in slugs if s] == [config.SLUG_FINE_PARTITA, config.SLUG_NUOVO_RECORD]
    assert g.titolo_fine() == config.TITOLO_FINE_PARTITA


def test_con_vite_ancora_in_tasca_e_ottimo_lavoro():
    """Chi finisce al traguardo (la luna piena) non ha perso niente. Le marmotte
    erano l'altro caso fino al 30 ottobre 2026, quando i sentieri sono diventati vite."""
    for vite in (None, 2):
        g = GiocoFinto(record_battuto=False, vite=vite)
        assert g.titolo_fine() == config.TITOLO_FINE_PARTITA


def test_non_si_annunciano_mai_piu_di_due_clip():
    """Il canale voce e' monofonico e ne accoda una sola in piu': una terza
    taglierebbe le prime due."""
    for battuto in (False, True):
        for vite in (None, 0):
            g = GiocoFinto(record_battuto=battuto, vite=vite)
            g.annuncia_fine()
            slugs, _ = g.app.suoni.annunci[0]
            assert len(slugs) <= 2


# --- l'attesa prima di uscire (R5) --------------------------------------------
class OrologioFinto:
    def __init__(self):
        self.ora = 100.0

    def __call__(self) -> float:
        return self.ora


def _gioco_finito(monkeypatch):
    orologio = OrologioFinto()
    monkeypatch.setattr(GiocoFinto, "orologio", staticmethod(orologio))
    g = GiocoFinto(record_battuto=False)
    g.uscite = 0
    g.on_fine = lambda risultato=None: setattr(g, "uscite", g.uscite + 1)
    g.fase = "gioca"
    g.fase = "finito"
    return g, orologio


def _tasto():
    return pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a)


def _clic():
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(10, 10))


def test_il_tasto_in_corsa_non_chiude_la_schermata_finale(monkeypatch):
    """Il bambino stava ancora battendo quando la partita e' finita: quel tasto
    non deve portarlo via prima che veda punteggio e record."""
    g, orologio = _gioco_finito(monkeypatch)
    for evento in (_tasto(), _clic()):
        orologio.ora += 0.4
        g.gestisci_evento_fine(evento)
    assert g.uscite == 0


def test_passata_l_attesa_un_tasto_torna_indietro(monkeypatch):
    g, orologio = _gioco_finito(monkeypatch)
    orologio.ora += config.GIOCO_FINE_ATTESA_S
    g.gestisci_evento_fine(_tasto())
    assert g.uscite == 1


def test_passata_l_attesa_anche_un_clic_torna_indietro(monkeypatch):
    g, orologio = _gioco_finito(monkeypatch)
    orologio.ora += config.GIOCO_FINE_ATTESA_S
    g.gestisci_evento_fine(_clic())
    assert g.uscite == 1


def test_l_attesa_conta_dal_momento_in_cui_la_partita_finisce(monkeypatch):
    """Riscrivere "finito" (la luna lo scrive dopo l'ululato) non fa ripartire
    l'attesa, e la partita giocata prima non la consuma."""
    orologio = OrologioFinto()
    monkeypatch.setattr(GiocoFinto, "orologio", staticmethod(orologio))
    g = GiocoFinto(record_battuto=False)
    g.uscite = 0
    g.on_fine = lambda risultato=None: setattr(g, "uscite", g.uscite + 1)
    g.fase = "gioca"
    orologio.ora += 60.0                 # un minuto di partita
    g.fase = "finito"
    g.gestisci_evento_fine(_tasto())
    assert g.uscite == 0, "l'attesa contava dall'inizio della partita"
    orologio.ora += config.GIOCO_FINE_ATTESA_S / 2
    g.fase = "finito"
    orologio.ora += config.GIOCO_FINE_ATTESA_S / 2
    g.gestisci_evento_fine(_tasto())
    assert g.uscite == 1, "riscrivere 'finito' ha fatto ripartire l'attesa"


def test_tutti_i_giochi_escono_dalla_fine_dal_posto_comune():
    """Le tre righe "a partita finita un tasto esce" erano scritte dieci volte:
    ora i dieci chiamano `gestisci_evento_fine`, e nessuno esce da se'."""
    senza, da_se = [], []
    for percorso in _sorgenti():
        testo = percorso.read_text(encoding="utf-8")
        if "self.gestisci_evento_fine(evento)" not in testo:
            senza.append(percorso.name)
        if "self.on_fine()" in testo:
            da_se.append(percorso.name)
    assert senza == [], f"giochi che non usano gestisci_evento_fine: {senza}"
    assert da_se == [], f"giochi che escono dalla fine senza aspettare: {da_se}"


# --- i dieci non possono divergere --------------------------------------------
def test_tutti_i_giochi_annunciano_la_fine_dal_posto_comune():
    """Nessun gioco si scrive la propria voce di fine partita.

    E' la trappola gia' costata cara col confronto dell'input, scritto sette
    volte: qui la riga sta in `GiocoBase` e i dieci la chiamano.
    """
    senza = [p.name for p in _sorgenti() if "self.annuncia_fine()" not in p.read_text(encoding="utf-8")]
    assert senza == [], f"giochi che non chiamano annuncia_fine: {senza}"


def test_nessun_gioco_dice_piu_bravo():
    colpevoli = []
    for percorso in _sorgenti():
        testo = percorso.read_text(encoding="utf-8")
        if re.search(r'"[Bb]ravo', testo) or "'bravo'" in testo:
            colpevoli.append(percorso.name)
    assert colpevoli == [], f'giochi che dicono ancora "Bravo": {colpevoli}'


def test_tutti_i_giochi_scrivono_il_titolo_comune():
    """La scritta viene da `GiocoBase.titolo_fine`, non da dieci scelte sparse.

    E' lo stesso posto da cui la voce prende la clip: una scritta decisa dal
    gioco e una voce decisa dalla base potrebbero dire due cose diverse.
    """
    senza = [p.name for p in _sorgenti()
             if "self.titolo_fine()" not in p.read_text(encoding="utf-8")]
    assert senza == [], f"giochi senza il titolo condiviso: {senza}"


def test_cio_che_si_legge_e_cio_che_si_sente_coincidono():
    """Il titolo a schermo e il testo della clip sono la stessa frase.

    Se un domani la scritta cambiasse senza la clip (o viceversa), il bambino
    leggerebbe una cosa e ne sentirebbe un'altra.
    """
    manifesto = (RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    testi = dict(r.split(";", 1) for r in manifesto.splitlines() if ";" in r)
    assert testi[config.SLUG_FINE_PARTITA] == config.TITOLO_FINE_PARTITA
    assert testi[config.SLUG_NUOVO_RECORD] == "Nuovo record!"
    assert testi[config.SLUG_RIPROVA] == config.TITOLO_RIPROVA


# --- ci sta a schermo ---------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
@pytest.mark.parametrize("id_font", config.FONT_IDS)
def test_il_titolo_di_fine_partita_sta_nello_schermo(size, id_font):
    """"Ottimo lavoro!" e' piu' del doppio piu' largo di "Bravo!" (738 px contro
    342 a 1080p): va misurato, non dedotto, e con tutt'e due i font scegliibili.

    Il titolo e' centrato e non ha un riquadro attorno, quindi il margine da
    pretendere e' quello dello schermo. La riga sotto, "Nuovo record!", e' larga
    quasi uguale e sta nello stesso controllo.
    """
    tema.applica_font(id_font)
    font = tema.crea_font(tema.px_da_frazione(size[1], config.FRAZIONE_FONT_TITOLO))
    for testo in (config.TITOLO_FINE_PARTITA, config.TITOLO_RIPROVA, "Luna piena!"):
        larghezza = font.size(testo)[0]
        assert larghezza <= size[0] * 0.9, f"{id_font} {size}: '{testo}' e' {larghezza} px"
