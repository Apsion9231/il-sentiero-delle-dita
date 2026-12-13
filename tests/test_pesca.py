"""Test del gioco "Il salto del salmone" (sesto minigioco, 31 agosto 2026).

Cosa si collauda qui: le cose che NON farebbero cadere niente da sole.

- **Il confronto dell'input**: e' scritto una volta per gioco, e niente tiene
  allineati i sei. E' cosi' che le marmotte hanno potuto divergere in silenzio
  (abbassavano il caso solo su un lato, e dalla lezione 7 in poi un terzo dei
  bersagli era impossibile da prendere). Qui il confronto e' ESATTO, maiuscola
  compresa, come negli altri cinque.
- **Il bersaglio sta FERMO** finche' la lettera e' leggibile: e' la correzione
  che ha fatto rifare il gioco dell'aquila, ed e' anche la richiesta di Riccardo
  parola per parola ("la lettera rimane fissa finche' il salmone non torna
  sott'acqua").
- **Il layout**: i quattro punti cadono in acqua, il cartellino resta dentro il
  campo e non finisce addosso all'orso, e le tre pose dell'orso stanno dentro il
  campo e non sobbalzano quando si scambiano. Nessuna di queste cose fa cadere
  niente: si vedrebbero solo aprendo l'app.
- **La palette e le schegge del ricalco**: il difetto del 29 agosto 2026, quello
  che non si vede finche' non si guarda ingrandito.
- **Lo spruzzo e il galleggiante**, che sono due misure e non due impressioni:
  lo spruzzo deve essere piu' largo del salmone sulla riga del taglio (se no il
  taglio della sagoma torna a vedersi) e del galleggiante non si deve disegnare
  niente sotto il pelo dell'acqua, ma tutte e due le sue fasce sopra.
- **Che la scena non abbia piu' nessun movimento continuo**: la schiuma che
  scorreva e' stata tolta il 31 agosto 2026, e un'animazione di fondo rimessa
  per sbaglio non farebbe cadere nient'altro.
"""
import os
import re

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import profili
from core.impostazioni import Impostazioni
from core.lezioni import carica_lezioni
from giochi import pesca
from giochi.pesca import PescaOrso
from ui import tema

SCHERMO = (1280, 720)
RISOLUZIONI = [(1920, 1080), (1280, 720)]
# I `fill` dichiarati dentro un SVG di Inkscape: servono al test che
# controlla che nessuna tinta sia rimasta senza ruolo.
_FILL = re.compile(r'fill[:=]"?\s*(#[0-9a-fA-F]{6})')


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


def gioco(numero: int = 4, profilo=None, size=SCHERMO) -> PescaOrso:
    """Un gioco gia' AVVIATO: quasi tutti i test collaudano la partita, non la
    schermata "pronti" che la precede."""
    g = PescaOrso(AppFinta(profilo, size), numero)
    g.fase = "gioca"
    return g


def _salmone(g: PescaOrso, carattere: str = "a", punto: int = 0) -> None:
    """Fa uscire a mano un salmone, gia' fermo e con la lettera leggibile."""
    g.punto = punto
    g.carattere = carattere
    g.fase_pesce = "fuori"
    g.eta_pesce = 0.0


def _reso(g: PescaOrso, size=SCHERMO) -> pygame.Surface:
    superficie = pygame.Surface(size)
    g.disegna(superficie)
    return superficie


# --- il confronto dell'input --------------------------------------------------
def test_la_lettera_giusta_e_una_presa():
    g = gioco()
    _salmone(g, "s", 2)
    g._digita("s")
    assert g.prese == 1
    assert g.vite == config.PESCA_VITE
    assert "gioco_preso" in g.app.suoni.eventi


def test_la_lettera_sbagliata_costa_una_vita():
    g = gioco()
    _salmone(g, "s", 2)
    g._digita("d")
    assert g.prese == 0
    assert g.vite == config.PESCA_VITE - 1
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_la_lettera_sbagliata_non_manda_giu_il_salmone():
    """Il bersaglio e' fermo e non ha nulla da cui fuggire: si puo' riprovare,
    come nel lupo e nell'aquila. Se sparisse, un errore chiuderebbe il turno."""
    g = gioco()
    _salmone(g, "s", 2)
    g._digita("d")
    assert g.fase_pesce == "fuori"
    assert g.punto == 2
    assert g.carattere == "s"
    g._digita("s")
    assert g.prese == 1


@pytest.mark.parametrize("bersaglio,premuto", [("A", "a"), ("a", "A")])
def test_il_confronto_e_esatto_maiuscola_compresa(bersaglio, premuto):
    """Decisione di Riccardo del 29 agosto 2026, valida per tutti i giochi: una
    lettera maiuscola e' un TASTO che si preme col MAIUSC, non la stessa lettera
    scritta in un altro modo. Vale nei due versi. E' la trappola che aveva fatto
    divergere le marmotte in silenzio, ed e' scritta una volta per gioco."""
    g = gioco()
    _salmone(g, bersaglio, 1)
    g._digita(premuto)
    assert g.prese == 0
    assert g.vite == config.PESCA_VITE - 1


def test_mentre_il_salmone_salta_i_tasti_non_contano():
    """Durante il salto e il tuffo non c'e' niente da prendere: un tasto premuto
    li' non deve ne' assegnare punti ne' togliere vite."""
    for fase in ("salta", "tuffa"):
        g = gioco()
        _salmone(g, "a", 0)
        g.fase_pesce = fase
        g._digita("a")
        g._digita("z")
        assert (g.prese, g.vite) == (0, config.PESCA_VITE)


def test_la_barra_spazio_non_e_una_lettera_sbagliata():
    """Arriva anche come TEXTINPUT: senza lo scarto costerebbe una vita."""
    g = gioco()
    _salmone(g, "a", 0)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert g.vite == config.PESCA_VITE


# --- il tempo e la fine della partita -----------------------------------------
def test_lo_scaduto_manda_giu_il_salmone_e_costa_una_vita():
    g = gioco()
    _salmone(g, "a", 0)
    g.aggiorna(g._preset()["tempo_visibile_s"] + 0.01)
    assert g.carattere is None
    assert g.fase_pesce in ("tuffa", "sotto")
    assert g.vite == config.PESCA_VITE - 1


def test_il_tempo_scorre_solo_quando_la_lettera_e_leggibile():
    """Il timer e' invisibile, quindi l'unica cosa che lo rende onesto e' che
    parta quando la lettera compare: se contasse anche durante il salto, il
    bambino avrebbe meno tempo di quello dichiarato dal preset."""
    g = gioco()
    g.punto, g.carattere, g.fase_pesce = 0, "a", "salta"
    g.aggiorna(0.05)
    assert g.eta_pesce == 0.0


def test_la_partita_finisce_quando_finiscono_le_vite():
    g = gioco()
    for _ in range(config.PESCA_VITE):
        _salmone(g, "a", 0)
        g._digita("z")
    assert g.vite == 0
    assert g.fase == "finito"


def test_alla_fine_il_record_va_nel_profilo():
    profilo = profili.Profilo(nome="Emi", avatar="marmotta")
    g = gioco(numero=3, profilo=profilo)
    g.punteggio = 7
    g._finisci()
    assert profilo.stato_lezione(3).record(pesca.NOME_GIOCO) == 7
    assert g.app.salvataggi == 1


# --- i quattro punti ----------------------------------------------------------
def test_il_salmone_non_esce_due_volte_di_fila_dallo_stesso_punto():
    g = gioco()
    for _ in range(40):
        precedente = g.ultimo_punto
        g._genera()
        assert g.punto != precedente
        g.fase_pesce = "sotto"


def test_il_pool_viene_dalla_lezione_e_cresce_con_lei():
    """Il gioco si adatta alla lezione da solo: e' `caratteri_fino_a`, che e'
    cumulativa, e nessun gioco deve avere una lista sua."""
    lezioni = carica_lezioni()
    for numero in (1, 4, 15):
        g = gioco(numero=numero)
        assert set(g.pool) == set(lezioni.caratteri_fino_a(numero))
    assert set(gioco(numero=1).pool) < set(gioco(numero=15).pool)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_quattro_punti_cadono_in_acqua(size):
    """Un punto sopra la riva farebbe uscire il salmone dall'erba. La riva si
    misura sul ricalco VERO, non su una stima: sotto il suo punto piu' basso
    (y 0.794 della scena) c'e' acqua a ogni ascissa."""
    g = gioco(size=size)
    g._prepara_asset(size)
    scena = g.scena_rect(g._campo(size))
    acqua = pygame.Color(*tema.PALETTE_GIOCO["acqua"])
    disegno = g._pezzi["scena"]
    for x, y in g.punti_acqua(g._campo(size)):
        pixel = disegno.get_at((min(disegno.get_width() - 1, x - scena.left),
                                min(disegno.get_height() - 1, y - scena.top)))
        assert max(abs(a - b) for a, b in zip(pixel[:3], acqua[:3])) < 20


# --- "solo il prato" (E23 del piano di ottobre, 30 ottobre 2026) --------------
_TERRENI = ("riva", "abete", "roccia", "monte_lontano", "fiume_cielo", "acqua", "masso")


def _terreno_vicino(colore) -> str:
    """Il ruolo della scena piu' vicino a un pixel: `smoothscale` mescola i
    bordi, quindi si confronta col piu' vicino, non con l'uguale."""
    P = tema.PALETTE_GIOCO
    return min(_TERRENI, key=lambda r: sum((a - b) ** 2 for a, b in zip(P[r], colore[:3])))


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1024, 768)])
def test_dove_c_erano_montagne_colline_e_cielo_c_e_il_prato(size):
    """L'educatrice: "meno sfondo, magari lasciare solo il prato". I tre punti,
    in frazioni della scena, cadevano sulla collina verde a sinistra (`abete`),
    sulla montagna grigia (`roccia`) e sul cielo a destra: ora sono prato.
    Stanno lontani dall'orso e dai tre abeti, che restano."""
    g = gioco(size=size)
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    scena = g.scena_rect(g._campo(size))
    for fx, fy in ((0.30, 0.22), (0.66, 0.22), (0.80, 0.20)):
        punto = (scena.left + int(scena.width * fx), scena.top + int(scena.height * fy))
        assert _terreno_vicino(schermo.get_at(punto)) == "riva", (fx, fy)


def test_a_quattro_terzi_la_fascia_sopra_la_scena_e_prato():
    """A 4:3 la scena scalata alla larghezza non arriva in cima al campo: la
    fascia che resta e' il fondo del campo, che deve essere prato e non acqua."""
    size = (1024, 768)
    g = gioco(size=size)
    campo = g._campo(size)
    scena = g.scena_rect(campo)
    assert scena.top > campo.top + 10, "a 4:3 la fascia deve esserci: la prova prova qualcosa"
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    punto = (campo.left + campo.width // 4, (campo.top + scena.top) // 2 + 2)
    assert _terreno_vicino(schermo.get_at(punto)) == "riva"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_nessun_punto_sta_sotto_l_orso(size):
    """Il cartellino di un salmone sotto l'orso coprirebbe proprio il
    personaggio che dice se hai preso o no. I punti sono due a sinistra e due a
    destra apposta."""
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    orso = g._orso_rect(campo, "calmo")
    for x, _ in g.punti_acqua(campo):
        assert not orso.left <= x <= orso.right


# --- il cartellino ------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_resta_dentro_il_campo_e_sopra_il_suo_salmone(size):
    """Che stia dentro al campo lo garantisce il morsetto di
    `_rettangolo_cartello`, quindi da solo non collauderebbe niente: a valere e'
    la seconda meta'. Un punto troppo vicino al bordo fa scattare il morsetto, e
    il cartellino si stacca dal pesce che dovrebbe indicare -- resta a schermo,
    perfettamente leggibile, ma sopra un altro punto d'acqua."""
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    for punto in range(len(config.PESCA_PUNTI_X)):
        _salmone(g, "m", punto)
        cartello, _, _ = g._rettangolo_cartello(campo)
        pesce = g.salmone_rect(campo)
        assert campo.contains(cartello)
        assert pesce.left <= cartello.centerx <= pesce.right


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_non_copre_l_orso(size):
    """Se ci finisse sopra, sparirebbe la faccia che dice com'e' andata."""
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    orso = g._orso_rect(campo, "calmo")
    for punto in range(len(config.PESCA_PUNTI_X)):
        _salmone(g, "m", punto)
        cartello, _, _ = g._rettangolo_cartello(campo)
        assert not cartello.colliderect(orso)


def test_il_cartellino_si_vede_solo_a_salmone_fermo():
    """"La lettera rimane fissa": compare a salto finito e sparisce quando
    comincia il tuffo, cosi' non sale e non scende mai insieme al pesce."""
    g = gioco()
    campo = g._campo(SCHERMO)
    g._prepara_asset(SCHERMO)
    _salmone(g, "a", 0)
    fermo = g._rettangolo_cartello(campo)[0].copy()
    for _ in range(5):
        g.aggiorna(0.02)
        assert g._rettangolo_cartello(campo)[0] == fermo


# --- l'orso e le sue tre pose -------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_tre_pose_hanno_la_stessa_base(size):
    """I tre ritagli condividono la linea di base: ancorate in basso, l'orso non
    sobbalza quando si scambia l'espressione. Ancorandole in alto lo farebbe, e
    la posa `preso` (piu' alta di 245 px di ritaglio) e' quella che lo
    tradirebbe."""
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    basi = {g._orso_rect(campo, posa).bottom for posa in pesca._RITAGLI_ORSO}
    centri = {g._orso_rect(campo, posa).centerx for posa in pesca._RITAGLI_ORSO}
    assert len(basi) == 1
    assert len(centri) == 1


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_nessuna_posa_sfonda_il_bordo_alto_del_campo(size):
    """La canna alzata della posa `preso` e' 245 px di ritaglio piu' alta delle
    altre due: col primo valore di `PESCA_FRAZIONE_ORSO` usciva tagliata di 72
    px a 1080p, e il taglio si legge come un difetto, non come "esce dal
    quadro"."""
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    for posa in pesca._RITAGLI_ORSO:
        assert campo.contains(g._orso_rect(campo, posa))


def test_l_orso_torna_calmo_da_solo():
    g = gioco()
    _salmone(g, "a", 0)
    g._digita("a")
    assert g.posa == "preso"
    g.aggiorna(config.PESCA_FACCIA_S + 0.01)
    assert g.posa == "calmo"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_punta_della_canna_sta_dentro_la_posa(size):
    """Da li' parte la lenza: fuori dalla sagoma, il filo nascerebbe nel vuoto."""
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    for posa in pesca._RITAGLI_ORSO:
        rect = g._orso_rect(campo, posa)
        assert rect.collidepoint(g._punta_canna(campo, posa))


# --- lo spruzzo e il galleggiante ---------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_lo_spruzzo_copre_il_taglio_del_salmone(size):
    """Il salmone si disegna ritagliato sopra la linea d'acqua, quindi sul pelo
    dell'acqua la sua sagoma ha un taglio netto. A nasconderlo c'e' lo spruzzo,
    ed e' il mestiere che prima faceva l'anello di increspatura: se lo spruzzo
    fosse piu' STRETTO del pesce a quell'altezza, il taglio tornerebbe a vedersi
    (a 2x si vedeva anche sotto l'anello). Qui si misurano le due larghezze
    sulla riga del taglio, non si guarda l'immagine."""
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    for punto in range(len(config.PESCA_PUNTI_X)):
        _salmone(g, "m", punto)
        pesce = g.salmone_rect(campo)
        x, y = g.punti_acqua(campo)[punto]
        taglio = min(pesce.height - 1, max(0, y - pesce.top - 1))
        largo_pesce = _larghezza_riga(g._pezzi["salta"], taglio)
        spruzzo = g._pezzi["spruzzo"]
        posto = spruzzo.get_rect(
            midbottom=(x, y + int(spruzzo.get_height() * config.PESCA_SPRUZZO_IMMERSO)))
        largo_spruzzo = _larghezza_riga(spruzzo, min(spruzzo.get_height() - 1,
                                                    max(0, y - posto.top)))
        assert largo_pesce > 0
        assert largo_spruzzo >= largo_pesce


def _larghezza_riga(superficie: pygame.Surface, riga: int) -> int:
    """Da dove a dove c'e' inchiostro su una riga della superficie."""
    maschera = pygame.mask.from_surface(superficie, 8)
    pieni = [x for x in range(superficie.get_width()) if maschera.get_at((x, riga))]
    return (pieni[-1] - pieni[0] + 1) if pieni else 0


# Quanta parte del galleggiante deve restare nascosta perche' si legga immerso e
# non appoggiato sull'acqua. Non si confronta con `PESCA_GALLEGGIANTE_IMMERSO`
# apposta: rifare nel test la formula della scena vuol dire collaudare se stessi
# (trappola annotata in CLAUDE.md), e infatti la prima versione di questo test
# passava anche con la costante a zero.
_MINIMO_SOMMERSO = 0.15


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_galleggiante_e_mezzo_sommerso(size):
    """Una parte del galleggiante non si disegna, ed e' il pezzo mancante che lo
    fa leggere immerso invece che appoggiato sull'acqua come una pallina. Le due
    meta' del test guardano i due modi di sbagliarlo: non affondarlo affatto, e
    affondarlo troppo -- oltre l'equatore resterebbe solo la calotta rossa e il
    galleggiante perderebbe le fasce da cui si riconosce."""
    P = tema.PALETTE_GIOCO
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    superficie = pygame.Surface(size)
    g.disegna(superficie)
    posto = g.galleggiante_rect(campo)
    disegnati = {"galleggiante": 0, "galleggiante_giallo": 0}
    for y in range(posto.top, posto.bottom):
        for x in range(posto.left, posto.right):
            pixel = superficie.get_at((x, y))[:3]
            for ruolo in disegnati:
                if max(abs(a - b) for a, b in zip(pixel, P[ruolo])) < 12:
                    disegnati[ruolo] += 1
    # Quanto ce n'e' NELL'ASSET, cioe' quanto se ne vedrebbe tutto fuori.
    intero = {ruolo: 0 for ruolo in disegnati}
    img = g._pezzi["galleggiante"]
    for y in range(img.get_height()):
        for x in range(img.get_width()):
            pixel = img.get_at((x, y))
            if pixel.a == 0:
                continue
            for ruolo in intero:
                if max(abs(a - b) for a, b in zip(pixel[:3], P[ruolo])) < 12:
                    intero[ruolo] += 1
    nascosto = 1 - sum(disegnati.values()) / sum(intero.values())
    assert nascosto >= _MINIMO_SOMMERSO, f"sott'acqua solo il {nascosto:.0%}"
    assert all(quanti > 0 for quanti in disegnati.values()), disegnati


def test_la_scena_non_ha_piu_nessun_movimento_continuo():
    """La schiuma che scorreva e' stata tolta il 31 agosto 2026 (vedi
    `archivio/pesca_schiuma.py`). Fermo il salmone, due fotogrammi a tempi
    diversi devono essere identici: se qualcuno rimettesse un'animazione di
    fondo, questo test lo direbbe subito."""
    size = (1280, 720)
    g = gioco(size=size)

    def fotogramma(tempo: float) -> bytes:
        g.tempo = tempo
        superficie = pygame.Surface(size)
        g.disegna(superficie)
        return pygame.image.tobytes(superficie, "RGB")

    _salmone(g, "a", 1)
    assert fotogramma(0.0) == fotogramma(7.5)


# --- le schegge del ricalco ---------------------------------------------------
# Stessa regola e stesse soglie di `tests/test_silvia.py`: due tinte che il
# ricalco tiene vicine devono restare vicine in palette, se no le schegge --
# frammenti di pochi pixel di una tinta dentro il campo di un'altra -- si
# accendono tutte insieme. E' il difetto del 29 agosto 2026: il file e' a posto,
# il codice e' a posto, e il personaggio ha le macchie in faccia.
_ALLARGAMENTO_MAX = 12
_VICINE_NEL_RICALCO = 30


def _rgb(h: str) -> tuple[int, int, int]:
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def _distanza(a, b) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


@pytest.mark.parametrize("nome,ruoli", [
    ("fiume", pesca._RUOLI_SCENA),
    ("orso_pesca", pesca._RUOLI_ORSO),
    ("salmoni", pesca._RUOLI_PESCI),
])
def test_la_palette_non_accende_le_schegge_del_ricalco(nome, ruoli):
    P = tema.PALETTE_GIOCO
    voci = [(h, _rgb(h), P[r]) for h, r in ruoli.items()]
    colpevoli = []
    for i, (h1, ricalco1, palette1) in enumerate(voci):
        for h2, ricalco2, palette2 in voci[i + 1:]:
            vicine = _distanza(ricalco1, ricalco2)
            if vicine >= _VICINE_NEL_RICALCO:
                continue
            lontane = _distanza(palette1, palette2)
            if lontane - vicine > _ALLARGAMENTO_MAX:
                colpevoli.append(
                    f"{h1} e {h2}: nel ricalco {vicine:.0f}, in palette {lontane:.0f}")
    assert not colpevoli, f"{nome}: " + "; ".join(colpevoli)


# Le quattro tinte i cui valori di palette sono RICAVATI e non scelti: ancora,
# tinta del ricalco da cui si ricavano, e ruolo che ne esce. Sono le coppie che
# il ricalco tiene abbastanza vicine da avere schegge in comune ma abbastanza
# lontane da passare sotto la soglia del test qui sopra: senza questo, ritoccarne
# uno a occhio non farebbe cadere niente.
_RICAVATE = [
    # Le tinte del ricalco "solo prato" (30 ottobre 2026): ognuna dista di
    # un'unita' da quella di prima, i delta sono gli stessi.
    ("roccia", "#8b848a", "#6f6c67", "monte_lontano"),
    ("abete", "#3d9362", "#569f52", "riva"),
    ("orso", "#8b5826", "#72502f", "canna"),
    ("orso", "#8b5826", "#50341a", "orso_scuro"),
]


@pytest.mark.parametrize("ancora,tinta_ancora,tinta,ruolo", _RICAVATE)
def test_i_valori_ricavati_tengono_il_delta_del_ricalco(ancora, tinta_ancora, tinta, ruolo):
    """Questi quattro non si scelgono: valgono ancora + (tinta - tinta_ancora).
    Ritoccarli a occhio -- la cosa che viene naturale fare -- riaprirebbe la
    distanza fra due tinte che nel disegno sono quasi uguali, e riaccenderebbe
    le schegge."""
    P = tema.PALETTE_GIOCO
    delta = tuple(a - b for a, b in zip(_rgb(tinta), _rgb(tinta_ancora)))
    atteso = tuple(v + d for v, d in zip(P[ancora], delta))
    assert P[ruolo] == atteso


def test_l_orso_del_sesto_gioco_e_lo_stesso_marrone_del_secondo():
    """Le due tinte del ricalco nuovo distano 5 dai valori che il melo usava
    gia': e' lo stesso orso, e due marroni diversi lo farebbero sembrare un
    altro animale passando da un gioco all'altro."""
    P = tema.PALETTE_GIOCO
    assert _distanza(_rgb("#8b5826"), P["orso"]) < 8
    assert _distanza(_rgb("#cb9e66"), P["orso_chiaro"]) < 8


def test_ogni_tinta_dei_tre_fogli_ha_un_ruolo():
    """Un `fill` senza ruolo non fa cadere niente: tiene il colore del ricalco e
    in palette monocromatica diventa una macchia colorata."""
    for nome, ruoli in (
        (pesca._FOGLIO_SCENA, pesca._RUOLI_SCENA),
        (pesca._FOGLIO_ORSO, pesca._RUOLI_ORSO),
        (pesca._FOGLIO_PESCI, pesca._RUOLI_PESCI),
    ):
        testo = (config.CARTELLA_GRAFICA / nome).read_text(encoding="utf-8")
        dichiarati = {c.lower() for c in _FILL.findall(testo)}
        assert dichiarati <= set(ruoli), f"{nome}: senza ruolo {dichiarati - set(ruoli)}"


# --- gli asset ----------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_gli_asset_si_preparano_una_volta_sola(size):
    """La rasterizzazione costa quasi un secondo: rifarla a ogni fotogramma si
    vedrebbe subito, ma un controllo sbagliato la rifarebbe in silenzio."""
    g = gioco(size=size)
    g._prepara_asset(size)
    primo = g._pezzi["scena"]
    g._prepara_asset(size)
    assert g._pezzi["scena"] is primo


def test_i_soggetti_tolti_non_si_ritagliano_piu():
    """La schiuma e l'anello sono ancora DISEGNATI nel ricalco -- non e' stato
    toccato -- ma non devono piu' essere ritagliati ne' rasterizzati: sarebbero
    lavoro all'avvio per due immagini che nessuno disegna."""
    assert set(pesca._RITAGLI_PESCI) == {"salta", "dritto", "galleggiante", "spruzzo"}
    assert not hasattr(pesca, "_RUOLI_ANELLO")


# --- la fase "pronti" ---------------------------------------------------------
def test_si_comincia_con_la_barra_spazio():
    g = PescaOrso(AppFinta(), 4)
    assert g.fase == "pronti"
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"


def test_in_pronti_la_scena_sta_ferma():
    """La schermata compare gia' tutta li', ferma: niente schiuma che scorre e
    nessun salmone che salta finche' non si preme la barra."""
    g = PescaOrso(AppFinta(), 4)
    g.aggiorna(5.0)
    assert g.tempo == 0.0
    assert g.punto is None


def test_le_istruzioni_e_la_clip_dicono_la_stessa_cosa():
    """Quello che si vede e quello che si sente non possono divergere: la clip
    si genera dallo stesso testo (scripts/genera_manifesto_voci.py)."""
    g = PescaOrso(AppFinta(), 4)
    g.entra()
    assert g.app.suoni.annunci[-1] == (config.PESCA_SLUG_PRONTI,)


# --- la schermata finale ------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_salmone_finale_non_tocca_le_scritte(size):
    """Nella schermata del "Bravo!" il salmone stava sopra le righe di testo
    (segnalato da Riccardo il 31 agosto 2026): il suo ritaglio e' piu' alto che
    largo, e scalarlo sulla larghezza come gli altri giochi lo faceva arrivare a
    meta' schermo.

    Il test non rifa' i conti del layout -- sarebbe collaudare se stesso -- ma
    guarda la RESA: dove finisce l'inchiostro del pesce e dove comincia quello
    delle scritte.

    I due colori-spia sono scelti, non presi a caso. Il pesce si cerca sulla
    STRISCIA ROSATA e non sui suoi grigi: il testo bianco su fondo scuro produce
    antialiasing grigio, e `salmone`/`salmone_pinna` ci cascano dentro (la prima
    versione di questo test "trovava" il pesce sopra la riga "Salmoni presi").
    Le scritte si cercano sul GIALLO di "Bravo!", che e' la prima riga e non
    compare in nessuna parte del disegno del salmone.
    """
    P = tema.PALETTE_GIOCO
    g = gioco(size=size)
    g.fase = "finito"
    superficie = pygame.Surface(size)
    g.disegna(superficie)

    def righe_con(colore):
        trovate = [y for y in range(size[1])
                   if any(max(abs(a - b) for a, b in zip(superficie.get_at((x, y))[:3],
                                                         colore)) < 10
                          for x in range(0, size[0], 2))]
        assert trovate, "colore-spia non trovato: il test non collauderebbe niente"
        return min(trovate), max(trovate)

    _, fondo_pesce = righe_con(P["salmone_striscia"])
    cima_scritte, _ = righe_con(P["accento"])
    assert fondo_pesce < cima_scritte, (fondo_pesce, cima_scritte)


# --- che disegni senza cadere, in ogni fase -----------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_disegna_in_ogni_fase(size):
    for fase in ("pronti", "gioca", "finito"):
        g = gioco(size=size)
        g.fase = fase
        if fase == "gioca":
            _salmone(g, "a", 1)
        _reso(g, size)


# --- il conto delle vite a 4:3 (pacchetto 7 del piano di ottobre) ------------
@pytest.mark.parametrize("id_font", config.FONT_IDS)
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1024, 768)])
def test_il_conto_delle_vite_sta_dentro_la_barra(size, id_font):
    """A 1024x768 "PRESE" arrivava sul bordo destro della barra: il corpo era
    fisso, e a 4:3 la barra si blocca contro i pulsanti ed e' piu' corta. Ora si
    misura come negli altri giochi (`tests/test_marmotte.py`). Le prese a tre
    cifre sono il caso peggiore: non hanno un tetto."""
    tema.applica_font(id_font)
    try:
        g = gioco(size=size)
        g._prepara_asset(size)
        g.prese = 999
        barra = g._barra_vite(size)
        dentro = barra.inflate(-2 * max(3, int(size[1] * 0.005)), 0)
        testo, font, sinistra, _ = g.conto_vite(size)
        assert sinistra + font.size(testo)[0] <= dentro.right, testo
    finally:
        tema.applica_font(config.FONT_IDS[0])
