"""Test del gioco "Marmotte in montagna" (primo minigioco).

Il file nasce il 29 agosto 2026, e nasce da un difetto: fino a quel giorno le
marmotte erano l'UNICO dei cinque giochi senza test, e infatti l'unico in cui il
confronto dell'input era sbagliato. Dalla lezione 7 il pool contiene lettere
maiuscole vere e il gioco le rifiutava tutte -- ne' la minuscola ne' MAIUSC
andavano bene -- perche' `_colpisci` abbassava il caso solo sul tasto digitato.

Il cuore di questo file e' quindi il bersaglio maiuscolo. Il resto (pool, punti,
obiettivo) c'e' perche' un gioco senza rete e' come si e' arrivati fin qui.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core.impostazioni import Impostazioni
from core.lezioni import carica_lezioni
from giochi.gioco_base import disegna_pronti
from giochi.marmotte import MarmotteMontagna, _Marmotta
from ui import tema, widget

SCHERMO = (1280, 720)

# La prima lezione che porta le maiuscole nel pool: alla 8 si attiva il MAIUSC
# destro, quindi entrano le maiuscole della mano sinistra. E' da qui in su che
# il difetto si manifestava.
PRIMA_LEZIONE_MAIUSCOLE = 8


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

    def annuncia(self, *slugs: str, fallback: str | None = None) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str) -> None:
        self.eventi.append(evento)


class AppFinta:
    def __init__(self, profilo=None, size=SCHERMO):
        self.lezioni = carica_lezioni()
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(size)
        self.impostazioni = Impostazioni()
        self.profilo_attivo = profilo
        self.salvataggi = 0
        altezza = size[1]
        self.font_titolo = tema.crea_font(tema.px_da_frazione(altezza, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(altezza, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_PICCOLO))

    def salva_profilo_attivo(self) -> None:
        self.salvataggi += 1


def gioco(numero: int = 2, profilo=None, size=SCHERMO) -> MarmotteMontagna:
    """Un gioco gia' AVVIATO: quasi tutti i test collaudano la partita, non la
    schermata "pronti" che la precede (che ha i suoi test piu' sotto)."""
    g = MarmotteMontagna(AppFinta(profilo, size), numero)
    g.fase = "gioca"
    return g


def _marmotta(g: MarmotteMontagna, carattere: str, buca: int = 0) -> _Marmotta:
    g.marmotta = _Marmotta(buca, carattere)
    return g.marmotta


# --- pool di lettere ----------------------------------------------------------
def test_il_pool_viene_dalla_lezione_e_non_e_mai_vuoto():
    g = gioco(1)
    assert g.pool
    assert set(g.pool) <= g.app.lezioni.caratteri_fino_a(1)


def test_la_marmotta_generata_porta_una_lettera_del_pool_e_si_sente():
    g = gioco()
    g._genera()
    assert g.marmotta is not None
    assert g.marmotta.carattere in g.pool
    assert g.app.suoni.annunci  # la lettera viene letta a voce


def test_dalla_lezione_otto_il_pool_contiene_maiuscole():
    """Se un giorno smettesse di essere vero, i due test qui sotto non
    proverebbero piu' niente pur continuando a passare."""
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    assert any(c.isupper() for c in g.pool)


# --- il difetto del 29 agosto 2026: bersaglio maiuscolo -----------------------
def test_una_marmotta_maiuscola_si_prende_col_maiusc():
    """Il difetto stava qui: prima del 29 agosto 2026 questo NON funzionava, e
    non funzionava nemmeno con la minuscola. Ne' l'una ne' l'altra."""
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _marmotta(g, "A")
    g._colpisci("A")  # il bambino ha premuto MAIUSC+a
    assert g.presi == 1
    assert g.punteggio > 0
    assert g.marmotta is None
    assert "gioco_sbagliato" not in g.app.suoni.eventi


def test_una_marmotta_maiuscola_NON_si_prende_con_la_minuscola():
    """La maiuscola e' un tasto che si preme col MAIUSC, come "!" si fa con
    MAIUSC+1: premere "1" al posto di "!" e' un errore, e premere "a" al posto
    di "A" lo e' per la stessa ragione (richiesta di Riccardo)."""
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    m = _marmotta(g, "A")
    g._colpisci("a")
    assert g.presi == 0
    assert g.marmotta is m
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_una_marmotta_minuscola_NON_si_prende_col_maiusc():
    """L'altro verso: la maiuscola premuta a sproposito e' un errore come un
    altro, se no il MAIUSC diventa un tasto che non sbaglia mai."""
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _marmotta(g, "a")
    g._colpisci("A")
    assert g.presi == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_ogni_lettera_del_pool_e_prendibile_a_ogni_lezione():
    """Il test che avrebbe fatto cadere il difetto. Alla lezione 8 quaranta
    bersagli su cento erano impossibili, e il gioco non se ne accorgeva."""
    for numero in carica_lezioni().numeri:
        g = gioco(numero)
        for carattere in g.pool:
            _marmotta(g, carattere)
            prima = g.presi
            g._colpisci(carattere)
            assert g.presi == prima + 1, (
                f"lezione {numero}: la marmotta {carattere!r} non si prende "
                f"nemmeno digitando esattamente il suo carattere"
            )


# --- la lettera sbagliata resta sbagliata -------------------------------------
def test_la_lettera_sbagliata_non_prende_la_marmotta():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    m = _marmotta(g, "A")
    g._colpisci("s")
    assert g.presi == 0
    assert g.marmotta is m  # resta in gioco: c'e' ancora tempo
    assert m.delusione == config.GIOCO_DELUSIONE_S
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_senza_marmotta_in_scena_digitare_e_un_errore():
    g = gioco()
    g.marmotta = None
    g._colpisci("a")
    assert g.presi == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi


# --- la fase "pronti" (29 agosto 2026) -----------------------------------------
# La schermata di gioco compare gia' ferma, col pannello delle istruzioni sopra:
# il bambino ha modo di mettere le mani sulla tastiera prima che la partita
# cominci davvero. Stessa ricetta di "Lo zaino di Silvia".
def test_il_gioco_nasce_in_pausa_e_non_genera_marmotte():
    g = MarmotteMontagna(AppFinta(), 2)
    assert g.fase == "pronti"
    for _ in range(600):
        g.aggiorna(1 / 60)
    assert g.marmotta is None, "la schermata resta ferma finche' non si preme la barra"


def test_entrare_annuncia_le_istruzioni_a_voce():
    g = MarmotteMontagna(AppFinta(), 2)
    g.entra()
    assert (config.GIOCO_SLUG_PRONTI,) in g.app.suoni.annunci


def test_la_barra_spazio_avvia_la_partita():
    g = MarmotteMontagna(AppFinta(), 2)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"


def test_un_tasto_normale_durante_pronti_non_conta_come_errore():
    """Il bambino puo' prepararsi sulla tastiera senza sentirsi dire che sbaglia."""
    g = MarmotteMontagna(AppFinta(), 2)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    assert g.fase == "pronti"
    assert g.app.suoni.eventi == []


def test_la_barra_spazio_non_suona_come_un_errore():
    """Bug segnalato da Riccardo: pygame manda anche un TEXTINPUT(" ") dietro al
    KEYDOWN della barra spaziatrice. Senza lo scarto in gestisci_evento, lo
    spazio che fa partire la partita veniva letto come una lettera sbagliata."""
    g = MarmotteMontagna(AppFinta(), 2)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert g.fase == "gioca"
    assert g.app.suoni.eventi == []


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1024, 768)])
def test_il_pannello_pronti_sta_dentro_al_campo(size):
    g = gioco(size=size)
    g.fase = "pronti"
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    campo = g._campo(size)
    pannello = disegna_pronti(schermo, campo, config.GIOCO_ISTRUZIONI_PRONTI)
    assert campo.contains(pannello)


def test_il_campo_e_cresciuto_liberando_lo_spazio_del_sottotitolo():
    """Il sottotitolo nell'intestazione non c'e' piu': quello spazio va al campo."""
    campo = widget.riquadro(config.GIOCO_FRAZIONE_CAMPO, SCHERMO)
    assert campo.top < int(SCHERMO[1] * 0.13), "il campo doveva salire di piu'"


def test_le_istruzioni_pronti_hanno_la_loro_clip_nel_manifesto():
    """La clip esiste solo se slug e testo stanno nel manifesto: e' da li' che
    genera_voci.ps1 la sintetizza. Il testo si confronta per intero, non solo lo
    slug (stesso collaudo di test_silvia.py)."""
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(
        encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    atteso = config.GIOCO_ISTRUZIONI_PRONTI.replace("\n", " ")
    assert righe[config.GIOCO_SLUG_PRONTI] == atteso


# --- lo sfondo senza montagne (E20, 30 ottobre 2026) ----------------------------
def _ruolo_vicino(colore) -> str:
    """Il ruolo della palette del gioco piu' vicino a un pixel: `smoothscale`
    mescola i bordi, quindi si confronta col piu' vicino, non con l'uguale."""
    P = tema.PALETTE_GIOCO
    return min(P, key=lambda r: sum((a - b) ** 2 for a, b in zip(P[r][:3], colore[:3])))


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1024, 768)])
def test_dove_c_erano_le_montagne_c_e_il_cielo(size):
    """L'educatrice: "meglio togliere le montagne per creare piu' contrasto".
    I punti scelti stavano tutti DENTRO la catena di monti (verde e neve): ora
    devono essere cielo. Senza marmotta in scena, cosi' niente copre il fondo."""
    g = gioco(size=size)
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    campo = g._campo(size)
    terra = g._linea_terra(campo)
    for fx, fy in ((0.30, 0.12), (0.45, 0.25), (0.50, 0.08), (0.75, 0.12)):
        punto = (campo.left + int(campo.width * fx), terra - int(campo.height * fy))
        assert _ruolo_vicino(schermo.get_at(punto)) == "cielo", punto


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1024, 768)])
def test_un_abete_sta_sopra_la_terza_buca(size):
    """Al posto delle montagne Riccardo ha chiesto un albero "piu' o meno in
    corrispondenza della terza buca partendo da sinistra"."""
    g = gioco(size=size)
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    campo = g._campo(size)
    x_buca = g._buche(size)[2][0]
    punto = (x_buca, g._linea_terra(campo) - int(campo.height * 0.06))
    assert _ruolo_vicino(schermo.get_at(punto)) == "monte_scuro"


# --- le vite (E19 del piano di ottobre, D7, 30 ottobre 2026) --------------------
# Fino a qui la partita erano 3 sentieri da 15 lettere e non si perdeva mai niente.
# Ora ci sono le vite, come negli altri nove giochi.
def test_la_partita_comincia_con_tutte_le_vite():
    assert gioco().vite == config.GIOCO_VITE == 5


def test_la_lettera_sbagliata_toglie_una_vita_e_la_marmotta_resta():
    g = gioco()
    m = _marmotta(g, "a")
    g._colpisci("s")
    assert g.vite == config.GIOCO_VITE - 1
    assert g.marmotta is m


def test_con_l_interruttore_spento_la_lettera_sbagliata_non_toglie_vite(monkeypatch):
    monkeypatch.setattr(config, "GIOCO_VITA_SU_ERRORE", False)
    g = gioco()
    _marmotta(g, "a")
    g._colpisci("s")
    assert g.vite == config.GIOCO_VITE


def test_un_tasto_senza_marmotta_in_scena_non_toglie_vite():
    g = gioco()
    g.marmotta = None
    g._colpisci("a")
    assert g.vite == config.GIOCO_VITE


def test_la_lettera_giusta_non_toglie_vite():
    g = gioco()
    _marmotta(g, "a")
    g._colpisci("a")
    assert g.vite == config.GIOCO_VITE and g.presi == 1


def test_la_marmotta_che_torna_nella_buca_toglie_una_vita_e_si_sente():
    g = gioco()
    m = _marmotta(g, "a")
    m.t = config.GIOCO_VELOCITA[g._nome_velocita()]["tempo_visibile_s"]
    g.aggiorna(0.0)
    assert g.marmotta is None
    assert g.vite == config.GIOCO_VITE - 1
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_a_vite_finite_la_partita_finisce_con_riprovaci():
    g = gioco()
    for _ in range(config.GIOCO_VITE):
        _marmotta(g, "a")
        g._colpisci("s")
    assert g.vite == 0 and g.fase == "finito"
    assert g.marmotta is None
    assert g.titolo_fine() == config.TITOLO_RIPROVA


def test_la_partita_non_finisce_piu_alla_quarantacinquesima_marmotta():
    """Il tetto dei tre sentieri non c'e' piu': chi gioca bene va avanti."""
    g = gioco()
    for _ in range(60):
        _marmotta(g, "a")
        g._colpisci("a")
    assert g.fase == "gioca" and g.presi == 60


def test_le_vite_non_si_ricaricano():
    g = gioco()
    _marmotta(g, "a")
    g._colpisci("s")
    for _ in range(20):
        _marmotta(g, "a")
        g._colpisci("a")
    assert g.vite == config.GIOCO_VITE - 1


def test_la_barra_mostra_vite_piene_e_vuote_con_forme_diverse():
    """Vita persa = cerchio vuoto, vita in tasca = marmotta piena: si distinguono
    per FORMA, non solo per colore. Si guarda il centro della sagoma: nella
    marmotta e' pelo, nel cerchio vuoto e' il fondo della barra."""
    size = (1280, 720)
    g = gioco(size=size)
    g.vite = 3
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    barra = g._barra_vite(size)
    icona = g._scena["vita"]
    passo = int(icona.get_width() * 1.35)
    x0 = barra.left + int(size[0] * 0.085)
    P = tema.PALETTE_GIOCO
    centri = [(x0 + i * passo + icona.get_width() // 2, barra.centery)
              for i in range(config.GIOCO_VITE)]
    fondo = tuple(P["barra"])[:3]
    piene = [tuple(schermo.get_at(c))[:3] for c in centri[:3]]
    vuote = [tuple(schermo.get_at(c))[:3] for c in centri[3:]]
    assert all(c != fondo for c in piene), piene
    assert all(c == fondo for c in vuote), vuote


@pytest.mark.parametrize("id_font", config.FONT_IDS)
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1024, 768)])
def test_il_conto_delle_vite_sta_dentro_la_barra(size, id_font):
    """Il conto si misura nello spazio che resta fra le sagome e il bordo destro
    della barra: a 4:3 la barra e' piu' corta, e Luciole e DejaVu Sans sono piu'
    larghi di Liberation. Stessa guardia di `tests/test_lupo.py`."""
    tema.applica_font(id_font)
    try:
        g = gioco(size=size)
        g._prepara_asset(size)
        barra = g._barra_vite(size)
        dentro = barra.inflate(-2 * max(3, int(size[1] * 0.005)), 0)
        testo, font, sinistra, _ = g.conto_vite(size)
        assert sinistra + font.size(testo)[0] <= dentro.right, testo
        larga = font.size("VITE")[0]
        assert barra.left + int(size[0] * 0.045) - larga // 2 >= dentro.left
    finally:
        tema.applica_font(config.FONT_IDS[0])
