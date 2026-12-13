"""Test del gioco "L'ululato del lupo" (nono minigioco).

Il bersaglio qui non e' una creatura che si sposta o che compare in piu' punti
(come i pulcini dell'aquila o i punti d'acqua della pesca): e' la luna stessa,
sempre nello stesso posto. A muoversi e' solo il CARTELLINO della lettera, che
alterna fra due posizioni fisse -- stessa tecnica anti-ripetizione dell'aquila,
applicata alla posizione invece che al bersaglio. Il resto ricalca il quartetto
"difficile" (orso, lupo, aquila): errore o scadenza costano una vita, il
bersaglio (la luna) non fugge mai.

`test_la_maschera_di_fase_*` collauda la geometria del terminatore in isolamento
(nessun asset, nessuna finestra): e' la parte matematica nuova di questo gioco,
e la piu' facile da rompere in silenzio.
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
from giochi.gioco_base import disegna_pronti
from giochi.luna import _FOGLIO_NOTTE, _RUOLI_NOTTE, UlulatoLupo, _maschera_fase
from ui import tema, widget

SCHERMO = (1280, 720)
RISOLUZIONI = [(1920, 1080), (1280, 720)]

# Le schegge del ricalco: stessi numeri di tests/test_silvia.py, dove la regola e'
# spiegata per esteso. Due tinte che il ricalco tiene entro _VICINE_NEL_RICALCO
# non possono allontanarsi in palette di piu' di _ALLARGAMENTO_MAX.
_ALLARGAMENTO_MAX = 12
_VICINE_NEL_RICALCO = 30


def _esadecimale_in_rgb(h: str) -> tuple[int, int, int]:
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def _lupo(superficie: pygame.Surface) -> pygame.mask.Mask:
    """La sagoma del lupo nella scena: il pelo (`lupo_notte_pelo`, la macchia
    piu' grande del suo colore) piu' la macchia BIANCA che lo tocca, che e' il
    corpo. Dal 7 novembre 2026 il corpo sta nel tracciato di `neve`, come stelle e
    cime: per colore da solo non si distingue, attaccato al pelo si'. Lo
    smoothscale lascia briciole di antialiasing sparse, quindi si prendono
    macchie, non tutti i pixel di un colore."""
    P = tema.PALETTE_GIOCO
    soglia = (12, 12, 12, 255)
    pelo = max(pygame.mask.from_threshold(
        superficie, pygame.Color(*P["lupo_notte_pelo"]), soglia).connected_components(),
        key=lambda c: c.count())
    vicino = pygame.mask.Mask(pelo.get_size())
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            vicino.draw(pelo, (dx, dy))
    lupo = pelo.copy()
    for macchia in pygame.mask.from_threshold(
            superficie, pygame.Color(*P["neve"]), soglia).connected_components():
        if macchia.overlap_area(vicino, (0, 0)):
            lupo.draw(macchia, (0, 0))
    return lupo


def _distanza(a, b) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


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
        self.durate: dict[str, float] = {"gioco_luna_piena": 7.5}

    def annuncia(self, *slugs: str, fallback: str | None = None) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str) -> None:
        self.eventi.append(evento)

    def durata_evento(self, evento: str) -> float:
        """Quanto dura la clip. Il doppio la dichiara come il gestore vero, che
        risponde 0.0 quando la clip manca o il mixer e' spento."""
        return self.durate.get(evento, 0.0)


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


def gioco(numero: int = 4, profilo=None, size=SCHERMO) -> UlulatoLupo:
    """Un gioco gia' AVVIATO: quasi tutti i test collaudano la partita, non la
    schermata "pronti" che la precede (che ha i suoi test piu' sotto)."""
    g = UlulatoLupo(AppFinta(profilo, size), numero)
    g.fase = "gioca"
    return g


def _lettera(g: UlulatoLupo, carattere: str = "a", posizione: int = 0) -> None:
    """Fa comparire a mano una lettera nella posizione `posizione`."""
    g.posizione = posizione
    g.carattere = carattere
    g.eta_lettera = 0.0


# --- pool di lettere ------------------------------------------------------------
def test_il_pool_viene_dalla_lezione_e_non_e_mai_vuoto():
    g = gioco(1)
    assert g.pool
    assert set(g.pool) <= set(g.app.lezioni.caratteri_fino_a(1))


def test_la_lettera_viene_dal_pool_e_si_annuncia_a_voce():
    g = gioco()
    g._genera()
    assert g.posizione in (0, 1)
    assert g.carattere in g.pool
    assert g.app.suoni.annunci, "la lettera che compare va letta a voce"


# --- la luna non e' un bersaglio che si sposta ----------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_luna_non_si_muove_mai(size):
    """A differenza degli altri giochi non c'e' nemmeno una scelta fra posizioni
    multiple: la luna sta SEMPRE allo stesso punto, con vite e velocita' che
    cambiano intorno a lei."""
    g = gioco(size=size)
    campo = g._campo(size)
    prima = g._luna_rect(campo)
    for velocita in ("lento", "medio", "veloce"):
        g.app.impostazioni.velocita_gioco = velocita
        for _ in range(180):
            g.aggiorna(1 / 60)
            g.vite = config.LUNA_VITE
    assert g._luna_rect(campo) == prima


def test_la_posizione_del_cartellino_non_si_ripete_due_volte_di_fila():
    g = gioco()
    for _ in range(40):
        prima = g.ultima_posizione
        g.posizione = None
        g._genera()
        assert g.posizione != prima


def test_prima_o_poi_tocca_a_tutte_e_due_le_posizioni():
    g = gioco()
    viste = set()
    for _ in range(40):
        g.posizione = None
        g._genera()
        viste.add(g.posizione)
    assert viste == {0, 1}


def test_le_due_posizioni_sono_distinte_e_dentro_il_campo():
    g = gioco()
    campo = g._campo(SCHERMO)
    punti = [g._cartello_centro(campo, i) for i in (0, 1)]
    assert len(set(punti)) == 2
    for x, y in punti:
        assert campo.collidepoint(x, y)


# Il cartellino non deve cadere ne' sulla luna ne' sul lupo (richiesta di
# Riccardo, 6 settembre 2026, la seconda volta con un mock disegnato sopra una
# schermata vera). Il controllo si fa sui PIXEL della scena gia' disegnata e non
# su un rettangolo che circoscrive il lupo: il suo rettangolo comprende anche il
# triangolo di cielo vuoto sopra la schiena, dove una delle due posizioni sta
# apposta, e confrontando quello il test direbbe "lo copre" con mezzo campo di
# distanza -- lo stesso motivo per cui `gioco_base.rettangolo_pannello` esiste.
#
# Si prova col cartellino PEGGIORE, cioe' il rettangolo che contiene ogni
# cartellino possibile: il pool intero della lezione piu' ricca, tutti e due i
# font, tutte e due le risoluzioni. La `%` di Atkinson e' 33 px piu' larga della
# `a` di Liberation Sans a 1920x1080, e nessuna misura del progetto puo'
# dipendere da quale font l'educatrice ha scelto.
_MARGINE_CARTELLINO = 0.012      # spazio libero intorno, in larghezze di campo


def _cartellino_peggiore(g, campo) -> pygame.Rect:
    """Il rettangolo che CONTIENE ogni cartellino possibile in quella posizione."""
    largo = alto = 0
    for carattere in g.pool:
        g.carattere = carattere
        r, _ = g._rettangolo_cartello(campo)
        largo, alto = max(largo, r.width), max(alto, r.height)
    peggiore = pygame.Rect(0, 0, largo, alto)
    peggiore.center = g._cartello_centro(campo, g.posizione)
    return peggiore


@pytest.mark.parametrize("size", RISOLUZIONI)
@pytest.mark.parametrize("font_id", config.FONT_IDS)
def test_il_cartellino_non_copre_ne_la_luna_ne_il_lupo(size, font_id):
    tema.applica_font(font_id)
    try:
        g = gioco(15, size=size)
        campo = g._campo(size)
        # La scena com'e' nel momento peggiore: luna PIENA (la piu' larga) e
        # nessun cartellino addosso, cosi' i pixel che si contano sono solo
        # quelli del disegno.
        g.corrette = config.LUNA_TRAGUARDO
        g.carattere = g.posizione = None
        superficie = pygame.Surface(size)
        g.disegna(superficie)
        # Il lupo: pelo e corpo bianco attaccato (`_lupo`). Che sia davvero lui:
        # se un ruolo cambiasse nome e qui restasse il vecchio, si troverebbe una
        # briciola e il test passerebbe senza guardare niente (il 30 ottobre
        # 2026 il corpo era passato da `lupo` a `lupo_notte`, il 7 novembre a
        # `neve`). Il lupo copre ~1,9 % del campo.
        lupo = _lupo(superficie.subsurface(campo))
        assert lupo.count() > 0.01 * campo.width * campo.height, "il lupo non c'e'"
        luna = g._luna_rect(campo)
        margine = int(campo.width * _MARGINE_CARTELLINO)
        for indice in (0, 1):
            g.posizione = indice
            zona = _cartellino_peggiore(g, campo).inflate(margine * 2, margine * 2)
            assert campo.contains(zona), f"posizione {indice}: il cartellino esce dal campo"
            assert not luna.colliderect(zona), f"posizione {indice}: il cartellino tocca la luna"
            dentro = zona.move(-campo.left, -campo.top)
            addosso = lupo.overlap_area(
                pygame.mask.Mask(dentro.size, fill=True), dentro.topleft)
            assert addosso == 0, (
                f"posizione {indice}: {addosso} px di lupo sotto il cartellino")
    finally:
        tema.applica_font("arial")


# --- regole: lettera giusta, sbagliata, scaduta ---------------------------------
def test_lettera_giusta_da_punti_e_scopre_un_pezzo_di_luna():
    g = gioco()
    _lettera(g, "m", 1)
    g._digita("m")
    assert g.punteggio == config.LUNA_PUNTI_LETTERA[config.LUNA_VELOCITA_DEFAULT]
    assert g.corrette == 1
    assert g.vite == config.LUNA_VITE
    assert g.posizione is None and g.carattere is None
    assert "gioco_preso" in g.app.suoni.eventi


def test_lettera_sbagliata_toglie_una_vita_ma_la_lettera_resta():
    g = gioco()
    _lettera(g, "m", 1)
    g._digita("z")
    assert g.vite == config.LUNA_VITE - 1
    assert g.corrette == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi
    # Non c'e' nulla da cui "fuggire": si puo' riprovare sullo stesso cartellino.
    assert g.posizione == 1 and g.carattere == "m"


def test_si_puo_riprovare_dopo_un_errore():
    g = gioco()
    _lettera(g, "m", 1)
    g._digita("z")
    g._digita("m")
    assert g.corrette == 1
    assert g.vite == config.LUNA_VITE - 1


@pytest.mark.parametrize("velocita", ["lento", "medio", "veloce"])
def test_la_lettera_sparisce_di_colpo_alla_scadenza_del_preset(velocita):
    g = gioco()
    g.app.impostazioni.velocita_gioco = velocita
    _lettera(g, "m", 0)
    attesa = config.LUNA_VELOCITA[velocita]["tempo_visibile_s"]
    passi = int(60 * (attesa - 0.05))
    for _ in range(passi):
        g.aggiorna(1 / 60)
        assert g.posizione == 0 and g.carattere == "m", "sparita in anticipo"
    for _ in range(6):
        g.aggiorna(1 / 60)
    assert g.posizione is None and g.carattere is None


def test_la_scadenza_costa_una_vita():
    g = gioco()
    g.app.impostazioni.velocita_gioco = "veloce"
    _lettera(g, "m", 0)
    attesa = config.LUNA_VELOCITA["veloce"]["tempo_visibile_s"]
    for _ in range(int(60 * (attesa + 0.5))):
        g.aggiorna(1 / 60)
        if g.vite < config.LUNA_VITE:
            break
    assert g.vite == config.LUNA_VITE - 1
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_battere_a_vuoto_non_toglie_niente():
    g = gioco()
    g._digita("a")  # nessuna lettera accesa
    assert g.vite == config.LUNA_VITE
    assert g.corrette == 0
    assert g.app.suoni.eventi == []


def test_dopo_il_finito_i_tasti_non_cambiano_piu_niente():
    g = gioco()
    g.corrette = 5
    g._finisci(vinta=False)
    g._digita("a")
    g.aggiorna(1.0)
    assert g.corrette == 5


@pytest.mark.parametrize("velocita", ["lento", "medio", "veloce"])
def test_i_punti_dipendono_dalla_velocita(velocita):
    g = gioco()
    g.app.impostazioni.velocita_gioco = velocita
    _lettera(g, "m", 0)
    g._digita("m")
    assert g.punteggio == config.LUNA_PUNTI_LETTERA[velocita]


# --- il traguardo: luna piena e ricompensa --------------------------------------
def _vinci(g: UlulatoLupo) -> None:
    for _ in range(config.LUNA_TRAGUARDO):
        _lettera(g, "m", 0)
        g._digita("m")


def test_a_venti_lettere_la_luna_e_piena_e_suona_l_ululato():
    g = gioco()
    _vinci(g)
    assert g.corrette == config.LUNA_TRAGUARDO
    assert g.vinta is True
    assert "gioco_luna_piena" in g.app.suoni.eventi
    # La ricompensa e' il momento forte: niente "bravo" sopra, per non farlo
    # smorzare dal ducking (vedi il modulo).
    assert g.app.suoni.annunci == []


def test_le_vite_finite_prima_del_traguardo_non_suonano_l_ululato():
    g = gioco()
    for _ in range(config.LUNA_VITE):
        _lettera(g, "m", 0)
        g._digita("z")
    assert g.vite == 0
    assert g.fase == "finito"
    assert g.vinta is False
    assert "gioco_luna_piena" not in g.app.suoni.eventi
    assert g.app.suoni.annunci  # il "bravo"/fallback di sempre


# --- l'ululato si ascolta guardando il lupo, non la tabella dei punti -----------
# Richiesta di Riccardo (6 settembre 2026): a luna piena la scena resta a schermo
# finche' la clip non e' finita, e solo dopo arrivano i risultati.
def test_a_luna_piena_i_risultati_aspettano_la_fine_dell_ululato():
    g = gioco()
    _vinci(g)
    assert g.fase == "ululato", "i risultati non devono comparire subito"
    durata = g.app.suoni.durate["gioco_luna_piena"]
    g.aggiorna(durata)                      # la clip e' finita ma la coda no
    assert g.fase == "ululato"
    g.aggiorna(config.LUNA_ULULATO_CODA_S + 0.01)
    assert g.fase == "finito"


def test_l_attesa_la_detta_il_file_non_un_numero_scritto_a_mano():
    """Sostituire la clip con una piu' lunga deve allungare l'attesa da se'."""
    g = gioco()
    g.app.suoni.durate["gioco_luna_piena"] = 20.0
    _vinci(g)
    assert g.attesa_ululato == pytest.approx(20.0 + config.LUNA_ULULATO_CODA_S)


def test_a_macchina_muta_la_luna_piena_si_vede_lo_stesso():
    """Mixer spento: `durata_evento` risponde 0.0, e senza un minimo la
    schermata dei risultati arriverebbe nello stesso fotogramma."""
    g = gioco()
    g.app.suoni.durate.clear()
    _vinci(g)
    assert g.fase == "ululato"
    assert g.attesa_ululato == pytest.approx(config.LUNA_ULULATO_MINIMO_S)


def test_durante_l_ululato_nessun_tasto_salta_la_scena():
    g = gioco()
    _vinci(g)
    for evento in (pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE),
                   pygame.event.Event(pygame.TEXTINPUT, text="m"),
                   pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(10, 10))):
        g.gestisci_evento(evento)
    assert g.fase == "ululato"


def test_durante_l_ululato_la_scena_e_quella_del_gioco():
    """Il lupo, la luna piena e i monti: la stessa schermata di un istante
    prima, senza il cartellino della lettera."""
    g = gioco()
    _vinci(g)
    assert g.carattere is None and g.posizione is None
    superficie = pygame.Surface(SCHERMO)
    g.disegna(superficie)                   # non deve cadere ne' passare al finale
    assert g.fase == "ululato"


def _fine_ululato(g: UlulatoLupo) -> None:
    """Fa scorrere tutta l'attesa, come farebbe il gioco fotogramma dopo
    fotogramma."""
    g.aggiorna(g.attesa_ululato + 0.01)


def test_a_ululato_finito_la_voce_dice_il_nuovo_record(tmp_path):
    """Il difetto dell'11 settembre 2026: la schermata scriveva "Nuovo record!"
    e la voce taceva. Il ramo VINTO non annunciava niente -- ne' in `_finisci`
    (dove sta partendo l'ululato) ne' al passaggio a "finito", che avviene in
    `aggiorna` e dove nessuno parlava."""
    profilo = profili.crea_profilo("Ada", "lupo", cartella=tmp_path)
    g = gioco(4, profilo)
    _vinci(g)
    assert g.record_battuto is True
    assert g.app.suoni.annunci == [], "durante l'ululato la voce deve tacere"
    _fine_ululato(g)
    assert g.fase == "finito"
    assert (config.SLUG_NUOVO_RECORD,) in g.app.suoni.annunci


def test_la_voce_del_record_aspetta_che_l_ululato_sia_finito(tmp_path):
    """La ragione per cui il ramo vinto e' fatto cosi': l'ululato va "bello
    forte" e il ducking lo smorzerebbe sotto una voce che gli parte sopra."""
    profilo = profili.crea_profilo("Ada", "lupo", cartella=tmp_path)
    g = gioco(4, profilo)
    g.app.suoni.durate["gioco_luna_piena"] = 7.5
    _vinci(g)
    g.aggiorna(7.5)                       # la clip e' finita, la coda no
    assert g.app.suoni.annunci == [], "la voce e' partita sopra l'ululato"
    g.aggiorna(config.LUNA_ULULATO_CODA_S + 0.01)
    assert g.app.suoni.annunci


def test_senza_record_battuto_a_luna_piena_la_voce_resta_zitta(tmp_path):
    """A luna piena il "bravo" parlato degli altri nove resta escluso apposta:
    se il record non cade non c'e' niente da dire."""
    profilo = profili.crea_profilo("Ada", "lupo", cartella=tmp_path)
    profilo.stato_lezione(4).record_giochi["luna"] = 10_000
    g = gioco(4, profilo)
    _vinci(g)
    assert g.record_battuto is False
    _fine_ululato(g)
    assert g.fase == "finito"
    assert g.app.suoni.annunci == []


def test_la_voce_del_record_e_una_clip_sola(tmp_path):
    """Il canale voce e' monofonico e ne accoda una in piu': qui ne basta una,
    e `annuncia_fine` (che ne manda due) non si usa apposta."""
    profilo = profili.crea_profilo("Ada", "lupo", cartella=tmp_path)
    g = gioco(4, profilo)
    _vinci(g)
    _fine_ululato(g)
    assert g.app.suoni.annunci == [(config.SLUG_NUOVO_RECORD,)]


def test_le_vite_finite_non_passano_dall_ululato():
    g = gioco()
    for _ in range(config.LUNA_VITE):
        _lettera(g, "m", 0)
        g._digita("z")
    assert g.fase == "finito"


# --- bersaglio maiuscolo: il MAIUSC si preme davvero ----------------------------
PRIMA_LEZIONE_MAIUSCOLE = 8


def test_dalla_lezione_otto_il_pool_contiene_maiuscole():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    assert any(c.isupper() for c in g.pool)


def test_un_bersaglio_maiuscolo_si_prende_col_maiusc():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _lettera(g, "A", 0)
    g._digita("A")
    assert g.corrette == 1
    assert "gioco_sbagliato" not in g.app.suoni.eventi


def test_un_bersaglio_maiuscolo_NON_si_prende_con_la_minuscola():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _lettera(g, "A", 0)
    g._digita("a")
    assert g.corrette == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_un_bersaglio_minuscolo_NON_si_prende_col_maiusc():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _lettera(g, "a", 0)
    g._digita("A")
    assert g.corrette == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi


# --- record -----------------------------------------------------------------------
def test_il_record_e_separato_da_quello_degli_altri_giochi(tmp_path):
    profilo = profili.crea_profilo("Ada", "lupo", cartella=tmp_path)
    profilo.stato_lezione(4).record_giochi["marmotte"] = 99
    g = gioco(4, profilo)
    g.punteggio = 7
    g._finisci(vinta=False)
    stato = profilo.stato_lezione(4)
    assert stato.record("luna") == 7
    assert stato.record("marmotte") == 99  # intatto
    assert g.record_battuto is True
    assert g.app.salvataggi == 1


# --- disegno ------------------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_disegno_regge_le_due_risoluzioni(size):
    g = gioco(size=size)
    superficie = pygame.Surface(size)
    g._genera()
    g.disegna(superficie)
    g._digita(g.carattere)
    g.disegna(superficie)
    g.fase = "finito"
    g.disegna(superficie)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_resta_sempre_dentro_al_campo(size):
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    for indice in range(2):
        _lettera(g, "a", indice)
        cartello, _ = g._rettangolo_cartello(campo)
        assert campo.contains(cartello), "il cartellino esce dal campo"


# --- la scenografia: nessun buco, e i tre passi di bianco restano tre ----------
# Un punto ben dentro il versante innevato del monte a DESTRA, in frazioni del
# pezzo gia' ritagliato. Quell'area e' chiusa dal contorno ma TOCCA IL BORDO del
# foglio, quindi `chiudi_fori` la lasciava fuori apposta (per lei una zona
# attaccata al bordo e' lo sfondo) e restava trasparente: sopra il rettangolo
# pieno di `cielo_notte` diventava una montagna BLU. Segnalata da Riccardo il 6
# settembre 2026, ed e' la terza volta che questa trappola si presenta nel
# progetto (`pascolo.svg`, `cima.svg`: vedi CLAUDE.md).
_DENTRO_IL_VERSANTE_DESTRO = (0.9484, 0.4901)


def test_la_scenografia_non_ha_nemmeno_un_pixel_trasparente():
    """E' un foglio a PIENO FOGLIO: ogni trasparenza e' un bianco che Inkscape ha
    portato via, non uno sfondo da tenere. Se ne resta anche una, sotto si vede
    il rettangolo di `cielo_notte` su cui la scena viene posata."""
    g = gioco(size=SCHERMO)
    g._prepara_asset(SCHERMO)
    pezzo = g._pezzi["notte"]
    larghezza, altezza = pezzo.get_size()
    opachi = pygame.mask.from_surface(pezzo, 8).count()
    assert opachi == larghezza * altezza, (
        f"{larghezza * altezza - opachi} px trasparenti: sotto si vedrebbe il cielo")


def test_il_versante_del_monte_a_destra_e_neve_e_non_cielo():
    g = gioco(size=SCHERMO)
    g._prepara_asset(SCHERMO)
    pezzo = g._pezzi["notte"]
    fx, fy = _DENTRO_IL_VERSANTE_DESTRO
    colore = pezzo.get_at((int(fx * pezzo.get_width()), int(fy * pezzo.get_height())))[:3]
    # A confronto ci va una DISTANZA e non l'uguaglianza: il pezzo in cache e'
    # gia' scalato alla larghezza del campo, e lo smoothscale sposta di un paio
    # di punti anche il cuore di una campitura piatta (255 -> 253).
    assert _distanza(colore, tema.PALETTE_GIOCO["neve"]) < 12, colore
    assert _distanza(colore, tema.PALETTE_GIOCO["cielo_notte"]) > 100, colore


def test_i_tre_passi_di_bianco_del_ricalco_restano_tre():
    """Il ricalco modella i monti con tre valori: le cuspidi e le stelle (aree
    chiuse, riempite di `neve` puro), la neve appena in ombra dei versanti
    (`neve_notte`) e il grigio della roccia (`monte_notte`). Il 6 settembre 2026
    i primi due erano finiti sullo stesso ruolo: i monti diventavano una macchia
    bianca senza modellato, ed e' il difetto che Riccardo ha descritto come
    "colori delle montagne fatti male". Fonderne due e' un attimo e non rompe
    niente -- da qui il test."""
    P = tema.PALETTE_GIOCO
    passi = [P["neve"], P["neve_notte"], P["monte_notte"]]
    for chiaro, scuro in zip(passi, passi[1:]):
        assert sum(chiaro) > sum(scuro), "i tre passi devono restare in ordine"
        assert _distanza(chiaro, scuro) >= 30, "due passi si sono fusi in uno"


def test_la_palette_non_accende_le_schegge_del_ricalco():
    """Due tinte che il ricalco tiene vicine devono restare vicine in palette.

    Stessa regola (e stessi numeri) di `tests/test_silvia.py`: un ricalco e'
    pieno di frammenti di pochi pixel di una tinta dentro il campo di un'altra,
    e mandarle su ruoli lontani li accende tutti insieme.
    """
    P = tema.PALETTE_GIOCO
    voci = [(h, _esadecimale_in_rgb(h), P[r]) for h, r in _RUOLI_NOTTE.items()]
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
    assert not colpevoli, "; ".join(colpevoli)


# --- il lupo si stacca dal cielo (E24 del piano di ottobre, 30 ottobre 2026) ----
def _luminanza(rgb) -> float:
    def lineare(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, gg, b = (lineare(c) for c in rgb)
    return 0.2126 * r + 0.7152 * gg + 0.0722 * b


def _contrasto(a, b) -> float:
    chiaro, scuro = sorted((_luminanza(a), _luminanza(b)), reverse=True)
    return (chiaro + 0.05) / (scuro + 0.05)


def test_il_lupo_si_stacca_dal_cielo():
    """L'educatrice, due volte: "piu' contrasto fra il lupo e lo sfondo" (ottobre
    2026: da 1,05:1 a 3,08:1) e "poco contrasto tra il lupo e il cielo" (novembre:
    il lupo diventa bianco coi bordi neri, scelta di Riccardo). Si guarda la scena
    VERA: il lupo (pelo e corpo attaccato) dev'essere grande quanto un lupo, e
    quasi tutto bianco -- cioe' il ricalco manda davvero il corpo sul bianco --,
    e sul cielo il corpo deve fare almeno 15:1 e il pelo almeno 7:1."""
    g = gioco(size=SCHERMO)
    g._prepara_asset(SCHERMO)
    pezzo = g._pezzi["notte"]
    P = tema.PALETTE_GIOCO
    lupo = _lupo(pezzo)
    assert lupo.count() > 0.01 * pezzo.get_width() * pezzo.get_height(), "il lupo non c'e'"
    pelo = pygame.mask.from_threshold(
        pezzo, pygame.Color(*P["lupo_notte_pelo"]), (12, 12, 12, 255))
    bianco = lupo.count() - lupo.overlap_area(pelo, (0, 0))
    assert bianco > 2 * lupo.overlap_area(pelo, (0, 0)), "il corpo non e' bianco"
    assert _contrasto(P["neve"], P["cielo_notte"]) >= 15.0
    assert _contrasto(P["lupo_notte_pelo"], P["cielo_notte"]) >= 7.0


def test_sotto_i_contorni_ci_sono_solo_tinte_scure():
    """I ricalchi di Inkscape sono a livelli annidati: ogni tracciato e' "il suo
    colore piu' tutti i piu' scuri", dipinti dal chiaro allo scuro, col nero per
    ultimo. Quindi i tracciati appena sotto il nero coprono anche tutte le linee
    nere, e l'antialiasing lungo ogni contorno lascia trasparire loro.

    Nel ricalco di ottobre il corpo del lupo era il terzo dall'alto, subito sotto
    cielo e nero: col corpo bianco ogni linea dei monti avrebbe preso un filo
    chiaro (7 novembre 2026, visto ingrandendo la prima prova). Nel ricalco nuovo
    il bianco sta in fondo, e sotto il nero ci sono il cielo e l'ombra della
    roccia. Si guarda la CAUSA e non i pixel: la prima versione di questo test
    contava i pixel chiari lungo i contorni e col foglio di ottobre passava lo
    stesso (i bordi mescolati vengono grigi, non bianchi).

    I due tracciati sotto il nero devono avere un colore di palette scuro:
    luminanza sotto 0,30, cioe' meno di 7:1 col nero (l'ombra della roccia e'
    5:1, il bianco 21:1)."""
    testo = (config.CARTELLA_GRAFICA / _FOGLIO_NOTTE).read_text(encoding="utf-8")
    ordine = [c.lower() for c in re.findall(r'fill:(#[0-9a-fA-F]{6})', testo)]
    P = tema.PALETTE_GIOCO
    ruoli = [_RUOLI_NOTTE[c] for c in ordine]
    assert ruoli[-1] == "tratto", f"l'ultimo tracciato non e' il contorno: {ruoli}"
    for ruolo in ruoli[-3:-1]:
        assert _contrasto(P[ruolo], (0, 0, 0)) < 7.0, (
            f"`{ruolo}` sta sotto i contorni ed e' chiaro: filo chiaro lungo le linee")


# Due rettangoli di cielo, in frazioni del pezzo ritagliato, dentro la fascia in cui
# il primo ricalco incastrava i due blu (fra 0,26 e 0,33 del foglio intero, cioe'
# 0,28-0,36 del pezzo, che e' alto 1420 su 1536) e lontani da stelle, monti e lupo.
_CIELO_NELLA_FASCIA = ((0.27, 0.287, 0.43, 0.352), (0.56, 0.287, 0.69, 0.352))


def test_nella_fascia_dei_due_blu_c_e_solo_cielo():
    """Col primo ricalco, lungo il bordo fra i due blu del cielo traspariva il
    livello che stava sotto, il lupo: una fascia di ghirigori che si e' vista
    appena il cielo e' diventato piu' scuro del lupo. Il foglio nuovo ha il cielo
    in un blu solo. Se tornasse quello vecchio, o un ricalco nuovo rimettesse due
    tracciati di cielo, qui comparirebbero pixel che non sono cielo."""
    g = gioco(size=SCHERMO)
    g._prepara_asset(SCHERMO)
    pezzo = g._pezzi["notte"]
    w, h = pezzo.get_size()
    cielo = tema.PALETTE_GIOCO["cielo_notte"]
    estranei = 0
    for x0, y0, x1, y1 in _CIELO_NELLA_FASCIA:
        for y in range(int(y0 * h), int(y1 * h)):
            for x in range(int(x0 * w), int(x1 * w)):
                if _distanza(pezzo.get_at((x, y))[:3], cielo) > 12:
                    estranei += 1
    assert estranei == 0, f"{estranei} px che non sono cielo nella fascia dei due blu"


def test_ogni_fill_del_ricalco_ha_il_suo_ruolo():
    """Un `fill` dichiarato nel file e senza ruolo non fa cadere niente: tiene la
    tinta grezza del ricalco e non segue piu' la palette (trappola gia' annotata
    in CLAUDE.md). Qui si confronta l'elenco dei colori del file con le chiavi
    della mappa dei ruoli."""
    testo = (config.CARTELLA_GRAFICA / _FOGLIO_NOTTE).read_text(encoding="utf-8")
    nel_file = set(re.findall(r'fill:(#[0-9a-fA-F]{6})', testo))
    nel_file |= set(re.findall(r'fill="(#[0-9a-fA-F]{6})"', testo))
    senza_ruolo = {c.lower() for c in nel_file} - set(_RUOLI_NOTTE)
    assert not senza_ruolo, f"colori senza ruolo: {sorted(senza_ruolo)}"


# --- la fase "pronti" -----------------------------------------------------------
def test_il_gioco_nasce_in_pausa_e_resta_fermo():
    g = UlulatoLupo(AppFinta(), 4)
    assert g.fase == "pronti"
    for _ in range(600):
        g.aggiorna(1 / 60)
    assert g.posizione is None, "la schermata resta ferma finche' non si preme la barra"
    assert g.corrette == 0


def test_entrare_annuncia_le_istruzioni_a_voce():
    g = UlulatoLupo(AppFinta(), 4)
    g.entra()
    assert (config.LUNA_SLUG_PRONTI,) in g.app.suoni.annunci


def test_la_barra_spazio_avvia_la_partita():
    g = UlulatoLupo(AppFinta(), 4)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"


def test_un_tasto_normale_durante_pronti_non_conta_come_errore():
    g = UlulatoLupo(AppFinta(), 4)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    assert g.fase == "pronti"
    assert g.app.suoni.eventi == []


def test_la_barra_spazio_non_suona_come_un_errore_con_una_lettera_attiva():
    g = gioco()
    _lettera(g, "m", 0)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert g.posizione == 0 and g.carattere == "m"
    assert g.vite == config.LUNA_VITE
    assert g.app.suoni.eventi == []


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_pannello_pronti_sta_dentro_al_campo(size):
    g = gioco(size=size)
    g.fase = "pronti"
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    campo = g._campo(size)
    pannello = disegna_pronti(schermo, campo, config.LUNA_ISTRUZIONI_PRONTI)
    assert campo.contains(pannello)


def test_le_istruzioni_pronti_hanno_la_loro_clip_nel_manifesto():
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(
        encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    atteso = config.LUNA_ISTRUZIONI_PRONTI.replace("\n", " ")
    assert righe[config.LUNA_SLUG_PRONTI] == atteso


def test_il_titolo_ha_la_sua_clip_nel_manifesto():
    """Stessa garanzia degli altri giochi: card, tabella e clip vocale non
    possono divergere perche' vengono tutte da `giochi/elenco.py`."""
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(
        encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    from giochi.luna import NOME_GIOCO, TITOLO_GIOCO
    assert righe[f"gioco_{NOME_GIOCO}"] == TITOLO_GIOCO


# --- la maschera della fase lunare (pura geometria, nessun asset) ---------------
def _pixel_opachi(superficie: pygame.Surface) -> int:
    n = 0
    w, h = superficie.get_size()
    for y in range(0, h, 4):
        for x in range(0, w, 4):
            if superficie.get_at((x, y)).a > 0:
                n += 1
    return n


def test_a_frazione_zero_la_maschera_e_del_tutto_trasparente():
    m = _maschera_fase(64, 0.0)
    assert _pixel_opachi(m) == 0


def test_a_frazione_uno_la_maschera_e_il_disco_pieno():
    m = _maschera_fase(64, 1.0)
    raggio = 32
    # Il centro del disco deve essere opaco, i quattro angoli (fuori dal
    # cerchio) devono restare trasparenti.
    assert m.get_at((raggio, raggio)).a == 255
    for angolo in [(0, 0), (63, 0), (0, 63), (63, 63)]:
        assert m.get_at(angolo).a == 0


def test_la_superficie_rivelata_cresce_con_la_frazione():
    aree = [_pixel_opachi(_maschera_fase(64, f)) for f in (0.0, 0.25, 0.5, 0.75, 1.0)]
    assert aree == sorted(aree)
    assert aree[0] < aree[-1]


def test_la_falce_cresce_da_destra_non_da_sinistra():
    """Il cartellino sta sempre a sinistra della luna: la parte che si accende
    per prima deve stare dalla parte opposta."""
    m = _maschera_fase(64, 0.2)
    meta_sinistra = sum(1 for y in range(0, 64, 4) for x in range(0, 32, 4)
                        if m.get_at((x, y)).a > 0)
    meta_destra = sum(1 for y in range(0, 64, 4) for x in range(32, 64, 4)
                      if m.get_at((x, y)).a > 0)
    assert meta_destra > meta_sinistra


# --- il carattere piu' largo (E5, 24 ottobre 2026) --------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
@pytest.mark.parametrize("font_id", config.FONT_IDS)
def test_la_lettera_scende_solo_se_il_carattere_e_troppo_largo(size, font_id):
    """Il tetto `LUNA_LETTERA_LARGA_MAX` serve al "%" di Luciole e a nessun
    altro: con Liberation e DejaVu la lettera resta al corpo di sempre, a
    qualunque lezione. E quando scende, la lettera piu' larga sta nel tetto."""
    tema.applica_font(font_id)
    try:
        base = tema.px_da_frazione(size[1], config.FRAZIONE_FONT_LUNA_LETTERA)
        for numero in (1, 15):
            g = gioco(numero, size=size)
            corpo = g._corpo_lettera(size)
            larga = max(tema.crea_font(corpo).size(c)[0] for c in g.pool)
            assert larga <= base * config.LUNA_LETTERA_LARGA_MAX
            if font_id != "luciole":
                assert corpo == base, f"{font_id}: la lettera e' scesa a {corpo} da {base}"
    finally:
        tema.applica_font(config.FONT_IDS[0])


# --- il conto delle vite a 4:3 (pacchetto 7 del piano di ottobre) ------------
@pytest.mark.parametrize("id_font", config.FONT_IDS)
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1024, 768)])
def test_il_conto_delle_vite_sta_dentro_la_barra(size, id_font):
    """A 1024x768 "LETTERE" finiva sotto il pulsante "Lento": il corpo era fisso,
    e a 4:3 la barra si blocca contro i pulsanti ed e' piu' corta. Ora si misura
    come negli altri giochi (`tests/test_marmotte.py`). Le lettere a due cifre
    sono il caso peggiore: il traguardo e' 20."""
    tema.applica_font(id_font)
    try:
        g = gioco(size=size)
        g._prepara_asset(size)
        g.corrette = config.LUNA_TRAGUARDO
        barra = g._barra_vite(size)
        dentro = barra.inflate(-2 * max(3, int(size[1] * 0.005)), 0)
        testo, font, sinistra, _ = g.conto_vite(size)
        assert sinistra + font.size(testo)[0] <= dentro.right, testo
    finally:
        tema.applica_font(config.FONT_IDS[0])
