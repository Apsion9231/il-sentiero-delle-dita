"""Test dell'impostazione "Schermo" (schermo intero / finestra) e della sua scena.

Nasce da una richiesta dell'educatrice: l'app si apriva a schermo intero
esclusivo e non c'era modo di mandarla giu' un momento. Ora puo' aprirsi come
finestra di Windows gia' massimizzata.

Le cose che si romperebbero IN SILENZIO, e che quindi si verificano qui:

  - il DEFAULT che scivola: se un'installazione gia' sul disco dell'educatrice
    si ritrovasse in finestra senza che nessuno l'abbia chiesto, il difetto si
    vedrebbe solo alla prossima apertura sul suo computer;
  - la scelta che NON si applica subito: il primo giro rimandava alla prossima
    apertura e Riccardo l'ha bocciata (11 settembre 2026), perche' scegliere
    "Finestra" e non veder succedere niente sembra un guasto;
  - uno SLUG chiesto e mai generato, il difetto che aveva gia' lasciato muta la
    palette monocromatica;
  - una campitura del ricalco senza ruolo: tiene il colore del disegno, e nella
    monocromatica diventa una macchia colorata in una schermata senza colori.
"""
import os
import re

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import impostazioni
from ui import grafica, tema
from ui.scena_impostazioni import _FOGLIO_SCHERMO, _RITAGLI_SCHERMO, _RUOLI_SCHERMO
from ui.scena_schermo import _VOCI, ScenaSchermo

RISOLUZIONI = [(1920, 1080), (1280, 720)]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    tema.applica_palette("bianco_nero")
    pygame.quit()
    tema.svuota_cache_font()  # vedi la nota in archivio/test_scena_crediti.py


class SuoniFinti:
    def __init__(self):
        self.annunci: list[tuple[str, ...]] = []
        self.eventi: list[str] = []

    def riproduci(self, evento, **kw):
        self.eventi.append(evento)

    def annuncia(self, *slug, **kw):
        self.annunci.append(tuple(slug))


class AppFinta:
    def __init__(self, schermo_intero=True, altezza=1080):
        self.suoni = SuoniFinti()
        self.impostazioni = impostazioni.Impostazioni(schermo_intero=schermo_intero)
        # I corpi si ricavano dall'altezza con le frazioni VERE di config: un
        # corpo fisso a tutte e due le risoluzioni farebbe misurare al test un
        # font che l'app non usa mai, ed e' il modo di collaudare il nulla.
        self.font_titolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_PICCOLO))
        self.scelte: list[bool] = []
        self.pop_fatti = 0

    def imposta_schermo(self, intero):
        self.scelte.append(intero)
        self.impostazioni.schermo_intero = intero

    def pop(self):
        self.pop_fatti += 1


# --- il dato e la sua persistenza ---------------------------------------------
def test_il_default_e_la_finestra():
    """Chi apre l'app per la prima volta la trova in finestra (12 settembre 2026).

    Fino a quel giorno il default era lo schermo intero, "perche' la modalita' di
    sempre non deve cambiare da sola a nessuno". L'ha girato Riccardo: la finestra
    e' quello che serve all'educatrice sul suo computer, e sceglierla non deve
    essere il primo lavoro di chi installa. Le due voci in Impostazioni -> Schermo
    restano tutte e due, quindi lo schermo intero e' sempre a un clic.
    """
    assert impostazioni.SCHERMO_INTERO_DEFAULT is False
    assert impostazioni.Impostazioni().schermo_intero is False


def test_un_file_vecchio_senza_la_chiave_passa_alla_finestra():
    """Nessun bump di VERSIONE_SCHEMA: nel file gia' sul disco dell'educatrice la
    chiave manca e prende il default, come fecero record_giochi, la tastiera e la
    voce. Col default girato questo vuol dire che anche quell'installazione si
    apre in finestra, e non solo quelle nuove: e' deciso, non un effetto
    collaterale (Riccardo, 12 settembre 2026). Chi aveva scelto davvero la
    modalita' ha la chiave nel file, e quella scelta non la tocca nessuno -- lo
    fissa `test_una_scelta_gia_fatta_non_viene_toccata_dal_default`.
    """
    vecchio = {"versione_schema": 1, "palette": "bianco_nero", "font": "arial"}
    assert impostazioni.Impostazioni.da_dict(vecchio).schermo_intero is False


def test_una_scelta_gia_fatta_non_viene_toccata_dal_default():
    """Il default vale per chi non ha scelto. Chi ha aperto Impostazioni ->
    Schermo ha la chiave scritta nel file, e li' comanda lei nei due versi.
    """
    scelto = {"versione_schema": 1, "palette": "bianco_nero", "schermo_intero": True}
    assert impostazioni.Impostazioni.da_dict(scelto).schermo_intero is True


def test_la_scelta_si_salva_e_si_rilegge(tmp_path):
    i = impostazioni.Impostazioni(schermo_intero=False)
    impostazioni.salva(i, cartella=tmp_path)
    assert impostazioni.carica(cartella=tmp_path).schermo_intero is False


def test_la_chiave_finisce_davvero_nel_file(tmp_path):
    """Se `a_dict` se la dimenticasse, il salvataggio andrebbe a buon fine e la
    scelta sparirebbe alla riapertura -- cioe' proprio quando dovrebbe servire.
    """
    impostazioni.salva(impostazioni.Impostazioni(schermo_intero=False), cartella=tmp_path)
    scritto = (tmp_path / "impostazioni.json").read_text(encoding="utf-8")
    assert '"schermo_intero": false' in scritto


# --- selezione ----------------------------------------------------------------
def test_la_scena_parte_dalla_scelta_salvata():
    assert ScenaSchermo(AppFinta(schermo_intero=True)).selezione == 0
    assert ScenaSchermo(AppFinta(schermo_intero=False)).selezione == 1


def test_invio_salva_ed_esce():
    app = AppFinta(schermo_intero=True)
    scena = ScenaSchermo(app)
    scena.selezione = 1
    scena.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert app.scelte == [False]
    assert app.pop_fatti == 1


def test_spostare_il_focus_non_cambia_niente():
    """Niente anteprima dal vivo, come nelle Tastiere: la modalita' cambia
    all'Invio, non passandoci sopra col focus. Applicarla al focus vorrebbe dire
    rifare il set_mode a ogni freccia."""
    app = AppFinta()
    scena = ScenaSchermo(app)
    for _ in range(3):
        scena.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
    assert app.scelte == []


def test_le_frecce_girano_su_due_righe():
    scena = ScenaSchermo(AppFinta())
    giu = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)
    scena.gestisci_evento(giu)
    assert scena.selezione == 1
    scena.gestisci_evento(giu)
    assert scena.selezione == 0, "la selezione non e' tornata in cima"


# --- la voce ------------------------------------------------------------------
def test_ogni_riga_annuncia_la_propria_clip():
    scena = ScenaSchermo(AppFinta())
    assert [scena._etichetta_vocale(i) for i in range(len(_VOCI))] == [
        "schermo_intero", "finestra"]


def test_ogni_slug_della_schermata_esiste_nel_manifesto():
    """Uno slug chiesto e mai generato lascia la riga muta, ed e' il difetto che
    aveva gia' colpito la palette monocromatica."""
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    slug = {riga.split(";")[0] for riga in manifesto.splitlines() if riga}
    attesi = {v[2] for v in _VOCI} | {"schermo"}  # + la tessera dell'hub
    assert attesi - slug == set()


def test_la_schermata_non_ha_voci_oltre_alle_due_opzioni():
    """Il giro delle frecce non deve avere tappe che non scelgono niente."""
    scena = ScenaSchermo(AppFinta())
    assert len(scena._zone((1920, 1080))) == len(_VOCI) == 2


def test_non_c_e_piu_nessun_avviso_di_riavvio():
    """La modalita' si applica SUBITO (11 settembre 2026): una riga che dice il
    contrario sarebbe peggio di nessuna riga. Il primo giro ne portava una,
    "Si applica alla prossima apertura", tolta insieme alla rinuncia.
    """
    from ui import scena_schermo

    sorgente = (config.RADICE / "ui" / "scena_schermo.py").read_text(encoding="utf-8")
    corpo = sorgente.split('"""', 2)[2]  # via il docstring, che la RACCONTA
    assert "prossima apertura" not in corpo
    assert not hasattr(scena_schermo, "_AVVISO")


# --- il layout ----------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_righe_non_si_toccano_e_stanno_nello_schermo(size):
    zone = ScenaSchermo(AppFinta(altezza=size[1]))._zone(size)
    assert len(zone) == len(_VOCI)
    for rect, _ in zone:
        assert rect.top > 0 and rect.bottom < size[1]
        assert rect.left > 0 and rect.right < size[0]
    (a, _), (b, _) = zone
    assert a.bottom < b.top, "le due righe si sovrappongono"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_ogni_etichetta_sta_dentro_la_sua_riga(size):
    """Si chiede alla SCENA il font che userebbe davvero: misurarlo qui con una
    propria chiamata a `font_nel_riquadro` collauderebbe quella funzione, non il
    fatto che la schermata la usi.

    Per la stessa ragione lo spazio interno lo chiede a `interno_riga` invece di
    ricopiarne le due frazioni: un test che rifa' il conto della scena non si
    accorge del giorno in cui la scena cambia conto.
    """
    from ui import widget

    scena = ScenaSchermo(AppFinta(altezza=size[1]))
    for rect, i in scena._zone(size):
        testo = _VOCI[i][1]
        interno = scena.interno_riga(rect)
        larghezza, altezza = widget.font_nel_riquadro(interno, testo).size(testo)
        assert larghezza <= interno.width, f"{testo} sfora di {larghezza - interno.width}px"
        assert altezza <= interno.height


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_schermata_si_disegna(size):
    ScenaSchermo(AppFinta(altezza=size[1])).disegna(pygame.Surface(size))


# --- il monitor disegnato (assets/grafica/schermo.svg) ------------------------
def _fill_dichiarati() -> set[str]:
    testo = (config.CARTELLA_GRAFICA / "schermo.svg").read_text(encoding="utf-8")
    return {m.lower() for m in re.findall(r"fill:(#[0-9a-fA-F]{6})", testo)}


def test_nessuna_campitura_del_monitor_resta_fuori_dai_ruoli():
    """Una campitura senza ruolo tiene il colore del ricalco, e nella
    monocromatica diventa una macchia colorata in una schermata che di colori non
    ne ha. Si guardano i `fill` DICHIARATI NEL FILE, non i pixel del raster.
    """
    assert _fill_dichiarati() == set(_RUOLI_SCHERMO), (
        f"nel file: {sorted(_fill_dichiarati())}, mappati: {sorted(_RUOLI_SCHERMO)}"
    )


def test_ogni_ruolo_del_monitor_esiste_nella_palette_delle_illustrazioni():
    for ruolo in set(_RUOLI_SCHERMO.values()):
        assert ruolo in tema.PALETTE_ILLUSTRAZIONE


def _monitor_grezzo() -> pygame.Surface:
    """Il pezzo ricolorato com'esce dal ricalco, PRIMA di scalarlo: `smoothscale`
    ci mescola sopra pixel di frangia che non c'entrano con la mappa dei ruoli."""
    return grafica.foglio(
        "schermo.svg", _RUOLI_SCHERMO, tema.palette_illustrazione(),
        _RITAGLI_SCHERMO, _FOGLIO_SCHERMO,
        chiave_palette=tema.chiave_illustrazione(),
    )["schermo"]


def test_i_grigi_della_scocca_restano_distinti_nelle_palette_a_colori():
    """Sono quattro e non uno perche' il foglio a contatto li mostra su elementi
    diversi (scocca, lumeggiatura, bordo scuro, ombra a terra): su un ruolo solo
    il monitor diventerebbe una macchia."""
    P = tema.PALETTE_ILLUSTRAZIONE
    grigi = [P["schermo_scocca_chiara"], P["schermo_ombra"],
             P["schermo_scocca"], P["schermo_scocca_scura"]]
    for a, b in zip(grigi, grigi[1:]):
        assert sum(abs(a[i] - b[i]) for i in range(3)) > 60, (a, b)


def test_il_monitor_non_riusa_i_grigi_della_tastiera():
    """Due tessere dello stesso hub: se condividessero i ruoli, ritoccare il
    grigio di una sposterebbe l'altra, e le due illustrazioni diventerebbero
    indistinguibili."""
    P = tema.PALETTE_ILLUSTRAZIONE
    monitor = {"schermo_scocca", "schermo_scocca_chiara",
               "schermo_scocca_scura", "schermo_ombra"}
    tastiera = {"tastiera_corpo", "tastiera_tasto", "tastiera_tasto_scuro"}
    assert monitor & tastiera == set()
    assert {P[r] for r in monitor} & {P[r] for r in tastiera} == set()


def test_in_monocromatica_il_monitor_perde_ogni_colore():
    """Nella palette per chi il colore non lo distingue, il colore non deve
    portare informazione. Ogni pixel dev'essere una MISCELA fra primario e
    sfondo: le campiture sfumano l'una nell'altra e le vie di mezzo sono
    legittime, un residuo di ricalco no.
    """
    tema.applica_palette("giallo_nero")
    try:
        img = _monitor_grezzo()
        pri, sfo = tema.COLORE_PRIMARIO, tema.COLORE_SFONDO
        canale = max(range(3), key=lambda i: abs(pri[i] - sfo[i]))
        campo = pri[canale] - sfo[canale]
        fuori = []
        for x in range(0, img.get_width(), 3):
            for y in range(0, img.get_height(), 3):
                pixel = img.get_at((x, y))
                if pixel[3] < 200:
                    continue
                t = (pixel[canale] - sfo[canale]) / campo
                atteso = [sfo[i] + t * (pri[i] - sfo[i]) for i in range(3)]
                if max(abs(pixel[i] - atteso[i]) for i in range(3)) > 12:
                    fuori.append(((x, y), tuple(pixel[:3])))
        assert fuori == [], f"tinte sfuggite alla monocromatica: {fuori[:6]}"
    finally:
        tema.applica_palette("bianco_nero")


def test_la_faccia_dello_schermo_resta_staccata_dalla_scocca():
    """Il rischio vero della monocromatica su questo soggetto: `tratto` va sul
    colore di SFONDO, quindi se il contorno non tracciasse la cornice il monitor
    diventerebbe un rettangolo pieno -- com'e' successo alla ruota dei colori,
    che senza linee divisorie diventa un disco col morso.

    Si contano le macchie di sfondo DENTRO il disegno: sono il contorno della
    cornice e del piede, e devono essercene, non zero.
    """
    tema.applica_palette("giallo_nero")
    try:
        img = _monitor_grezzo()
        solchi = pygame.mask.from_threshold(img, tema.COLORE_SFONDO, (24, 24, 24, 255))
        assert len(solchi.get_bounding_rects()) >= 2, "il monitor e' una macchia sola"
    finally:
        tema.applica_palette("bianco_nero")
