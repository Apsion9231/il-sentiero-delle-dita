"""Test del gioco "Il maglione del pastore" (settimo minigioco, 1 settembre 2026).

Cosa si collauda qui: le cose che NON farebbero cadere niente da sole.

- **Il confronto dell'input**: e' scritto una volta per gioco e niente tiene
  allineati i sette. E' cosi' che le marmotte hanno potuto divergere in silenzio
  (abbassavano il caso da un lato solo, e dalla lezione 7 in poi un terzo dei
  bersagli era impossibile da prendere). CLAUDE.md avverte che la trappola si
  ripresenta proprio al settimo: qui il confronto e' ESATTO, maiuscola compresa.
- **La FILA**, che e' la meccanica propria di questo gioco: in scena ci sono
  sempre due pecore, la lettera ce l'ha solo la prima, e quando la prima esce la
  seconda avanza al suo posto. Riccardo l'ha ripetuto due volte, ed e' l'unica
  cosa che nessun altro gioco fa.
- **Il bersaglio sta FERMO**: il cartellino si accende solo a fila ferma e si
  spegne mentre le pecore scorrono. E' la correzione che ha fatto rifare il gioco
  dell'aquila.
- **Il record salvato al TRAGUARDO** e non solo a vite finite: Esc lo intercetta
  `main.py` prima delle scene, quindi senza questo salvataggio uscire dalla
  schermata della sfida butterebbe via il punteggio. E' una richiesta esplicita.
- **La sfida**: non ricarica le vite, non azzera il punteggio, accorcia i tempi e
  NON persiste la velocita' scelta dall'educatrice.
- **Il layout**: il cartellino resta dentro il campo e non finisce addosso al
  pastore, le due versioni del pastore hanno la stessa base, e il conto sta dentro
  la sua barra. Niente di tutto questo fa cadere qualcosa: si vedrebbe solo
  aprendo l'app.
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
from giochi import pastore
from giochi.pastore import TosaturaPastore
from ui import scena_scelta_gioco, tema

SCHERMO = (1280, 720)
RISOLUZIONI = [(1920, 1080), (1280, 720)]
# I `fill` dichiarati dentro un SVG di Inkscape: servono al test che controlla
# che nessuna tinta sia rimasta senza ruolo.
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
        self.font_titolo = tema.crea_font(tema.px_da_frazione(altezza, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(altezza, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_PICCOLO))

    def salva_profilo_attivo(self) -> None:
        self.salvataggi += 1


def gioco(numero: int = 4, profilo=None, size=SCHERMO) -> TosaturaPastore:
    """Un gioco gia' AVVIATO, con la fila piena: quasi tutti i test collaudano la
    partita, non le due schermate parlate che la precedono."""
    g = TosaturaPastore(AppFinta(profilo, size), numero)
    g.fase = "gioca"
    g._riempi_fila()
    return g


def _pronta(g: TosaturaPastore, carattere: str = "a") -> None:
    """Fila ferma, lettera leggibile sulla prima pecora."""
    g.fase_fila = "ferma"
    g.carattere = carattere
    g.eta = 0.0
    g.attesa = 0.0


def _giro(g: TosaturaPastore) -> None:
    """Porta a termine reazione e scorrimento: la fila torna ferma e piena."""
    for _ in range(200):
        if g.fase != "gioca" or (g.attesa <= 0 and g.fase_fila == "ferma"):
            return
        g.aggiorna(0.05)


def _reso(g: TosaturaPastore, size=SCHERMO) -> pygame.Surface:
    superficie = pygame.Surface(size)
    g.disegna(superficie)
    return superficie


# --- il confronto dell'input --------------------------------------------------
def test_la_lettera_giusta_tosa_la_pecora():
    g = gioco()
    _pronta(g, "a")
    prima = g.fila[0]
    g._digita("a")
    assert g.tosate == 1
    assert prima["tosata"] is True
    assert g.vite == config.PASTORE_VITE
    assert g.punteggio > 0


def test_la_lettera_sbagliata_costa_una_vita_e_fa_scappare_la_pecora():
    g = gioco()
    _pronta(g, "a")
    g._digita("z")
    assert g.tosate == 0
    assert g.vite == config.PASTORE_VITE - 1
    # La pecora se ne va: al contrario di lupo, aquila e pesca la lettera NON
    # resta li' da riprovare (e' come l'ha descritto Riccardo).
    assert g.fase_fila == "esce"
    assert g.carattere is None


@pytest.mark.parametrize("bersaglio,premuto", [("A", "a"), ("a", "A")])
def test_il_confronto_e_esatto_maiuscola_compresa(bersaglio, premuto):
    """Una lettera maiuscola e' un tasto che si preme col MAIUSC, non una lettera
    scritta in un altro modo: vale nei due versi. E' la trappola che al settimo
    gioco CLAUDE.md dice di aspettarsi."""
    g = gioco()
    _pronta(g, bersaglio)
    g._digita(premuto)
    assert g.tosate == 0
    assert g.vite == config.PASTORE_VITE - 1


def test_la_barra_spazio_non_e_una_lettera_sbagliata():
    g = gioco()
    _pronta(g, "a")
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert g.vite == config.PASTORE_VITE
    assert g.carattere == "a"


def test_mentre_la_fila_scorre_i_tasti_non_contano():
    g = gioco()
    _pronta(g, "a")
    g._fai_scorrere()
    g._digita("a")
    assert g.tosate == 0
    assert g.vite == config.PASTORE_VITE


# --- il tempo che resta (invisibile) ------------------------------------------
def test_lo_scaduto_fa_scappare_la_pecora_e_costa_una_vita():
    g = gioco()
    _pronta(g, "a")
    g.aggiorna(g._preset()["tempo_visibile_s"] + 0.1)
    assert g.vite == config.PASTORE_VITE - 1
    assert g.carattere is None


def test_il_tempo_scorre_solo_a_pecora_ferma():
    g = gioco()
    _pronta(g, "a")
    g._fai_scorrere()
    g.aggiorna(0.05)
    assert g.eta == 0.0


# --- la fila: la meccanica propria di questo gioco ----------------------------
def test_in_scena_ci_sono_sempre_due_pecore():
    g = gioco()
    assert len(g.fila) == 2
    _pronta(g, "a")
    g._digita("a")            # tosata
    _giro(g)
    assert len(g.fila) == 2
    _pronta(g, "a")
    g._digita("z")            # scappata
    _giro(g)
    assert len(g.fila) == 2
    for _ in range(10):
        _pronta(g, "a")
        g._digita("a")
        _giro(g)
        assert len(g.fila) == 2, "la fila deve restare piena giro dopo giro"


def test_la_lettera_sta_solo_sulla_prima():
    """Il cartellino nasce sopra la PRIMA della fila e non sopra la seconda."""
    g = gioco()
    _pronta(g, "a")
    campo = g._campo(SCHERMO)
    _reso(g)                                    # prepara gli asset
    cartello, _, _ = g._rettangolo_cartello(campo)
    prima = g.pecora_rect(campo, g.fila[0])
    seconda = g.pecora_rect(campo, g.fila[1])
    assert abs(cartello.centerx - prima.centerx) < abs(cartello.centerx - seconda.centerx)
    assert g.prima_pecora() is g.fila[0]


def test_quando_la_prima_esce_la_seconda_avanza_al_suo_posto():
    g = gioco()
    _pronta(g, "a")
    prima, seconda = g.fila[0], g.fila[1]
    g._digita("z")                              # la prima scappa
    _giro(g)
    assert g.fila[0] is seconda, "la seconda deve diventare la prima"
    assert prima not in g.fila, "la pecora uscita non resta in scena"
    assert g.fila[0]["a"] == 0 and g.fila[1]["a"] == 1
    # e la lettera si e' riaccesa solo adesso, a fila ferma
    assert g.fase_fila == "ferma"
    assert g.carattere is not None


def test_la_pecora_tosata_resta_ferma_prima_di_uscire():
    """Il premio si deve vedere: la pecora si mostra tosata SUL POSTO, e solo dopo
    la fila si muove."""
    g = gioco()
    _pronta(g, "a")
    campo = g._campo(SCHERMO)
    _reso(g)
    dove = g.pecora_rect(campo, g.fila[0]).centerx
    g._digita("a")
    assert g.fase_fila == "ferma"
    assert g.attesa > 0
    assert g.pecora_rect(campo, g.fila[0]).centerx == dove


# --- il cartellino ------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_resta_dentro_il_campo(size):
    g = gioco(size=size)
    _pronta(g, "m")
    _reso(g, size)
    campo = g._campo(size)
    cartello, _, _ = g._rettangolo_cartello(campo)
    assert campo.contains(cartello)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_non_copre_il_pastore(size):
    """Il pastore dice col disegno cosa sta succedendo: la lettera non gli va
    addosso."""
    g = gioco(size=size)
    _pronta(g, "m")
    _reso(g, size)
    campo = g._campo(size)
    cartello, _, _ = g._rettangolo_cartello(campo)
    assert not cartello.colliderect(g.pastore_rect(campo))


def test_il_cartellino_si_vede_solo_a_fila_ferma():
    """Misurato sulla RESA, non sui conti: si contano i pixel color cartellino
    dentro il campo nei due stati.

    L'ultimo pezzo forza a mano uno stato che il gioco oggi non produce -- lettera
    accesa MENTRE la fila scorre -- ed e' la parte che conta davvero. Senza,
    questo test non collauderebbe niente: `_fai_scorrere` azzera gia' la lettera,
    quindi il cartellino sparirebbe comunque anche togliendo la guardia sulla
    fase, e il test reggerebbe a un guasto vero. Scoperto provando a romperlo.
    """
    P = tema.PALETTE_GIOCO
    g = gioco()
    _pronta(g, "m")

    def quanti():
        superficie = _reso(g)
        campo = g._campo(SCHERMO)
        return sum(superficie.get_at((x, y))[:3] == P["cartello"]
                   for x in range(campo.left, campo.right, 3)
                   for y in range(campo.top, campo.bottom, 3))

    assert quanti() > 0, "a fila ferma il cartellino si deve vedere"
    g._fai_scorrere()
    assert quanti() == 0, "mentre la fila scorre la lettera non si legge"
    # La guardia da sola: se un domani la lettera restasse accesa durante lo
    # scorrimento (e' quello che fanno lupo e aquila, che il bersaglio non lo
    # tolgono), il cartellino non deve comparire lo stesso.
    g.carattere = "m"
    g.fase_fila = "esce"
    assert quanti() == 0, "una lettera su una pecora che si sposta non si legge"


# --- il traguardo e la sfida --------------------------------------------------
def _porta_al_traguardo(g: TosaturaPastore) -> None:
    g.tosate = config.PASTORE_PECORE_PER_MAGLIONE - 1
    _pronta(g, "a")
    g._digita("a")
    _giro(g)


def test_a_venti_pecore_arriva_il_maglione():
    g = gioco()
    _porta_al_traguardo(g)
    assert g.fase == "maglione"
    assert g.maglioni == 1
    assert g._posa_pastore() == "maglione"
    assert g.app.suoni.annunci[-1] == (config.PASTORE_SLUG_MAGLIONE,)


def test_il_record_e_gia_salvato_quando_appare_la_sfida():
    """Esc lo intercetta `main.py` PRIMA delle scene: se il punteggio andasse nel
    profilo solo a vite finite, uscire dalla schermata della sfida lo butterebbe
    via. Riccardo ha chiesto il contrario."""
    profilo = profili.Profilo(nome="Emi", avatar="marmotta")
    g = gioco(numero=3, profilo=profilo)
    _porta_al_traguardo(g)
    assert profilo.stato_lezione(3).record(pastore.NOME_GIOCO) == g.punteggio > 0
    assert g.app.salvataggi >= 1


def test_la_sfida_non_ricarica_le_vite_e_non_azzera_il_punteggio():
    g = gioco()
    g.vite = 2
    _porta_al_traguardo(g)
    punti = g.punteggio
    g._vai_a_sfida()
    g._riparti()
    assert g.fase == "gioca"
    assert g.vite == 2, "le vite non si ricaricano mai"
    assert g.punteggio == punti, "il punteggio continua da dov'era"
    assert g.tosate == 0, "il conto delle pecore riparte"
    assert len(g.fila) == 2


def test_la_sfida_sale_di_un_gradino_della_scala():
    """Un GRADINO, non una limatura percentuale. Il primo assetto accorciava i
    tempi del 15 % lasciando il pulsante fermo su "Medio": Riccardo l'ha provato e
    l'ha letto come "la velocita' non aumenta", ed era una lettura giusta."""
    g = gioco()
    g.velocita = "medio"
    prima = g._preset()["tempo_visibile_s"]
    g._riparti()
    assert g.velocita == "veloce"
    assert g._preset()["tempo_visibile_s"] == config.PASTORE_VELOCITA["veloce"]["tempo_visibile_s"]
    assert g._preset()["tempo_visibile_s"] < prima


def test_la_sfida_si_vede_e_si_sente():
    """La salita ha due segnali, come nel lupo e in Silvia: il pulsante acceso si
    sposta e la voce dice la velocita' nuova. Senza, il bambino non ha modo di
    sapere che qualcosa e' cambiato -- ed e' esattamente il difetto di partenza."""
    g = gioco()
    # Le due velocita' vanno tenute DIVERSE, o il test passa per coincidenza:
    # con tutte e due su "medio" un `_nome_velocita` che legge le impostazioni
    # invece della partita darebbe la stessa risposta giusta. Scoperto provando a
    # romperlo -- era l'unico dei sei guasti che non faceva cadere niente.
    g.app.impostazioni.velocita_gioco = "veloce"
    g.velocita = "lento"
    g.app.suoni.annunci.clear()
    g._riparti()
    assert g._nome_velocita() == "medio", "il pulsante acceso deve spostarsi"
    assert ("medio",) in g.app.suoni.annunci, "la velocita' nuova va detta a voce"
    assert g._punti_pecora() == config.PASTORE_PUNTI_PECORA["medio"], (
        "piu' veloce vale di piu': i punti seguono la velocita' in corso")


def test_arrivati_a_veloce_la_scala_finisce_ma_le_tornate_no():
    """Correzione che Riccardo aveva gia' chiesto sul lupo e che vale su Silvia."""
    g = gioco()
    g.velocita = "veloce"
    g._riparti()
    assert g.velocita == "veloce"
    assert g.fase == "gioca"
    assert len(g.fila) == 2


def test_la_sfida_non_persiste_la_velocita_dell_educatrice():
    """La salita sta DENTRO la partita: il preset scelto in Impostazioni non si
    tocca, o la partita successiva -- e ogni altro gioco -- ripartirebbe veloce."""
    g = gioco()
    scelta = g.app.impostazioni.velocita_gioco
    _porta_al_traguardo(g)
    g._vai_a_sfida()
    g._riparti()
    assert g._nome_velocita() != scelta, "in partita la velocita' e' salita"
    assert g.app.impostazioni.velocita_gioco == scelta, "ma nelle impostazioni no"


def test_il_pulsante_dell_educatrice_invece_si_salva():
    """L'altro verso della stessa regola: il cambio chiesto coi tre pulsanti e' una
    scelta dell'educatrice e va ricordata."""
    g = gioco()
    g._imposta_velocita("lento")
    assert g.velocita == "lento"
    assert g.app.impostazioni.velocita_gioco == "lento"


# --- la fine ------------------------------------------------------------------
def test_la_partita_finisce_quando_finiscono_le_vite():
    g = gioco()
    for _ in range(config.PASTORE_VITE):
        _pronta(g, "a")
        g._digita("z")
        _giro(g)
    assert g.vite == 0
    assert g.fase == "finito"


def test_alla_fine_il_record_va_nel_profilo():
    profilo = profili.Profilo(nome="Emi", avatar="marmotta")
    g = gioco(numero=3, profilo=profilo)
    g.punteggio = 7
    g._finisci()
    assert profilo.stato_lezione(3).record(pastore.NOME_GIOCO) == 7
    assert g.app.salvataggi == 1


def test_il_pastore_col_maglione_solo_se_se_l_e_guadagnato():
    """Mostrarlo col maglione senza le venti pecore sarebbe raccontare una cosa
    che non e' successa."""
    g = gioco()
    assert g._posa_pastore() == "canottiera"
    g.maglioni = 1
    assert g._posa_pastore() == "maglione"


# --- il pool ------------------------------------------------------------------
def test_il_pool_viene_dalla_lezione_e_cresce_con_lei():
    """Il gioco si adatta alla lezione da solo: e' `caratteri_fino_a`, che e'
    cumulativa, e nessun gioco deve avere una lista sua."""
    lezioni = carica_lezioni()
    for numero in (1, 4, 8, 15):
        g = TosaturaPastore(AppFinta(), numero)
        assert set(g.pool) == set(lezioni.caratteri_fino_a(numero))
    piccolo = TosaturaPastore(AppFinta(), 1)
    grande = TosaturaPastore(AppFinta(), 15)
    assert set(piccolo.pool) < set(grande.pool)


# --- la palette e le schegge del ricalco --------------------------------------
_ALLARGAMENTO_MAX = 12
_VICINE_NEL_RICALCO = 30


def _rgb(esa: str) -> tuple[int, int, int]:
    return (int(esa[1:3], 16), int(esa[3:5], 16), int(esa[5:7], 16))


def _distanza(a, b) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


@pytest.mark.parametrize("nome,ruoli", [
    ("pascolo", pastore._RUOLI_SCENA),
    ("pastore", pastore._RUOLI_PASTORE),
    ("pecore", pastore._RUOLI_PECORE),
])
def test_la_palette_non_accende_le_schegge_del_ricalco(nome, ruoli):
    """Due tinte che il ricalco tiene vicine hanno schegge l'una dentro l'altra:
    invisibili finche' i loro ruoli restano vicini, tutte accese se la palette li
    manda lontani. Si guardano le DISTANZE, che sono la causa, non l'immagine."""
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


# I verdi del pascolo sono una TRASLAZIONE del ricalco su `terra`, non quattro
# scelte: qui si verifica che ogni passo tenga il delta del ricalco rispetto alla
# sua ancora. `pastore_sgabello` e' l'altro valore ricavato del gioco.
_RICAVATE = [
    ("terra", "#55ab67", "#429762", "pastore_collina"),
    ("terra", "#55ab67", "#3b886b", "pastore_monte"),
    ("terra", "#55ab67", "#3c905e", "pastore_monte_erba"),
    ("terra", "#55ab67", "#29565b", "pastore_cresta"),
    ("terra", "#55ab67", "#516934", "pastore_cespuglio"),
    ("terra", "#55ab67", "#4e5d52", "pastore_cespuglio_scuro"),
    ("pastore_maglione", "#83542a", "#754f2c", "pastore_sgabello"),
]


@pytest.mark.parametrize("ancora,tinta_ancora,tinta,ruolo", _RICAVATE)
def test_i_valori_ricavati_tengono_il_delta_del_ricalco(ancora, tinta_ancora, tinta, ruolo):
    P = tema.PALETTE_GIOCO
    delta = tuple(a - b for a, b in zip(_rgb(tinta), _rgb(tinta_ancora)))
    atteso = tuple(v + d for v, d in zip(P[ancora], delta))
    assert P[ruolo] == atteso


@pytest.mark.parametrize("nome,ruoli", [
    ("pascolo", pastore._RUOLI_SCENA),
    ("pastore", pastore._RUOLI_PASTORE),
    ("pecore", pastore._RUOLI_PECORE),
])
def test_ogni_tinta_dei_tre_fogli_ha_un_ruolo(nome, ruoli):
    """Un `fill` senza ruolo non fa cadere niente: tiene il colore del disegno."""
    testo = (config.CARTELLA_GRAFICA / f"{nome}.svg").read_text(encoding="utf-8")
    dichiarati = {c.lower() for c in _FILL.findall(testo)}
    assert dichiarati <= set(ruoli), f"{nome}: senza ruolo {sorted(dichiarati - set(ruoli))}"
    for ruolo in ruoli.values():
        assert ruolo in tema.PALETTE_GIOCO


def test_la_card_usa_la_palette_delle_illustrazioni_e_mappa_tutto_il_foglio():
    """La card sta nella schermata di scelta, che ha la palette ADATTIVA: i suoi
    ruoli sono altri, e vanno mappate anche le tinte fuori dal ritaglio."""
    ricetta = scena_scelta_gioco._CARD_DEDICATE[pastore.CARD_GIOCO]
    P = tema.palette_illustrazione()
    for ruolo in ricetta["ruoli"].values():
        assert ruolo in P, f"la card chiede il ruolo {ruolo}, che non esiste"
    testo = (config.CARTELLA_GRAFICA / ricetta["foglio"]).read_text(encoding="utf-8")
    dichiarati = {c.lower() for c in _FILL.findall(testo)}
    assert dichiarati <= set(ricetta["ruoli"])
    # ed e' la pecora INTERA, non quella tosata (richiesta di Riccardo)
    assert ricetta["ritaglio"] == pastore._RITAGLI_PECORE["intera"]


# --- asset e layout -----------------------------------------------------------
def test_le_pecore_guardano_il_pastore():
    """Nel ricalco guardano a destra e il pastore sta a sinistra: gli mostravano
    la coda (segnalato da Riccardo). Si misura sull'OCCHIO, che dice da che parte
    sta la testa senza doverlo dedurre.

    L'occhio e' l'unico bianco NEUTRO della sagoma: `chiudi_fori` lo riempie di
    (255,255,255) mentre la lana e' avorio (247,244,236), coi canali sbilanciati
    di 11. Non si cerca il bianco pieno esatto perche' la scalatura lo sfuma a
    253: si cerca un grigio chiarissimo e neutro, che l'avorio non e' mai.
    """
    g = gioco()
    _reso(g)
    for nome in ("intera", "tosata"):
        img = g._pezzi[nome]
        occhio = [x for x in range(img.get_width())
                  for y in range(img.get_height())
                  if (p := img.get_at((x, y)))[3] > 200
                  and min(p[:3]) >= 250 and max(p[:3]) - min(p[:3]) <= 3]
        assert occhio, f"{nome}: l'occhio non si trova, la misura non vale piu'"
        assert sum(occhio) / len(occhio) < img.get_width() / 2, (
            f"la pecora '{nome}' guarda dalla parte opposta al pastore")


def test_la_scena_non_ha_nessuna_trasparenza():
    """Il pascolo e' a PIENO FOGLIO: ogni pixel trasparente e' un bianco tolto dal
    "Rimuovi sfondo", e attraverso quel buco si vede il colore del campo. E' la
    nuvola blu del 1 settembre 2026: `chiudi_fori` riempiva la nuvola chiusa ma
    non quella che sfiora il bordo sinistro del foglio."""
    g = gioco()
    _reso(g)
    scena = g._pezzi["scena"]
    buchi = sum(scena.get_at((x, y))[3] < 250
                for x in range(0, scena.get_width(), 2)
                for y in range(0, scena.get_height(), 2))
    assert buchi == 0, f"{buchi} punti della scena lasciano vedere il fondo del campo"


def test_gli_asset_si_preparano_una_volta_sola():
    g = gioco()
    _reso(g)
    primo = g._pezzi["scena"]
    _reso(g)
    assert g._pezzi["scena"] is primo


def test_le_due_pose_del_pastore_hanno_la_stessa_base():
    """Passare dalla canottiera al maglione non lo deve far saltare di un pixel."""
    g = gioco()
    _reso(g)
    campo = g._campo(SCHERMO)
    in_canottiera = g.pastore_rect(campo)
    g.maglioni = 1
    col_maglione = g.pastore_rect(campo)
    assert in_canottiera.bottom == col_maglione.bottom
    assert in_canottiera.centerx == col_maglione.centerx


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_pastore_e_le_pecore_stanno_dentro_il_campo(size):
    g = gioco(size=size)
    _reso(g, size)
    campo = g._campo(size)
    assert campo.contains(g.pastore_rect(campo))
    for voce in g.fila:
        rect = g.pecora_rect(campo, voce)
        assert campo.contains(rect), "una pecora ferma sfonda il campo"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_conto_sta_dentro_la_sua_barra(size):
    """Il testo porta due conti (vite e pecore) ed e' piu' lungo che negli altri
    giochi: il corpo si misura nello spazio che resta davvero."""
    g = gioco(size=size)
    g.tosate = 18
    _reso(g, size)
    testo, font, sinistra, resto = g.conto_vite(size)
    assert sinistra + font.size(testo)[0] <= resto.right


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_due_pannelli_parlati_stanno_dentro_il_campo(size):
    g = gioco(size=size)
    campo = g._campo(size)
    assert campo.contains(g.fumetto_riquadro(campo))
    assert campo.contains(g.sfida_riquadro(campo))


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_l_invito_alla_sfida_non_copre_il_pastore_col_maglione(size):
    """Il maglione e' il premio delle venti pecore: un pannello centrato lo
    copriva tutto, ed e' per questo che questo sta in basso a destra."""
    g = gioco(size=size)
    g.maglioni = 1
    _reso(g, size)
    campo = g._campo(size)
    assert not g.sfida_riquadro(campo).colliderect(g.pastore_rect(campo))


# --- le clip vocali -----------------------------------------------------------
@pytest.mark.parametrize("slug,testo", [
    (config.PASTORE_SLUG_PRONTI, config.PASTORE_ISTRUZIONI_PRONTI),
    (config.PASTORE_SLUG_INTRO, config.PASTORE_FUMETTO_INTRO),
    (config.PASTORE_SLUG_MAGLIONE, config.PASTORE_FUMETTO_MAGLIONE),
    (config.PASTORE_SLUG_SFIDA, config.PASTORE_ISTRUZIONI_SFIDA),
])
def test_ogni_frase_ha_la_sua_clip_nel_manifesto(slug, testo):
    """Quello che si vede e quello che si sente non possono divergere."""
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    assert righe[slug] == testo.replace("\n", " ")


def test_all_ingresso_il_pastore_parla_e_il_fumetto_dice_lo_stesso():
    g = TosaturaPastore(AppFinta(), 4)
    g.entra()
    assert g.fase == "intro"
    assert g.app.suoni.annunci[-1] == (config.PASTORE_SLUG_INTRO,)
    assert g.fumetto_testo() == config.PASTORE_FUMETTO_INTRO


def test_la_lettera_viene_letta_a_voce():
    g = gioco()
    g.app.suoni.annunci.clear()
    g._accendi_lettera()
    assert g.app.suoni.annunci, "la lettera nuova va annunciata"


def test_si_comincia_con_la_barra_spazio():
    g = TosaturaPastore(AppFinta(), 4)
    g.fase = "pronti"
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"
    assert len(g.fila) == 2


# --- la resa ------------------------------------------------------------------
@pytest.mark.parametrize("fase", ["intro", "pronti", "gioca", "maglione", "sfida", "finito"])
def test_disegna_in_ogni_fase(fase):
    g = gioco()
    g.fase = fase
    if fase in ("maglione", "sfida", "finito"):
        g.maglioni = 1
        g.fila = []
        g.carattere = None
    _reso(g)


def test_la_scena_non_ha_nessun_movimento_continuo():
    """A fila ferma la schermata e' identica a se stessa: un'animazione di fondo
    aggiunta per sbaglio non farebbe cadere nient'altro."""
    g = gioco()
    _pronta(g, "a")
    primo = pygame.image.tobytes(_reso(g), "RGB")
    g.tempo_fermo = 0.0
    secondo = pygame.image.tobytes(_reso(g), "RGB")
    assert primo == secondo
