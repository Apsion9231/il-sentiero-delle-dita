"""Test del gioco "Il piccolo arrampicatore" (ottavo minigioco, 2 settembre 2026).

Cosa si collauda qui: le cose che NON farebbero cadere niente da sole.

- **Il confronto dell'input**: e' scritto una volta per gioco e niente tiene
  allineati gli otto. E' cosi' che le marmotte hanno potuto divergere in
  silenzio, e CLAUDE.md avverte che la trappola si ripresenta a ogni gioco nuovo.
  Qui il confronto e' ESATTO, maiuscola compresa, nei due versi.
- **Il prezzo dell'errore**, che e' la meccanica propria di questo gioco: una
  lettera sbagliata costa una vita E una presa. In tutti gli altri sette costa
  solo una vita. Alla presa 0 non si scende sotto, ma la vita si perde lo stesso.
- **Il bersaglio sta FERMO**: il cartellino si accende solo a bambino fermo e si
  spegne mentre la parete scorre. E' la correzione che ha fatto rifare l'aquila.
- **Le GIUNTURE fra i fogli**, che sono il problema che nessuno degli altri sette
  ha mai avuto: sei ricalchi diversi devono sembrare la stessa roccia. Regge solo
  finche' la roccia dominante di tutti e sei sta sullo stesso ruolo, e un valore
  ritoccato a occhio spezzerebbe tutto senza far cadere niente.
- **Il record salvato al TRAGUARDO** e non solo a vite finite: Esc lo intercetta
  `main.py` prima delle scene.
- **La sfida**: non ricarica le vite, non azzera il punteggio, sale di un gradino
  della scala e NON persiste la velocita' scelta dall'educatrice.
- **Il layout**: cartellino e pannelli dentro il campo, il fumetto della cima che
  non copre il programmatore, il conto dentro la sua barra.
- **La palette e le schegge del ricalco**: il difetto del 29 agosto 2026, quello
  che non si vede finche' non si guarda ingrandito.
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
from giochi import parete
from giochi.parete import PiccoloArrampicatore
from ui import scena_scelta_gioco, tema

SCHERMO = (1280, 720)
RISOLUZIONI = [(1920, 1080), (1280, 720), (1024, 768)]
# I `fill` dichiarati dentro un SVG di Inkscape: servono al test che controlla
# che nessuna tinta sia rimasta senza ruolo.
_FILL = re.compile(r'fill[:=]"?\s*(#[0-9a-fA-F]{6})')

# I sei fogli di ROCCIA, con la loro mappa dei ruoli. Sono sei e non quattro
# perche' cenge e appigli sono fatti della stessa roccia dei quattro pannelli:
# e' esattamente il motivo per cui le giunture possono funzionare.
_FOGLI_ROCCIA = [
    ("parete_1", parete._RUOLI_PARETE_1),
    ("parete_2", parete._RUOLI_PARETE_2),
    ("parete_3", parete._RUOLI_PARETE_3),
    ("parete_4", parete._RUOLI_PARETE_4),
    ("cengia", parete._RUOLI_CENGE),
    ("appigli", parete._RUOLI_APPIGLI),
    ("cima", parete._RUOLI_CIMA),
]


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

    def durata_voce(self, *slugs: str) -> float:
        return 0.0


class AppFinta:
    def __init__(self, profilo=None, size=SCHERMO):
        self.lezioni = carica_lezioni()
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(size)
        self.impostazioni = Impostazioni()
        self.profilo_attivo = profilo
        self.salvataggi = 0
        altezza = size[1]
        self.font_titolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_PICCOLO))

    def salva_profilo_attivo(self) -> None:
        self.salvataggi += 1


def gioco(numero: int = 4, profilo=None, size=SCHERMO) -> PiccoloArrampicatore:
    """Un gioco gia' AVVIATO: quasi tutti i test collaudano la partita, non le
    schermate parlate che la precedono."""
    g = PiccoloArrampicatore(AppFinta(profilo, size), numero)
    g.fase = "gioca"
    g._accendi_lettera()
    return g


def _pronta(g: PiccoloArrampicatore, carattere: str = "a", presa: int = 3) -> None:
    """Bambino fermo su una presa, lettera leggibile su quella sopra."""
    g.presa = g.da_presa = g.a_presa = presa
    g.fase_salita = "ferma"
    g.carattere = carattere
    g.eta = 0.0


def _giro(g: PiccoloArrampicatore) -> None:
    """Porta a termine il movimento: il bambino torna fermo sulla presa nuova."""
    for _ in range(200):
        if g.fase != "gioca" or g.fase_salita == "ferma":
            return
        g.aggiorna(0.05)


def _rgb(esa: str) -> tuple[int, int, int]:
    return (int(esa[1:3], 16), int(esa[3:5], 16), int(esa[5:7], 16))


def _distanza(a, b) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def _reso(g: PiccoloArrampicatore, size=SCHERMO) -> pygame.Surface:
    superficie = pygame.Surface(size)
    g.disegna(superficie)
    return superficie


# --- il confronto dell'input --------------------------------------------------
def test_la_lettera_giusta_fa_salire_di_una_presa():
    g = gioco()
    _pronta(g, "a", presa=3)
    g._digita("a")
    _giro(g)
    assert g.presa == 4
    assert g.prese_totali == 1
    assert g.vite == config.PARETE_VITE


def test_la_lettera_sbagliata_costa_una_vita_E_una_presa():
    """E' la meccanica che distingue questo gioco dagli altri sette: negli altri
    l'errore costa solo una vita, cioe' un numero. Qui costa anche terreno, che
    e' una cosa che si vede."""
    g = gioco()
    _pronta(g, "a", presa=3)
    g._digita("z")
    _giro(g)
    assert g.presa == 2
    assert g.vite == config.PARETE_VITE - 1
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_a_terra_si_perde_la_vita_ma_non_si_scende_sotto():
    g = gioco()
    _pronta(g, "a", presa=0)
    g._digita("z")
    _giro(g)
    assert g.presa == 0
    assert g.vite == config.PARETE_VITE - 1


@pytest.mark.parametrize("bersaglio,premuto", [("A", "a"), ("a", "A")])
def test_il_confronto_e_esatto_maiuscola_compresa(bersaglio, premuto):
    """Una lettera maiuscola e' un TASTO che si preme col MAIUSC, non una lettera
    scritta in un altro modo (decisione di Riccardo, 29 agosto 2026). Vale nei due
    versi, ed e' la trappola che aveva colpito le marmotte."""
    g = gioco()
    _pronta(g, bersaglio, presa=3)
    g._digita(premuto)
    _giro(g)
    assert g.presa == 2, f"{premuto!r} non deve prendere {bersaglio!r}"
    assert g.vite == config.PARETE_VITE - 1


def test_la_barra_spazio_non_e_una_lettera_sbagliata():
    """La barra arriva anche come TEXTINPUT: senza lo scarto costerebbe una vita
    e una presa a chi la preme per abitudine."""
    g = gioco()
    _pronta(g, "a", presa=3)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert g.presa == 3
    assert g.vite == config.PARETE_VITE


def test_mentre_la_parete_scorre_i_tasti_non_contano():
    g = gioco()
    _pronta(g, "a", presa=3)
    g._muovi(+1)
    assert g.fase_salita == "muove"
    vite = g.vite
    g._digita("z")
    assert g.vite == vite
    assert g.a_presa == 4


def test_lo_scaduto_costa_come_un_errore():
    """Il timer nascosto: se non arriva niente, il bambino scende e perde una
    vita. E' quello che Riccardo ha chiesto ("se non premi entro certo tempo
    perdi una vita e scendi di un livello")."""
    g = gioco()
    _pronta(g, "a", presa=5)
    g.aggiorna(g._preset()["tempo_visibile_s"] + 0.01)
    _giro(g)
    assert g.presa == 4
    assert g.vite == config.PARETE_VITE - 1


def test_il_tempo_scorre_solo_a_bambino_fermo():
    g = gioco()
    _pronta(g, "a", presa=3)
    g._muovi(+1)
    g.aggiorna(0.01)
    assert g.eta == 0.0


# --- il bersaglio fermo e il cartellino ---------------------------------------
def test_il_cartellino_si_vede_solo_a_bambino_fermo():
    """Il cartellino si accende a movimento finito e si spegne appena qualcosa si
    muove: non lo si vede mai spostarsi. E' la regola imposta dall'educatrice."""
    g = gioco()
    campo = g._campo(SCHERMO)
    _reso(g)
    _pronta(g, "a", presa=3)
    assert g.cartello_rect(campo) is not None
    g._muovi(+1)
    assert g.cartello_rect(campo) is None


def test_la_lettera_sta_sulla_presa_SOPRA_quella_del_bambino():
    """Il bersaglio e' la presa che deve ancora afferrare, non quella a cui e'
    appeso: se il cartellino stesse sulla sua, indicherebbe dov'e' gia'."""
    g = gioco()
    campo = g._campo(SCHERMO)
    _reso(g)
    _pronta(g, "a", presa=5)
    assert g.presa_bersaglio() == 6
    cartello, _, _ = g.cartello_rect(campo)
    sopra = g.presa_rect(campo, 6)
    sua = g.presa_rect(campo, 5)
    assert abs(cartello.centery - sopra.centery) < abs(cartello.centery - sua.centery)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_non_copre_la_presa_che_indica(size):
    """Sta ACCANTO all'appiglio, non sopra: se lo coprisse nasconderebbe proprio
    il punto verso cui il bambino deve andare. E' il motivo per cui il cartellino
    di questo gioco e' l'unico dei nove a stare di fianco."""
    for presa in range(0, config.PARETE_PRESE_PER_VETTA):
        g = gioco(size=size)
        _reso(g, size)
        _pronta(g, "m", presa=presa)
        campo = g._campo(size)
        cartello, _, _ = g.cartello_rect(campo)
        appiglio = g.presa_rect(campo, g.presa_bersaglio())
        assert not cartello.colliderect(appiglio), f"{size} presa {presa}"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_resta_dentro_il_campo(size):
    for presa in range(0, config.PARETE_PRESE_PER_VETTA):
        g = gioco(size=size)
        _reso(g, size)
        _pronta(g, "m", presa=presa)
        campo = g._campo(size)
        cartello, _, _ = g.cartello_rect(campo)
        assert campo.contains(cartello), f"{size} presa {presa}: {cartello} fuori da {campo}"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_non_tocca_mai_il_bambino(size):
    """Il difetto dell'8 settembre 2026, e la ragione per cui il lato del
    cartellino si sceglie guardando il BAMBINO e non il centro del campo.

    Prima il cartellino andava sempre verso il centro del campo: nelle quattro
    transizioni in cui la presa da prendere sta a sinistra di quella tenuta
    (2->3, 5->6, 10->11, 15->16) "verso il centro" voleva dire addosso a lui, e
    la lettera finiva sopra la sua testa. Non faceva cadere niente -- il gioco
    girava, si vedeva solo peggio -- ed e' uscito da una resa guardata da
    Riccardo, non da un test.

    Si prova a TUTTE le prese e non solo alle quattro colpevoli: il pool di
    ascisse e' di cinque valori e cambiarne uno sposterebbe quali sono. E si
    pretende anche l'aria minima, che e' quello che rende la lettera leggibile
    invece che solo non sovrapposta."""
    for presa in range(0, config.PARETE_PRESE_PER_VETTA):
        g = gioco(size=size)
        _reso(g, size)
        _pronta(g, "m", presa=presa)
        campo = g._campo(size)
        cartello, _, _ = g.cartello_rect(campo)
        bambino = g.bambino_rect(campo)
        assert not cartello.colliderect(bambino), (
            f"{size} presa {presa}->{presa + 1}: {cartello} sopra {bambino}")
        aria = g.aria_dal_bambino(cartello, bambino)
        minima = int(campo.width * config.PARETE_CARTELLO_ARIA)
        assert aria >= minima, (
            f"{size} presa {presa}->{presa + 1}: {aria} px d'aria, ne servono {minima}")


def _macchie(img: pygame.Surface, ruolo: str) -> list[pygame.Rect]:
    """Le macchie di un ruolo dentro un pezzo gia' ricolorato e scalato. La
    tolleranza assorbe i bordi mescolati da `smoothscale`."""
    colore = pygame.Color(*tema.PALETTE_GIOCO[ruolo])
    maschera = pygame.mask.from_threshold(img, colore, (40, 40, 40, 255))
    return [c.get_bounding_rects()[0] for c in maschera.connected_components(20)]


def _corpo(img: pygame.Surface) -> tuple[int, pygame.Rect, pygame.Rect]:
    """(distanza dalla cima del caschetto al centro del sacchetto, caschetto,
    sacchetto): misure dello stesso corpo che si leggono in ogni posa. Il
    caschetto e' la macchia rossa piu' in ALTO (il rosso fa anche imbrago e
    scarpette), il sacchetto la macchia grigia piu' grande.

    Pretende che le due macchie siano grandi quanto i soggetti che cercano: se un
    ruolo cambiasse nome o valore, un test che cerca per colore troverebbe due
    briciole e misurerebbe quelle (la lezione del pacchetto 7)."""
    casco = min(_macchie(img, "arrampicatore_casco"), key=lambda r: r.top)
    sacchetto = max(_macchie(img, "arrampicatore_sacchetto"), key=lambda r: r.w * r.h)
    largo = img.get_bounding_rect().width
    assert casco.width >= 0.25 * largo, f"caschetto non trovato: {casco}"
    assert sacchetto.width >= 0.08 * largo, f"sacchetto non trovato: {sacchetto}"
    return sacchetto.centery - casco.top, casco, sacchetto


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_a_terra_il_bambino_e_grande_come_sulla_parete(size):
    """Le due frazioni non sono lo stesso numero e non devono esserlo: scalano
    ritagli diversi (780 con l'inchiostro a 701 per le pose di spalle, 596
    aderente per il profilo). A contare e' quanto si vede a schermo.

    Non si confrontano le altezze totali: la posa "ferma" ha le braccia alzate
    sopra la testa e il profilo no. Si misura lo stesso pezzo di corpo nelle due
    pose -- dalla cima del caschetto al centro del sacchetto, e la larghezza del
    caschetto -- che e' come la frazione e' stata tarata (30 ottobre 2026, bambino
    ridisegnato). L'8 settembre 2026, col disegno di prima, il bambino a terra
    sembrava un altro bambino, piu' piccolo del 21%."""
    g = gioco(size=size)
    _reso(g, size)
    torso_terra, casco_terra, _ = _corpo(g._pezzi["profilo"])
    torso_parete, casco_parete, _ = _corpo(g._pezzi["ferma"])
    assert abs(torso_terra - torso_parete) <= 0.05 * torso_parete, (
        f"{size}: dal caschetto al sacchetto {torso_terra} px a terra, {torso_parete} sulla parete")
    assert abs(casco_terra.width - casco_parete.width) <= 0.05 * casco_parete.width, (
        f"{size}: caschetto largo {casco_terra.width} px a terra, {casco_parete.width} sulla parete")


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_bambino_resta_dentro_il_campo(size):
    """La telecamera lo tiene a una quota fissa, ma agli estremi si blocca contro
    il fondo e contro la cima: e' li' che il bambino potrebbe uscire dal campo."""
    for presa in range(0, config.PARETE_PRESE_PER_VETTA + 1):
        g = gioco(size=size)
        _reso(g, size)
        _pronta(g, "m", presa=presa)
        campo = g._campo(size)
        rect = g.bambino_rect(campo)
        assert campo.contains(rect), f"{size} presa {presa}: {rect} fuori da {campo}"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_a_terra_il_bambino_e_in_piedi_SULL_ERBA(size):
    """Non sul filo della roccia sopra di essa, che e' dove stava prima: li'
    sembrava sospeso nel vuoto, ed e' la correzione chiesta da Riccardo il 2
    settembre 2026.

    Si guarda il PIXEL sotto le scarpe, non la costante: la domanda vera e' "su
    cosa e' appoggiato", e a quella risponde solo cio' che finisce a schermo. Un
    test sulla costante avrebbe solo ripetuto il numero che voleva collaudare."""
    g = gioco(size=size)
    g.presa = g.da_presa = g.a_presa = 0
    g.fase_salita = "ferma"
    superficie = _reso(g, size)
    campo = g._campo(size)
    piedi = g.bambino_rect(campo).midbottom
    passo = max(2, campo.height // 100)
    P = tema.PALETTE_GIOCO
    for giu in (passo, passo * 3):
        y = min(campo.bottom - 1, piedi[1] + giu)
        sotto = tuple(superficie.get_at((piedi[0], y))[:3])
        # Non l'uguaglianza esatta: scalando i fogli alle risoluzioni piu' basse
        # la tinta si sposta di due o tre punti. La domanda e' un'altra -- erba o
        # roccia? -- e si risponde guardando a quale delle due somiglia.
        vicino = min(("terra", "parete", "parete_chiara", "parete_scura"),
                     key=lambda r: _distanza(sotto, P[r]))
        assert vicino == "terra", (
            f"{size}: {giu} px sotto le scarpe c'e' {sotto}, che e' {vicino}")


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_nell_inquadratura_stanno_due_o_tre_prese(size):
    """La richiesta di Riccardo: "ogni schermata contenga almeno 2 o 3 lettere".
    Il passo fra le prese e' RICAVATO dalla parete, non scelto, quindi questo
    numero puo' cambiare da solo se cambiano i fogli -- ed e' la ragione per cui
    va protetto da un test invece che guardato una volta.

    Dalla presa 1 alla 19, cioe' dove il bambino aspetta una lettera. Alla 20
    non si ferma mai: finito il movimento parte la cima (`_fine_movimento`). Fino
    al 7 novembre 2026 il test la guardava lo stesso e passava; con
    l'inquadratura avvicinata (`PARETE_INGRANDIMENTO`) li', con la telecamera
    bloccata contro la cima, se ne vede una sola."""
    for presa in range(1, config.PARETE_PRESE_PER_VETTA):
        g = gioco(size=size)
        _reso(g, size)
        _pronta(g, "m", presa=presa)
        campo = g._campo(size)
        quante = len(g.prese_visibili(campo))
        # A 16:9 -- la proporzione su cui gira l'app -- sono esattamente due o
        # tre. A 4:3 il campo e' piu' alto rispetto alla sua larghezza e ne entra
        # una quarta: non e' un difetto, ma il limite va scritto diverso, se no
        # il caso che conta resta senza guardia.
        massimo = 3 if size[0] / size[1] >= 1.5 else 4
        assert 2 <= quante <= massimo, f"{size} presa {presa}: se ne vedono {quante}"


# --- il traguardo, la sfida, il record ----------------------------------------
def test_a_venti_prese_si_arriva_in_cima():
    g = gioco()
    _pronta(g, "a", presa=config.PARETE_PRESE_PER_VETTA - 1)
    g._digita("a")
    _giro(g)
    assert g.fase == "vetta"
    assert g.vette == 1
    assert g.presa == config.PARETE_PRESE_PER_VETTA


def test_il_record_e_gia_salvato_quando_appare_la_sfida():
    """Esc lo intercetta `main.py` prima delle scene: senza questo salvataggio,
    uscire dalla schermata della sfida butterebbe via tutta la salita."""
    profilo = profili.crea_profilo("Ada", "marmotta")
    g = gioco(profilo=profilo)
    _pronta(g, "a", presa=config.PARETE_PRESE_PER_VETTA - 1)
    g._digita("a")
    _giro(g)
    assert profilo.stato_lezione(g.numero).record(parete.NOME_GIOCO) == g.punteggio
    assert g.app.salvataggi >= 1


def test_la_sfida_non_ricarica_le_vite_e_non_azzera_il_punteggio():
    g = gioco()
    g.vite = 2
    g.punteggio = 31
    g.fase = "sfida"
    g._riparti()
    assert g.vite == 2
    assert g.punteggio == 31
    assert g.presa == 0, "la salita ricomincia da terra"
    assert g.fase == "gioca"


def test_la_sfida_sale_di_un_gradino_della_scala():
    g = gioco()
    g.velocita = "lento"
    g.fase = "sfida"
    g._riparti()
    assert g.velocita == "medio"


def test_arrivati_a_veloce_la_scala_finisce_ma_le_tornate_no():
    g = gioco()
    g.velocita = "veloce"
    g.fase = "sfida"
    g._riparti()
    assert g.velocita == "veloce"
    assert g.fase == "gioca"


def test_la_sfida_non_persiste_la_velocita_dell_educatrice():
    g = gioco()
    g.velocita = "lento"
    g.app.impostazioni.velocita_gioco = "lento"
    g.fase = "sfida"
    g._riparti()
    assert g.velocita == "medio"
    assert g.app.impostazioni.velocita_gioco == "lento"


def test_la_partita_finisce_quando_finiscono_le_vite():
    g = gioco()
    g.vite = 1
    _pronta(g, "a", presa=4)
    g._digita("z")
    assert g.vite == 0
    assert g.fase == "finito"


def test_alla_fine_il_record_va_nel_profilo():
    profilo = profili.crea_profilo("Ada", "marmotta")
    g = gioco(profilo=profilo)
    g.punteggio = 17
    g.vite = 1
    _pronta(g, "a", presa=4)
    g._digita("z")
    assert profilo.stato_lezione(g.numero).record(parete.NOME_GIOCO) == 17


# --- il pool viene dalla lezione ----------------------------------------------
def test_il_pool_viene_dalla_lezione_e_cresce_con_lei():
    """`caratteri_fino_a` e' cumulativa: il gioco si adatta alla lezione da solo,
    ed e' quello che rende inutile un registro che assegni i giochi."""
    piccola = gioco(numero=1)
    grande = gioco(numero=10)
    assert set(piccola.pool) < set(grande.pool)
    lezioni = carica_lezioni()
    assert set(grande.pool) == set(lezioni.caratteri_fino_a(10))


# --- il dialogo ----------------------------------------------------------------
def test_l_intro_ha_tre_battute_che_passano_una_alla_volta():
    """Il canale voce e' monofonico e accoda una sola clip in piu': tre battute
    mandate insieme taglierebbero le prime due."""
    g = PiccoloArrampicatore(AppFinta(), 4)
    assert len(g.battute()) == 3
    for atteso in (config.PARETE_SLUG_INTRO_1, config.PARETE_SLUG_INTRO_2,
                   config.PARETE_SLUG_INTRO_3):
        assert g.battuta_corrente()[1] == atteso
        g._avanza_battuta()
    assert g.fase == "pronti"


def test_la_vetta_ha_due_battute_e_poi_la_sfida():
    g = gioco()
    _pronta(g, "a", presa=config.PARETE_PRESE_PER_VETTA - 1)
    g._digita("a")
    _giro(g)
    assert g.fase == "vetta" and len(g.battute()) == 2
    g._avanza_battuta()
    g._avanza_battuta()
    assert g.fase == "sfida"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_coda_del_fumetto_punta_a_chi_parla(size):
    """E non a un lato fisso del pannello. Nell'intro il bambino sta a sinistra e
    il programmatore a destra; sulla cima il pannello va a sinistra per non
    coprirli e tutti e due finiscono alla sua destra, quindi una coda agganciata
    al lato puntava una nuvola."""
    for fase, quale in (("intro", None), ("vetta", config.PARETE_PRESE_PER_VETTA)):
        for battuta in range(2):
            g = gioco(size=size)
            g.fase = fase
            g.battuta = battuta
            if quale is not None:
                g.presa = g.da_presa = g.a_presa = quale
            _reso(g, size)
            riferimento = (pygame.Rect(0, 0, *size) if fase == "intro"
                           else g._campo(size))
            chi = g.battuta_corrente()[2]
            # La posizione vera del personaggio che parla, presa dai rettangoli
            # con cui viene DISEGNATO: e' il confronto che rende il test capace
            # di cadere, perche' non passa da `chi_parla_x`, che e' cio' che si
            # sta collaudando.
            if fase == "vetta":
                vero = (g.cima_bambino_rect(riferimento) if chi == "bambino"
                        else g.programmatore_rect(riferimento)).centerx
            else:
                vero = g.intro_rect(size, chi).centerx
            assert g.chi_parla_x(riferimento) == vero, f"{size} {fase} {chi}"


def test_gli_asset_sono_pronti_prima_che_la_voce_cominci():
    """Entrando nel gioco la battuta non deve partire a schermata ancora vecchia.

    Qui i fogli sono sette e la prima volta costano ~2,4 s: parlando prima di
    caricarli, la voce finiva mezza detta quando il gioco compariva -- segnalato
    da Riccardo il 2 settembre 2026. `entra()` prepara PRIMA e parla dopo, e
    questo test lo verifica dal fatto che gli asset ci sono gia' quando `entra()`
    ritorna. Non e' un difetto di questo gioco soltanto: gli altri sette hanno
    meno asset, e li' non si vedeva."""
    g = PiccoloArrampicatore(AppFinta(), 4)
    assert g._misura is None, "prima di entrare non deve aver caricato niente"
    g.entra()
    assert g._misura is not None, "gli asset devono essere pronti dentro entra()"
    assert g.app.suoni.annunci, "e la battuta deve essere partita"


def test_all_ingresso_il_programmatore_parla_e_il_fumetto_dice_lo_stesso():
    g = PiccoloArrampicatore(AppFinta(), 4)
    g.entra()
    assert g.app.suoni.annunci[-1] == (config.PARETE_SLUG_INTRO_1,)
    assert g.battuta_corrente()[0] == config.PARETE_INTRO_1


def test_si_comincia_con_la_barra_spazio():
    g = PiccoloArrampicatore(AppFinta(), 4)
    barra = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)
    for _ in range(3):
        g.gestisci_evento(barra)
    assert g.fase == "pronti"
    g.gestisci_evento(barra)
    assert g.fase == "gioca"
    assert g.carattere is not None


def test_la_lettera_viene_letta_a_voce():
    g = gioco()
    slugs = [s for s in g.app.suoni.annunci if s]
    assert slugs, "la lettera che compare deve essere annunciata"


@pytest.mark.parametrize("slug,testo", [
    (config.PARETE_SLUG_INTRO_1, config.PARETE_INTRO_1),
    (config.PARETE_SLUG_INTRO_2, config.PARETE_INTRO_2),
    (config.PARETE_SLUG_INTRO_3, config.PARETE_INTRO_3),
    (config.PARETE_SLUG_PRONTI, config.PARETE_ISTRUZIONI_PRONTI),
    (config.PARETE_SLUG_VETTA_1, config.PARETE_VETTA_1),
    (config.PARETE_SLUG_VETTA_2, config.PARETE_VETTA_2),
    (config.PARETE_SLUG_SFIDA, config.PARETE_ISTRUZIONI_SFIDA),
    (config.SLUG_FINE_PARTITA, config.TITOLO_FINE_PARTITA),
])
def test_ogni_frase_ha_la_sua_clip_nel_manifesto(slug, testo):
    """Quello che si vede e quello che si sente non possono divergere."""
    righe = dict(
        r.split(";", 1)
        for r in (config.RADICE / "scripts" / "voci_manifest.csv")
        .read_text(encoding="utf-8").splitlines() if ";" in r
    )
    assert slug in righe, f"{slug} non e' nel manifesto"
    assert righe[slug] == testo.replace("\n", " ")


# --- il layout dei pannelli parlati -------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_pannelli_parlati_stanno_dentro_il_campo(size):
    for fase in ("pronti", "sfida", "vetta"):
        g = gioco(size=size)
        g.fase = fase
        g.presa = g.da_presa = g.a_presa = config.PARETE_PRESE_PER_VETTA
        _reso(g, size)
        campo = g._campo(size)
        if fase == "sfida":
            assert campo.contains(g.sfida_riquadro(campo)), f"{size} {fase}"
        elif fase == "vetta":
            assert campo.contains(g.fumetto_pannello(campo)), f"{size} {fase}"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_fumetto_della_cima_non_copre_i_due_personaggi(size):
    """In cima i due sono il premio di venti prese: un pannello che li coprisse
    nasconderebbe proprio la cosa per cui il bambino ha giocato.

    Si guarda il pannello VERO (`fumetto_pannello`) e non il riquadro in cui il
    corpo si misura: quello e' molto piu' largo, e confrontando lui il test
    diceva "li copre" anche quando a schermo non li sfiorava."""
    for battuta in (0, 1):
        g = gioco(size=size)
        g.fase = "vetta"
        g.battuta = battuta
        g.presa = g.da_presa = g.a_presa = config.PARETE_PRESE_PER_VETTA
        _reso(g, size)
        campo = g._campo(size)
        pannello = g.fumetto_pannello(campo)
        assert not pannello.colliderect(g.programmatore_rect(campo)), f"{size}"
        assert not pannello.colliderect(g.cima_bambino_rect(campo)), f"{size}"
        assert campo.contains(pannello), f"{size}: il fumetto esce dal campo"


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_la_cima_non_lascia_un_vuoto_sopra_il_campo_a_16_9(size):
    """`PARETE_CIMA_IN_CAMPO` e' spinto quasi al suo limite (0,685, misurato
    contro il ~0,688 oltre cui il foglio scalato finisce prima del bordo alto
    del campo): sopra rimarrebbe una fascia vuota (in realta' il fondo
    `parete` gia' dipinto sotto, ma non e' cielo). A 16:9 -- l'unico aspetto a
    cui l'app gira davvero a schermo intero -- non deve succedere. Non a 4:3,
    dove il limite scende (`RISOLUZIONI` include 1024x768 apposta per gli
    altri test, ma qui e' escluso: e' un difetto noto, vedi CLAUDE.md e la
    nota su `PARETE_CIMA_IN_CAMPO` in config.py, della stessa famiglia della
    barra SENTIERO delle marmotte)."""
    g = gioco(size=size)
    g.fase = "vetta"
    g.presa = g.da_presa = g.a_presa = config.PARETE_PRESE_PER_VETTA
    _reso(g, size)
    campo = g._campo(size)
    assert g.cima_rect(campo).top <= campo.top, f"{size}: fascia vuota sopra il campo"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_conto_sta_dentro_la_sua_barra(size):
    g = gioco(size=size)
    g.presa = 20
    _reso(g, size)
    testo, font, sinistra, resto = g.conto_vite(size)
    assert font.size(testo)[0] <= resto.width


# --- i piedi appoggiano sull'appiglio della presa che si tiene -----------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_piedi_appoggiano_sull_appiglio_da_fermo(size):
    """Secondo giro (2 settembre 2026): il primo assetto ancorava le MANI alla
    presa e lasciava i piedi pendere dalla sagoma, ben oltre un passo di scala
    sotto qualunque appiglio -- Riccardo ha bocciato lo scalino aggiunto per
    coprire il buco e ha chiesto di ancorare invece il bambino coi PIEDI
    sull'appiglio gia' disegnato. I piedi devono cadere dentro (o appena sopra)
    il rettangolo dell'appiglio della presa che il bambino tiene, non a meta'
    altezza sua e non sopra la testa."""
    g = gioco(size=size)
    _pronta(g, presa=8)
    _reso(g, size)
    campo = g._campo(size)
    bam = g.bambino_rect(campo)
    appiglio = g.presa_rect(campo, g.presa)
    assert appiglio.top - 4 <= bam.bottom <= appiglio.bottom + 4, (
        f"{size}: i piedi ({bam.bottom}) non cadono sull'appiglio "
        f"({appiglio.top}-{appiglio.bottom})")


def test_le_mani_si_alzano_verso_il_prossimo_appiglio_quando_i_piedi_si_ancorano():
    """Conseguenza attesa dell'ancora ai piedi: le mani (in cima al ritaglio,
    braccia tese) finiscono vicine al bersaglio con la lettera -- il gesto di
    chi sta su un gradino e allunga il braccio al successivo -- e non piu'
    accanto alla presa che gia' tiene."""
    g = gioco()
    _pronta(g, presa=8)
    campo = g._campo(SCHERMO)
    _reso(g, SCHERMO)
    bam = g.bambino_rect(campo)
    bersaglio = g.presa_rect(campo, g.presa_bersaglio())
    presa_attuale = g.presa_rect(campo, g.presa)
    assert abs(bam.top - bersaglio.centery) < abs(bam.top - presa_attuale.centery)


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_le_mani_arrivano_all_appiglio_della_lettera(size):
    """Il motivo per cui il bambino e' stato ingrandito AVVICINANDO l'inquadratura
    (7 novembre 2026, `PARETE_INGRANDIMENTO`) e non da solo: la posa "ferma" ha
    le braccia tese e le mani cadono sull'appiglio con la lettera. Ingrandito da
    solo, del 25%, le mani lo superavano di ~70 px a 1080p e afferravano l'aria.

    Si guardano i PIXEL: la riga piu' alta del bambino che ha inchiostro (le
    mani), non il bordo del ritaglio. Solo a 16:9: a 4:3 il campo e' piu' alto
    rispetto alla larghezza, il bambino (che si scala sull'altezza) cresce piu'
    del passo fra le prese, e le mani superano l'appiglio gia' con l'inquadratura
    di prima -- il caso che non conta, annotato in `note/giochi/parete.md`."""
    for presa in (3, 5, 8, 12):
        g = gioco(size=size)
        _pronta(g, "m", presa=presa)
        _reso(g, size)
        campo = g._campo(size)
        bam = g.bambino_rect(campo)
        mani = bam.top + g._pezzi["ferma"].get_bounding_rect().top
        bersaglio = g.presa_rect(campo, g.presa_bersaglio())
        tolleranza = bersaglio.height // 4
        assert bersaglio.top - tolleranza <= mani <= bersaglio.bottom, (
            f"{size} presa {presa}: mani a y {mani}, appiglio della lettera "
            f"{bersaglio.top}-{bersaglio.bottom}")


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_bambino_e_piu_grande_e_la_lettera_no(size, monkeypatch):
    """L'educatrice, novembre 2026: "il ragazzo sulla parete e' un po' piccolino.
    Si puo' ingrandire senza perdere la grandezza delle lettere?". Si confronta
    con l'inquadratura di prima (ingrandimento 1) cio' che si VEDE: l'altezza
    dell'inchiostro del bambino sulla parete e a terra, e la misura del
    cartellino e della lettera ("m", una delle piu' larghe)."""
    def misura(ingrandimento):
        monkeypatch.setattr(config, "PARETE_INGRANDIMENTO", ingrandimento)
        g = gioco(size=size)
        _pronta(g, "m", presa=5)
        _reso(g, size)
        campo = g._campo(size)
        cartello, img, _ = g.cartello_rect(campo)
        return (g._pezzi["ferma"].get_bounding_rect().height,
                g._pezzi["profilo"].get_bounding_rect().height,
                cartello.size, img.get_size())

    parete_prima, terra_prima, cartello_prima, lettera_prima = misura(1.0)
    parete_ora, terra_ora, cartello_ora, lettera_ora = misura(
        PARETE_INGRANDIMENTO_DI_OGGI)
    assert parete_ora >= 1.2 * parete_prima, (
        f"{size}: sulla parete {parete_ora} px, prima {parete_prima}")
    assert terra_ora >= 1.2 * terra_prima, (
        f"{size}: a terra {terra_ora} px, prima {terra_prima}")
    assert cartello_ora == cartello_prima and lettera_ora == lettera_prima, (
        f"{size}: cartellino {cartello_ora} (prima {cartello_prima}), "
        f"lettera {lettera_ora} (prima {lettera_prima})")
    # Il confronto qui sopra vede solo se la lettera DIPENDE dall'ingrandimento:
    # una lettera rimpicciolita per tutti e due i casi lo passerebbe (collaudato).
    # Quindi anche il corpo di sempre, in numeri: quelli dell'8 settembre 2026 a
    # 16:9 (`note/giochi/parete.md`), e a 4:3 quello che il freno sulla larghezza
    # del campo dava gia' prima dell'inquadratura avvicinata.
    corpo = gioco(size=size)._corpo_lettera(size)
    assert corpo == _CORPO_DI_SEMPRE[size], f"{size}: corpo {corpo}, era {_CORPO_DI_SEMPRE[size]}"


_CORPO_DI_SEMPRE = {(1920, 1080): 216, (1280, 720): 144, (1024, 768): 115}


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_a_terra_il_caschetto_non_tocca_il_primo_appiglio(size):
    """A terra il bambino aspetta proprio SOTTO la prima presa, e con
    l'inquadratura avvicinata (7 novembre 2026) a 4:3 il caschetto le arriva a
    pochi pixel. Si misura l'inchiostro vero della posa di profilo, non il
    ritaglio: la riga piu' alta con un pixel opaco deve stare sotto l'appiglio."""
    g = gioco(size=size)
    _pronta(g, "a", presa=0)
    _reso(g, size)
    campo = g._campo(size)
    testa = g.bambino_rect(campo).top + g._pezzi["profilo"].get_bounding_rect().top
    appiglio = g.presa_rect(campo, 1)
    sotto = appiglio.top + g._pezzi[g._nome_appiglio(1)].get_bounding_rect().bottom
    assert testa > sotto, f"{size}: caschetto a y {testa}, appiglio fino a y {sotto}"


# Letto all'import, prima che un test lo cambi con monkeypatch.
PARETE_INGRANDIMENTO_DI_OGGI = config.PARETE_INGRANDIMENTO


# --- la coda del fumetto in cima distingue i due parlanti ----------------------
def test_la_coda_del_fumetto_in_vetta_ha_una_base_diversa_per_parlante():
    """Bambino (0,40 di campo) e programmatore (0,70) stanno tutti e due a
    destra del fumetto della vetta (0,33): un attacco fisso a un angolo del
    pannello li rende indistinguibili, e la coda sembra sempre puntare al
    programmatore (segnalato da Riccardo, 2 settembre 2026). La base deve
    differire per i due, e cadere piu' vicina a chi parla davvero."""
    g = gioco()
    g.fase = "vetta"
    g.presa = g.da_presa = g.a_presa = config.PARETE_PRESE_PER_VETTA
    campo = g._campo(SCHERMO)

    g.battuta = 0  # il programmatore
    _reso(g, SCHERMO)
    base_prog, _ = g.coda_fumetto(campo)

    g.battuta = 1  # il bambino
    _reso(g, SCHERMO)
    base_bam, _ = g.coda_fumetto(campo)

    assert base_bam != base_prog, "la coda finisce nello stesso punto per tutti e due"
    x_bambino = g.cima_bambino_rect(campo).centerx
    x_programmatore = g.programmatore_rect(campo).centerx
    assert abs(base_bam - x_bambino) < abs(base_bam - x_programmatore), (
        "la coda della battuta del bambino resta piu' vicina al programmatore")


# --- la nuvola d'angolo: spostata, non solo ricolorata --------------------------
def test_l_angolo_dov_era_la_nuvola_e_tornato_cielo_pulito():
    """Tre nuvole nel ricalco, ma solo due sono aree CHIUSE: la terza sfiorava
    il bordo sinistro del foglio (misurata: trasparente da y=114 a y=341 su un
    raster 2752x1536), quindi `chiudi_fori` la lasciava apposta trasparente --
    tocca il bordo, per lei e' sfondo. Era la stessa trappola di `pascolo.svg`
    (1 settembre 2026, vedi note/giochi.md): prima il fondo di `su_fondo` per
    quella nuvola era `nido_cielo` invece di `neve`, e restava azzurra. Ma
    anche bianca restava incollata nell'angolo e tagliata a meta' -- Riccardo
    ha chiesto di spostarla, non solo ricolorarla (2 settembre 2026, terzo
    giro). Il suo posto adesso deve tornare cielo pulito, non una macchia."""
    g = gioco()
    _reso(g)
    img = g._pezzi["cima"]
    fy = (114 + 341) / 2 / 1536
    colore = img.get_at((2, int(img.get_height() * fy)))[:3]
    P = tema.PALETTE_GIOCO
    assert _distanza(colore, P["nido_cielo"]) < 10, (
        f"l'angolo dov'era la nuvola e' {colore}, non e' tornato cielo pulito")


def test_la_nuvola_spostata_e_bianca_e_non_sconfina():
    """La copia arrivata nel cielo libero a destra delle cime lontane deve
    restare bianca (non trascinarsi dietro il colore del cielo sottostante)
    e stare dentro il foglio."""
    g = gioco()
    _reso(g)
    img = g._pezzi["cima"]
    P = tema.PALETTE_GIOCO
    centro = parete._NUVOLA_DESTINAZIONE.center
    fx, fy = centro[0] / 2752, centro[1] / 1536
    colore = img.get_at((int(img.get_width() * fx), int(img.get_height() * fy)))[:3]
    assert _distanza(colore, P["neve"]) < 10, (
        f"la nuvola spostata e' {colore}, non e' bianca")
    assert parete._NUVOLA_DESTINAZIONE.right <= parete._FOGLIO_CIMA_MISURA[0], (
        "la nuvola spostata sconfina fuori dal foglio")


# --- la geometria della parete -------------------------------------------------
def test_le_prese_salgono_dal_terreno_alla_cima():
    assert parete.y_presa(0) == pytest.approx(parete.y_terreno())
    for presa in range(config.PARETE_PRESE_PER_VETTA):
        assert parete.y_presa(presa + 1) < parete.y_presa(presa), "si sale"
    ultima = parete.y_presa(config.PARETE_PRESE_PER_VETTA)
    assert ultima == pytest.approx(parete.y_bordo() + config.PARETE_ULTIMA_SOTTO_BORDO)
    assert ultima > parete.y_bordo(), "l'ultima presa sta SOTTO il bordo, non sopra"


def test_i_quattro_fogli_sono_impilati_senza_buchi_e_senza_sovrapposizioni():
    """Un buco fra due fogli mostrerebbe il fondo del campo, una sovrapposizione
    taglierebbe un pezzo di disegno: in tutti e due i casi la giuntura si vede."""
    quote = [parete.cima_foglio(n) for n in config.PARETE_FOGLI]
    for nome, cima in zip(config.PARETE_FOGLI, quote):
        sotto = cima + parete._alto_foglio(nome)
        vicini = [q for q in quote if q > cima]
        if vicini:
            assert min(vicini) == pytest.approx(sotto)
    assert parete.altezza_parete() == pytest.approx(
        sum(parete._alto_foglio(n) for n in config.PARETE_FOGLI))


def test_c_e_una_cengia_per_ogni_giuntura():
    """Le cenge non sono decorazione: sono cio' che rende le tre giunture
    indistinguibili dagli altri stacchi fra strati di roccia. Una in meno e una
    giuntura resta nuda, e non fa cadere niente."""
    assert len(parete.giunture()) == len(config.PARETE_FOGLI) - 1
    assert len(parete._CENGE) >= len(parete.giunture())


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_telecamera_non_esce_mai_dalla_parete(size):
    campo = PiccoloArrampicatore(AppFinta(size=size), 4)._campo(size)
    alto = campo.height / PiccoloArrampicatore.unita(campo)
    for presa in range(0, config.PARETE_PRESE_PER_VETTA + 1):
        y = parete.scorrimento(presa, alto)
        assert 0.0 <= y <= parete.altezza_parete() - alto + 1e-9, f"{size} presa {presa}"


def test_le_quattro_pose_di_spalle_hanno_lo_stesso_ritaglio():
    """Ancorate sul centro del sacchetto della magnesite e tutte della stessa
    misura: e' quello che tiene ferma la sagoma fra una posa e l'altra. Con i
    rettangoli grezzi dello script il bambino scivolava a ogni fotogramma (stesso
    problema gia' risolto in `giochi/silvia.py::_RITAGLI_PASSI`)."""
    misure = {parete._RITAGLI_BAMBINO[n][2:]
              for n in ("ferma", "sale_dx", "sale_sx", "scivola")}
    assert len(misure) == 1, f"quattro misure diverse: {misure}"


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_il_sacchetto_sta_nello_stesso_punto_in_tutte_le_pose_di_spalle(size):
    """Stessa misura non basta: il ritaglio deve anche essere CENTRATO sul
    sacchetto, se no il bambino scivola lo stesso fra una posa e l'altra. Si
    guarda dove finisce davvero il sacchetto nei pezzi gia' scalati e lo si
    confronta con `_ANCORA_SPALLE` portata alla stessa scala; due pixel di
    tolleranza per i bordi di `smoothscale`."""
    g = gioco(size=size)
    _reso(g, size)
    largo, alto = parete._RITAGLI_BAMBINO["ferma"][2:]
    for nome in ("ferma", "sale_dx", "sale_sx", "scivola"):
        img = g._pezzi[nome]
        atteso = (parete._ANCORA_SPALLE[0] * img.get_width() / largo,
                  parete._ANCORA_SPALLE[1] * img.get_height() / alto)
        _, _, sacchetto = _corpo(img)
        assert abs(sacchetto.centerx - atteso[0]) <= 2 and abs(sacchetto.centery - atteso[1]) <= 2, (
            f"{size} {nome}: sacchetto a {sacchetto.center}, ancora a {atteso}")


# --- niente movimento continuo -------------------------------------------------
def test_la_scena_non_ha_nessun_movimento_continuo():
    """WCAG 2.3.1 e la redline del progetto: da fermi la schermata e' identica a
    se stessa. Qui il rischio e' reale, perche' e' l'unico gioco in cui il fondo
    puo' scorrere -- e deve farlo SOLO durante un movimento."""
    g = gioco()
    _pronta(g, "a", presa=6)
    prima = _reso(g)
    for _ in range(10):
        g.aggiorna(0.016)
    dopo = _reso(g)
    assert pygame.image.tobytes(prima, "RGB") == pygame.image.tobytes(dopo, "RGB")


def test_gli_asset_si_preparano_una_volta_sola():
    g = gioco()
    _reso(g)
    prima = g._pezzi
    _reso(g)
    assert g._pezzi is prima


@pytest.mark.parametrize("fase", ["intro", "pronti", "gioca", "vetta", "sfida", "finito"])
def test_disegna_in_ogni_fase(fase):
    g = gioco()
    g.fase = fase
    g.presa = g.da_presa = g.a_presa = 20 if fase == "vetta" else 4
    _reso(g)


# --- la palette e le schegge del ricalco --------------------------------------
_ALLARGAMENTO_MAX = 12
_VICINE_NEL_RICALCO = 30


@pytest.mark.parametrize("nome,ruoli", _FOGLI_ROCCIA + [
    ("arrampicatore", parete._RUOLI_BAMBINO)])
def test_la_palette_non_accende_le_schegge_del_ricalco(nome, ruoli):
    """Due tinte che il ricalco tiene vicine hanno schegge l'una dentro l'altra:
    invisibili finche' i loro ruoli restano vicini, tutte accese se la palette li
    manda lontani. Si guardano le DISTANZE, che sono la causa, non l'immagine.

    Qui i fogli sono SETTE, ed e' il caso peggiore mai avuto nel progetto: sei
    sono grigi di roccia, cioe' tinte tutte vicine fra loro."""
    P = tema.PALETTE_GIOCO
    voci = [(esa, _rgb(esa), P[ruolo]) for esa, ruolo in ruoli.items()]
    colpevoli = []
    for i, (esa1, ricalco1, palette1) in enumerate(voci):
        for esa2, ricalco2, palette2 in voci[i + 1:]:
            vicine = _distanza(ricalco1, ricalco2)
            if vicine >= _VICINE_NEL_RICALCO:
                continue
            lontane = _distanza(palette1, palette2)
            if lontane - vicine > _ALLARGAMENTO_MAX:
                colpevoli.append(
                    f"{esa1} e {esa2}: nel ricalco {vicine:.0f}, in palette {lontane:.0f}")
    assert not colpevoli, f"{nome}: " + "; ".join(colpevoli)


def test_l_arrampicatore_non_ha_gli_anelli_lungo_i_contorni():
    """"Il piccolo arrampicatore mi sembra un po' sfuocato" (Riccardo, 7 novembre
    2026). Il primo ricalco veniva da un JPEG a 1375x768 e Inkscape aveva preso per
    colori veri gli aloni lungo le linee nere: ogni contorno aveva un anello di
    capelli o di grigio, spezzato in migliaia di pezzetti. Rimpicciolito nel gioco,
    l'anello si mescola al nero e il disegno sembra sfocato. Non fa cadere niente.

    Si contano i pezzetti sotto i 50 px di ogni tinta tranne il nero, sul foglio
    reso a 2750x1536 nelle sue tinte: erano ~8900 nel ricalco vecchio, sono ~190 in
    quello rifatto dall'immagine pulita (`Mock Giochi/Prototipi Parete/
    arrampicatore_pulito.py` + `vettorializza.py`)."""
    img = pygame.image.load_sized_svg(
        str(config.CARTELLA_GRAFICA / parete._FOGLIO_BAMBINO), parete._FOGLIO_BAMBINO_MISURA)
    pezzetti = {}
    for esa in parete._RUOLI_BAMBINO:
        if parete._RUOLI_BAMBINO[esa] == "tratto":
            continue
        m = pygame.mask.from_threshold(img, pygame.Color(esa), (6, 6, 6, 255))
        pezzetti[esa] = len(m.connected_components()) - len(m.connected_components(50))
    assert sum(pezzetti.values()) < 500, f"anelli lungo i contorni: {pezzetti}"


def test_la_roccia_dei_sei_fogli_finisce_tutta_sullo_STESSO_ruolo():
    """E' cio' che rende invisibili le tre giunture, ed e' la sola cosa che le
    tiene insieme: la roccia dominante dei sei ricalchi sta entro ~7 punti, e
    mandandola tutta su `parete` diventa lo stesso identico grigio.

    Se un giorno qualcuno dara' a un foglio un grigio suo -- per far "risaltare"
    la fascia alta, per esempio -- le giunture si accenderanno tutte e non cadra'
    niente. Deve cadere questo."""
    for nome, ruoli in _FOGLI_ROCCIA:
        assert "parete" in ruoli.values(), f"{nome} non usa il ruolo `parete`"


@pytest.mark.parametrize("nome,ruoli", _FOGLI_ROCCIA + [
    ("arrampicatore", parete._RUOLI_BAMBINO)])
def test_ogni_tinta_di_ogni_foglio_ha_un_ruolo(nome, ruoli):
    """Un `fill` senza ruolo non fa cadere niente: tiene il colore del disegno, e
    in palette monocromatica diventa una macchia colorata."""
    testo = (config.CARTELLA_GRAFICA / f"{nome}.svg").read_text(encoding="utf-8")
    dichiarati = {c.lower() for c in _FILL.findall(testo)}
    assert dichiarati <= set(ruoli), f"{nome}: senza ruolo {sorted(dichiarati - set(ruoli))}"
    for ruolo in ruoli.values():
        assert ruolo in tema.PALETTE_GIOCO


# I satelliti che tengono un ruolo proprio sono RICAVATI col delta del ricalco,
# non scelti: e' quello che conserva le distanze. Fonderli sull'ancora sarebbe
# stato piu' corto e sbagliato -- fondere azzera una distanza e ne allarga
# un'altra, e su `#9b9385` succedeva davvero.
_RICAVATE = [
    ("parete", "#827a6d", "#8a8579", "parete_costola"),
    ("parete_chiara", "#a8a092", "#9b9385", "parete_chiara_scura"),
    ("parete_chiara", "#a39c8c", "#aca494", "parete_placca"),
    ("parete_scura", "#5a5247", "#382d22", "parete_ombra"),
]


@pytest.mark.parametrize("ancora,tinta_ancora,tinta,ruolo", _RICAVATE)
def test_i_valori_ricavati_tengono_il_delta_del_ricalco(ancora, tinta_ancora, tinta, ruolo):
    P = tema.PALETTE_GIOCO
    delta = tuple(a - b for a, b in zip(_rgb(tinta), _rgb(tinta_ancora)))
    atteso = tuple(v + d for v, d in zip(P[ancora], delta))
    assert P[ruolo] == atteso


def test_la_card_usa_la_palette_delle_illustrazioni_e_mappa_tutto_il_foglio():
    """La card sta nella schermata di scelta, che ha la palette ADATTIVA: i suoi
    ruoli sono altri, e vanno mappate anche le tinte fuori dal ritaglio."""
    ricetta = scena_scelta_gioco._CARD_DEDICATE[parete.CARD_GIOCO]
    P = tema.palette_illustrazione()
    for ruolo in ricetta["ruoli"].values():
        assert ruolo in P, f"la card chiede il ruolo {ruolo}, che non esiste"
    testo = (config.CARTELLA_GRAFICA / ricetta["foglio"]).read_text(encoding="utf-8")
    dichiarati = {c.lower() for c in _FILL.findall(testo)}
    assert dichiarati <= set(ricetta["ruoli"])
    # ed e' la posa del TRIONFO, quella con le braccia alzate (scelta di Riccardo)
    assert ricetta["ritaglio"] == parete._RITAGLI_BAMBINO["trionfo"]


# --- il titolo nell'intestazione (pacchetto 8 del piano di ottobre) ----------
@pytest.mark.parametrize("id_font", config.FONT_IDS)
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1024, 768)])
def test_il_titolo_si_ferma_prima_del_badge_punti(size, id_font):
    """A 1024x768, e con i caratteri piu' larghi, il titolo finiva sotto il badge
    PUNTI: partiva da 0,24 della larghezza con un corpo fisso. Ora scende quanto
    basta. Tre cifre di punteggio sono il caso peggiore: il badge si allarga."""
    tema.applica_font(id_font)
    try:
        g = gioco(size=size)
        g.punteggio = 999
        _, titolo, badge = g.intestazione(size)
        assert titolo.right <= badge.left, (titolo, badge)
    finally:
        tema.applica_font(config.FONT_IDS[0])


def test_dove_il_titolo_ci_sta_tiene_il_corpo_di_sempre():
    """Il freno entra solo dove serve: a 1920x1080 col carattere di default il
    titolo ha lo stesso corpo degli altri nove giochi."""
    g = gioco(size=(1920, 1080))
    font, _, _ = g.intestazione((1920, 1080))
    assert font is g.app.font_corpo
