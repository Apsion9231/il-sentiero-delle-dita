"""Test del gioco "Il nido dell'aquila" (quarto minigioco) -- versione a nido.

**Rifatto il 30 agosto 2026**: la versione a traversata orizzontale e' stata
bocciata dall'educatrice (le lettere si spostavano, ed erano difficili da
leggere per un ipovedente). I suoi test sono in
`archivio/test_aquila_traversata.py`.

Il cuore di questo file e' proprio la correzione che ha motivato il rifacimento:
**i tre pulcini stanno FERMI**, sempre, e non si spostano mai in orizzontale
(`test_i_pulcini_non_si_muovono_mai`). Il resto ricalca le regole condivise col
terzetto "difficile" (orso, lupo): un errore -- sbagliato O scaduto -- costa una
vita, ma la lettera sbagliata NON abbandona il bersaglio (si puo' riprovare,
come nel lupo). Il tempo che resta non ha NESSUN indicatore visivo (modello
marmotte: piena leggibilita' fino alla sparizione di colpo). Allora nelle
marmotte la sparizione non costava nulla; dal 30 ottobre 2026 costa una vita.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import profili
from core.impostazioni import Impostazioni
from core.lezioni import carica_lezioni
from giochi.aquila import VoloAquila
from giochi.gioco_base import disegna_pronti
from ui import tema, widget

SCHERMO = (1280, 720)
RISOLUZIONI = [(1920, 1080), (1280, 720)]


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


def gioco(numero: int = 4, profilo=None, size=SCHERMO) -> VoloAquila:
    """Un gioco gia' AVVIATO: quasi tutti i test collaudano la partita, non la
    schermata "pronti" che la precede (che ha i suoi test piu' sotto)."""
    g = VoloAquila(AppFinta(profilo, size), numero)
    g.fase = "gioca"
    return g


def _pulcino(g: VoloAquila, carattere: str = "a", indice: int = 0) -> None:
    """Fa comparire a mano una lettera sopra il pulcino `indice`."""
    g.pulcino = indice
    g.carattere = carattere
    g.eta_pulcino = 0.0


# --- pool di lettere ----------------------------------------------------------
def test_il_pool_viene_dalla_lezione_e_non_e_mai_vuoto():
    g = gioco(1)
    assert g.pool
    assert set(g.pool) <= set(g.app.lezioni.caratteri_fino_a(1))


def test_la_lettera_viene_dal_pool_e_si_annuncia_a_voce():
    g = gioco()
    g._genera()
    assert g.pulcino in (0, 1, 2)
    assert g.carattere in g.pool
    assert g.app.suoni.annunci, "la lettera che compare va letta a voce"


def test_il_pulcino_non_si_ripete_due_volte_di_fila():
    g = gioco()
    for _ in range(40):
        prima = g.ultimo_pulcino
        g.pulcino = None
        g._genera()
        assert g.pulcino != prima


def test_prima_o_poi_tocca_a_tutti_e_tre_i_pulcini():
    g = gioco()
    visti = set()
    for _ in range(60):
        g.pulcino = None
        g._genera()
        visti.add(g.pulcino)
    assert visti == {0, 1, 2}


# --- il difetto che ha motivato il rifacimento --------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_i_pulcini_non_si_muovono_mai(size):
    """E' la correzione dell'educatrice: nessun bersaglio deve spostarsi in
    orizzontale (o in verticale). Le posizioni sono fisse per costruzione, ma
    qui lo si verifica anche dopo una partita intera, coi cambi di velocita'."""
    g = gioco(size=size)
    campo = g._campo(size)
    prima = g._pulcini_punti(campo)
    for velocita in ("lento", "medio", "veloce"):
        g.app.impostazioni.velocita_gioco = velocita
        for _ in range(240):
            g.aggiorna(1 / 60)
            g.vite = config.AQUILA_VITE
    assert g._pulcini_punti(campo) == prima


def test_le_tre_posizioni_sono_distinte_e_dentro_il_campo():
    g = gioco()
    campo = g._campo(SCHERMO)
    punti = g._pulcini_punti(campo)
    assert len(set(punti)) == 3
    for x, y in punti:
        assert campo.collidepoint(x, y)


# --- regole: lettera giusta, sbagliata, scaduta -------------------------------
def test_lettera_giusta_da_punti_e_manda_l_aquila_a_planare_sul_pulcino():
    g = gioco()
    _pulcino(g, "m", 1)
    g._digita("m")
    assert g.punteggio == config.AQUILA_PUNTI_PRESA[config.AQUILA_VELOCITA_DEFAULT]
    assert g.prese == 1
    assert g.vite == config.AQUILA_VITE
    assert g.fase_aquila == "scende"
    assert g.pulcino is None and g.carattere is None
    assert "gioco_preso" in g.app.suoni.eventi
    campo = g._campo(g.app.schermo.get_size())
    assert g._a == g._pulcino_frac(1, campo)


def test_lettera_sbagliata_toglie_una_vita_ma_il_pulcino_resta():
    g = gioco()
    _pulcino(g, "m", 1)
    g._digita("z")
    assert g.vite == config.AQUILA_VITE - 1
    assert g.punteggio == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi
    # Diversamente dalla vecchia versione: non c'e' nulla da cui "fuggire".
    assert g.pulcino == 1 and g.carattere == "m"


def test_si_puo_riprovare_dopo_un_errore():
    g = gioco()
    _pulcino(g, "m", 1)
    g._digita("z")
    g._digita("m")
    assert g.prese == 1
    assert g.vite == config.AQUILA_VITE - 1


@pytest.mark.parametrize("velocita", ["lento", "medio", "veloce"])
def test_la_lettera_sparisce_di_colpo_alla_scadenza_del_preset(velocita):
    """Nessun preavviso: fino all'ultimo fotogramma resta la STESSA lettera sullo
    STESSO pulcino, poi sparisce in un colpo solo (mai un'opacita' intermedia)."""
    g = gioco()
    g.app.impostazioni.velocita_gioco = velocita
    _pulcino(g, "m", 2)
    attesa = config.AQUILA_VELOCITA[velocita]["tempo_visibile_s"]
    passi = int(60 * (attesa - 0.05))
    for _ in range(passi):
        g.aggiorna(1 / 60)
        assert g.pulcino == 2 and g.carattere == "m", "sparita in anticipo"
    for _ in range(6):
        g.aggiorna(1 / 60)
    assert g.pulcino is None and g.carattere is None


def test_la_scadenza_costa_una_vita():
    g = gioco()
    g.app.impostazioni.velocita_gioco = "veloce"
    _pulcino(g, "m", 0)
    attesa = config.AQUILA_VELOCITA["veloce"]["tempo_visibile_s"]
    for _ in range(int(60 * (attesa + 0.5))):
        g.aggiorna(1 / 60)
        if g.vite < config.AQUILA_VITE:
            break
    assert g.vite == config.AQUILA_VITE - 1
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_le_vite_finite_chiudono_la_partita():
    g = gioco()
    for _ in range(config.AQUILA_VITE):
        _pulcino(g, "m", 0)
        g._digita("z")
    assert g.vite == 0
    assert g.fase == "finito"
    assert g.pulcino is None


def test_battere_a_vuoto_non_toglie_niente():
    g = gioco()
    g._digita("a")  # nessun pulcino acceso
    assert g.vite == config.AQUILA_VITE
    assert g.punteggio == 0
    assert g.app.suoni.eventi == []


def test_dopo_il_finito_i_tasti_non_cambiano_piu_niente():
    g = gioco()
    g.punteggio = 5
    g._finisci()
    g._digita("a")
    g.aggiorna(1.0)
    assert g.punteggio == 5


@pytest.mark.parametrize("velocita", ["lento", "medio", "veloce"])
def test_i_punti_dipendono_dalla_velocita(velocita):
    g = gioco()
    g.app.impostazioni.velocita_gioco = velocita
    _pulcino(g, "m", 0)
    g._digita("m")
    assert g.punteggio == config.AQUILA_PUNTI_PRESA[velocita]


# --- l'aquila ------------------------------------------------------------------
def test_l_aquila_ondeggia_ma_resta_sopra_il_nido():
    g = gioco()
    quote = []
    for _ in range(60 * 12):
        g.aggiorna(1 / 60)
        x, y = g.posto_aquila()
        quote.append(y)
        assert 0.0 < x < 1.0
    assert max(quote) - min(quote) > config.AQUILA_ONDA_Y, "l'aquila deve muoversi"


def test_la_discesa_arriva_sul_pulcino_e_poi_si_risale():
    g = gioco()
    _pulcino(g, "m", 2)
    g._digita("m")
    campo = g._campo(g.app.schermo.get_size())
    atteso = g._pulcino_frac(2, campo)
    for _ in range(60):
        g.aggiorna(1 / 60)
        if g.fase_aquila == "risale":
            break
    else:
        pytest.fail("la discesa non e' mai finita")
    assert abs(g._a[0] - atteso[0]) < 1e-6 or abs(g._da[0] - atteso[0]) < 1e-6
    for _ in range(60):
        g.aggiorna(1 / 60)
        if g.fase_aquila == "vola":
            break
    assert g.fase_aquila == "vola"


def test_il_pulcino_nuovo_aspetta_che_l_aquila_sia_tornata_su():
    g = gioco()
    _pulcino(g, "m", 0)
    g._digita("m")
    durata = int(60 * (config.AQUILA_DISCESA_S + config.AQUILA_RISALITA_S)) - 2
    for _ in range(max(0, durata)):
        g.aggiorna(1 / 60)
        assert g.pulcino is None, "un bersaglio acceso mentre l'aquila e' giu'"


def test_riduci_movimento_ferma_tutto(monkeypatch):
    monkeypatch.setattr(config, "RIDUCI_MOVIMENTO", True)
    g = gioco()
    aquila = g.posto_aquila()
    for _ in range(60):
        g.aggiorna(1 / 60)
    assert g.posto_aquila() == aquila
    _pulcino(g, "m", 0)
    g._digita("m")
    assert g.fase_aquila == "vola", "senza animazione la consegna e' immediata"


# --- il cielo fermo (E22 del piano di ottobre, 30 ottobre 2026) ---------------
# L'educatrice: le nuvole che si muovono "disturbano visivamente". Sono state tolte,
# e con loro la nuvola dipinta al centro del foglio del nido, dietro l'aquila.
def test_dietro_l_aquila_il_cielo_non_si_muove(monkeypatch):
    """Tolta l'aquila (che ondeggia apposta), due fotogrammi a tre secondi di
    distanza sono IDENTICI: niente di cio' che sta nel cielo si sposta."""
    g = gioco()
    monkeypatch.setattr(g, "_disegna_aquila", lambda superficie, campo: None)
    schermo = pygame.Surface(SCHERMO)
    g.disegna(schermo)
    prima = schermo.copy()
    for _ in range(180):
        g.tempo_spawn = -100.0      # nessun pulcino acceso durante la prova
        g.aggiorna(1 / 60)
    g.disegna(schermo)
    campo = g._campo(SCHERMO)
    diversi = sum(1 for x in range(campo.left, campo.right, 4)
                  for y in range(campo.top, campo.bottom, 4)
                  if schermo.get_at((x, y)) != prima.get_at((x, y)))
    assert diversi == 0


def _foglio_nido():
    from giochi import aquila
    from ui import grafica
    P = tema.PALETTE_GIOCO
    return aquila, P, grafica.foglio(
        aquila._FOGLIO_NIDO, aquila._RUOLI_NIDO, P, aquila._RITAGLI_NIDO,
        aquila._FOGLIO_NIDO_MISURA, chiave_palette="aquila-nido", con_fori=("nido",),
        colore_fori=P["neve"])["nido"]


def _bianchi(superficie, rect) -> int:
    return sum(1 for x in range(rect.left, rect.right, 4)
               for y in range(rect.top, rect.bottom, 4)
               if tuple(superficie.get_at((x, y)))[:3] == tuple(tema.PALETTE_GIOCO["neve"]))


def test_la_nuvola_dietro_l_aquila_e_coperta_dal_cielo():
    aquila, P, nido = _foglio_nido()
    rect = pygame.Rect(aquila._NUVOLA_CENTRALE)
    assert _bianchi(nido, rect) > 1000, "sul foglio la nuvola c'e': la prova prova qualcosa"
    coperto = aquila.senza_nuvola_centrale(nido, P)
    cielo = tuple(P["nido_cielo"])
    assert all(tuple(coperto.get_at((x, y)))[:3] == cielo
               for x in range(rect.left, rect.right, 4) for y in range(rect.top, rect.bottom, 4))


def test_il_rettangolo_copre_solo_cielo_e_le_nuvole_ai_lati_restano():
    """Il rettangolo e' largo abbastanza (tutto l'inchiostro della nuvola ci sta
    dentro, con aria) e le due nuvole laterali, che restano, ne sono fuori. E la
    copertura non tocca il foglio in cache, che serve a chi lo chiede dopo."""
    aquila, P, nido = _foglio_nido()
    rect = pygame.Rect(aquila._NUVOLA_CENTRALE)
    cielo = tuple(P["nido_cielo"])
    bordo = rect.inflate(24, 24)
    fuori = [(x, bordo.top) for x in range(bordo.left, bordo.right, 4)]
    fuori += [(x, bordo.bottom) for x in range(bordo.left, bordo.right, 4)]
    fuori += [(bordo.left, y) for y in range(max(0, bordo.top), bordo.bottom, 4)]
    fuori += [(bordo.right, y) for y in range(max(0, bordo.top), bordo.bottom, 4)]
    # Il cielo del foglio rasterizzato oscilla di un'unita' su 255 attorno a
    # `nido_cielo` (rumore del rasterizzatore, invisibile): tolleranza 3.
    assert all(max(abs(a - b) for a, b in zip(tuple(nido.get_at(p))[:3], cielo)) <= 3
               for p in fuori if p[1] >= 0)
    coperto = aquila.senza_nuvola_centrale(nido, P)
    for laterale in (pygame.Rect(110, 290, 720, 380), pygame.Rect(1990, 290, 720, 380)):
        assert _bianchi(coperto, laterale) > 1000
    assert _bianchi(nido, rect) > 1000


# --- velocita' -----------------------------------------------------------------
def test_i_pulsanti_velocita_salvano_l_impostazione():
    g = gioco()
    g._imposta_velocita("veloce")
    assert g.app.impostazioni.velocita_gioco == "veloce"
    assert g._nome_velocita() == "veloce"
    assert ("veloce",) in g.app.suoni.annunci


def test_la_velocita_non_sale_mai_da_sola():
    g = gioco()
    g.app.impostazioni.velocita_gioco = "lento"
    for _ in range(60 * 30):
        g.aggiorna(1 / 60)
        g.vite = config.AQUILA_VITE
        if g.pulcino is not None:
            g._digita(g.carattere)
    assert g._nome_velocita() == "lento"


# --- record ---------------------------------------------------------------------
def test_il_record_e_separato_da_quello_degli_altri_giochi(tmp_path):
    profilo = profili.crea_profilo("Ada", "aquila", cartella=tmp_path)
    profilo.stato_lezione(4).record_giochi["marmotte"] = 99
    g = gioco(4, profilo)
    g.punteggio = 7
    g._finisci()
    stato = profilo.stato_lezione(4)
    assert stato.record("aquila") == 7
    assert stato.record("marmotte") == 99  # intatto
    assert g.record_battuto is True
    assert g.app.salvataggi == 1


# --- disegno ---------------------------------------------------------------------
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
    for indice in range(3):
        _pulcino(g, "a", indice)
        cartello, _, _ = g._rettangolo_cartello(campo)
        assert campo.contains(cartello), "il cartellino esce dal campo"


# --- bersaglio maiuscolo: il MAIUSC si preme davvero --------------------------
PRIMA_LEZIONE_MAIUSCOLE = 8


def test_dalla_lezione_otto_il_pool_contiene_maiuscole():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    assert any(c.isupper() for c in g.pool)


def test_un_bersaglio_maiuscolo_si_prende_col_maiusc():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _pulcino(g, "A", 0)
    g._digita("A")
    assert g.prese == 1
    assert "gioco_sbagliato" not in g.app.suoni.eventi


def test_un_bersaglio_maiuscolo_NON_si_prende_con_la_minuscola():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _pulcino(g, "A", 0)
    g._digita("a")
    assert g.prese == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_un_bersaglio_minuscolo_NON_si_prende_col_maiusc():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _pulcino(g, "a", 0)
    g._digita("A")
    assert g.prese == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi


# --- la fase "pronti" -----------------------------------------------------------
def test_il_gioco_nasce_in_pausa_e_resta_fermo():
    g = VoloAquila(AppFinta(), 4)
    assert g.fase == "pronti"
    aquila = g.posto_aquila()
    for _ in range(600):
        g.aggiorna(1 / 60)
    assert g.pulcino is None, "la schermata resta ferma finche' non si preme la barra"
    assert g.posto_aquila() == aquila


def test_entrare_annuncia_le_istruzioni_a_voce():
    g = VoloAquila(AppFinta(), 4)
    g.entra()
    assert (config.AQUILA_SLUG_PRONTI,) in g.app.suoni.annunci


def test_la_barra_spazio_avvia_la_partita():
    g = VoloAquila(AppFinta(), 4)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"


def test_un_tasto_normale_durante_pronti_non_conta_come_errore():
    g = VoloAquila(AppFinta(), 4)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    assert g.fase == "pronti"
    assert g.app.suoni.eventi == []


def test_la_barra_spazio_non_suona_come_un_errore_con_un_pulcino_attivo():
    g = gioco()
    _pulcino(g, "m", 0)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert g.pulcino == 0 and g.carattere == "m"
    assert g.vite == config.AQUILA_VITE
    assert g.app.suoni.eventi == []


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_pannello_pronti_sta_dentro_al_campo(size):
    g = gioco(size=size)
    g.fase = "pronti"
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    campo = g._campo(size)
    pannello = disegna_pronti(schermo, campo, config.AQUILA_ISTRUZIONI_PRONTI)
    assert campo.contains(pannello)


def test_le_istruzioni_pronti_hanno_la_loro_clip_nel_manifesto():
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(
        encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    atteso = config.AQUILA_ISTRUZIONI_PRONTI.replace("\n", " ")
    assert righe[config.AQUILA_SLUG_PRONTI] == atteso


# --- la palette non accende le schegge del ricalco ----------------------------
def test_la_palette_non_accende_le_schegge_del_nido_e_dell_aquila():
    """Le famiglie di tinte misurate sul ricalco (vedi ui/tema.py) devono
    restare vicine quanto lo erano nel file, non mandate su ruoli lontani.
    Distanza EUCLIDEA, la stessa di `controlla_ricalco.py`.

    Il cielo dipinto di `nido_pulcini.svg` (`nido_cielo`) NON e' piu' in
    famiglia con `cielo`: dal 30 agosto pomeriggio sono due ruoli deliberata-
    mente separati (cielo scuro condiviso con gli altri giochi, azzurro
    chiaro dedicato a questo -- vedi la nota in ui/tema.py), quindi qui non
    si controlla piu' quella coppia."""
    import math
    P = tema.PALETTE_GIOCO

    def distanza(a, b):
        return math.dist(a, b)

    # nido_pulcini.svg: il riflesso chiaro del nido (invariato dal ricalco
    # precedente, misurato 14,8).
    assert distanza(P["nido_riflesso"], P["nido_chiaro"]) < 18
    # aquila_nido.svg rev3 (30 agosto pomeriggio): il puntinato scuro del
    # petto dista 18,2 dal piumaggio principale (vedi giochi/aquila.py).
    assert distanza(P["aquila_scura"], P["aquila"]) < 24
    # Stessa famiglia, stessa disciplina, nella palette delle SCHERMATE (la
    # card dedicata in ui/scena_scelta_gioco.py riusa lo stesso ricalco).
    PI = tema.PALETTE_ILLUSTRAZIONE
    assert distanza(PI["aquila_piuma_scura"], PI["aquila_piuma"]) < 24


# --- le facce dei pulcini -----------------------------------------------------
# Il pulcino sfamato fa la faccia contenta col verme, quello che ha visto
# sbagliare (o scadere) la sua lettera fa la faccia triste con la lacrima
# (`pulcini_facce.svg`, 30 agosto 2026). La toppa e' il pulcino INTERO
# ritagliato sulla sagoma di quello gia' disegnato nel nido: i due test di
# disegno qui sotto guardano proprio quello, perche' e' li' che una toppa
# sbaglia in silenzio -- cade sul pulcino sbagliato, o esce dal suo contorno.
def _pixel_diversi(prima, dopo, riquadro) -> int:
    return sum(
        prima.get_at((x, y)) != dopo.get_at((x, y))
        for y in range(riquadro.top, riquadro.bottom)
        for x in range(riquadro.left, riquadro.right)
    )


def _maschera(superficie, colore, riquadro):
    return pygame.mask.from_threshold(
        superficie.subsurface(riquadro).copy(), colore, (10, 10, 10, 255))


def _fuori_dalla_maschera(dentro, fuori) -> int:
    """Quanti pixel di `dentro` NON stanno in `fuori`."""
    residuo = dentro.copy()
    residuo.erase(fuori, (0, 0))
    return residuo.count()


def test_il_pulcino_sfamato_fa_la_faccia_contenta():
    g = gioco()
    _pulcino(g, "a", 1)
    g._digita("a")
    assert g.faccia is None, "il verme non e' ancora arrivato: l'aquila sta scendendo"
    g.aggiorna(config.AQUILA_DISCESA_S + 0.01)
    assert g.faccia == (1, "contento")


def test_il_pulcino_che_vede_sbagliare_fa_la_faccia_triste():
    g = gioco()
    _pulcino(g, "a", 2)
    g._digita("z")
    assert g.faccia == (2, "triste")


def test_anche_la_lettera_scaduta_fa_la_faccia_triste():
    g = gioco()
    _pulcino(g, "a", 0)
    g.aggiorna(g._preset()["tempo_visibile_s"] + 0.01)
    assert g.faccia == (0, "triste")


def test_la_faccia_dura_e_poi_sparisce_da_sola():
    g = gioco()
    _pulcino(g, "a", 0)
    g._digita("z")
    g.aggiorna(config.AQUILA_FACCIA_S / 2)
    assert g.faccia == (0, "triste"), "sparisce troppo presto"
    g.aggiorna(config.AQUILA_FACCIA_S / 2 + 0.01)
    assert g.faccia is None


def test_la_faccia_non_resta_addosso_al_pulcino_che_tocca_di_nuovo():
    g = gioco()
    for _ in range(30):
        g._mostra_faccia(1, "triste")
        g.pulcino = None
        g._genera()
        if g.pulcino == 1:
            assert g.faccia is None
            break
    else:
        pytest.fail("il pulcino 1 non e' mai stato riestratto")


@pytest.mark.parametrize("size", RISOLUZIONI)
@pytest.mark.parametrize("indice", [0, 1, 2])
def test_la_faccia_cambia_i_pixel_del_pulcino_giusto_e_solo_i_suoi(size, indice):
    g = gioco(size=size)
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    prima = schermo.copy()
    g._mostra_faccia(indice, "triste")
    g.disegna(schermo)
    nido = g._nido_rect(g._campo(size))
    for altro in range(3):
        corpo = g._corpo_pulcino(altro, g._pezzi["nido"]).move(nido.topleft)
        diversi = _pixel_diversi(prima, schermo, corpo)
        if altro == indice:
            assert diversi > corpo.width * corpo.height // 20, "la faccia non si vede"
        else:
            assert diversi == 0, f"la toppa e' finita anche sul pulcino {altro}"


@pytest.mark.parametrize("size", RISOLUZIONI)
@pytest.mark.parametrize("stato", ["contento", "triste"])
def test_la_toppa_resta_dentro_il_pulcino_di_mezzo(size, stato):
    """Il pulcino di mezzo ha un rametto del nido che gli passa DAVANTI: e' lui
    la prova che la toppa si ferma dentro la sagoma del pulcino vecchio invece
    di stendersi sul suo rettangolo.

    Si contano i pixel del ruolo `nido` -- il marrone dei rametti, che la toppa
    non usa in nessuna delle sue tinte -- dentro il riquadro del corpo: senza la
    maschera di `grafica.polpa` ne sparirebbero 2267 su 12315 (misurato), con la
    maschera ne cambiano una sessantina, che e' la bocca aperta della faccia
    vecchia. Gli altri due pulcini non hanno niente davanti e qui non direbbero
    niente: e' apposta che il test guarda solo questo.
    """
    g = gioco(size=size)
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    prima = schermo.copy()
    nido = g._nido_rect(g._campo(size))
    corpo = g._corpo_pulcino(1, g._pezzi["nido"]).move(nido.topleft)
    rametti = _maschera(prima, tema.PALETTE_GIOCO["nido"], corpo).count()
    cielo_prima = _maschera(prima, tema.PALETTE_GIOCO["nido_cielo"], corpo)

    g._mostra_faccia(1, stato)
    g.disegna(schermo)

    dopo = _maschera(schermo, tema.PALETTE_GIOCO["nido"], corpo).count()
    assert rametti - dopo < corpo.width * corpo.height // 100
    # E nemmeno il cielo intorno alla testa: la toppa non esce di sagoma. La
    # manciata di pixel di tolleranza e' la frangia di antialiasing del bordo
    # della maschera (misurati: 1 o 2 per pulcino).
    cielo_dopo = _maschera(schermo, tema.PALETTE_GIOCO["nido_cielo"], corpo)
    assert _fuori_dalla_maschera(cielo_prima, cielo_dopo) < 8


def test_nessuna_campitura_delle_facce_resta_fuori_dai_ruoli():
    """Una tinta del file senza ruolo non fa cadere niente: tiene il colore del
    disegno, e nella palette monocromatica resta una macchia colorata."""
    import re

    from giochi import aquila as mod

    testo = (config.CARTELLA_GRAFICA / mod._FOGLIO_FACCE).read_text(encoding="utf-8")
    dichiarati = {m.group(1).lower()
                  for m in re.finditer(r"fill:(#[0-9a-fA-F]{6})", testo)}
    assert dichiarati - set(mod._RUOLI_FACCE) == set()
    assert set(mod._RUOLI_FACCE) - dichiarati == set()
    for ruolo in mod._RUOLI_FACCE.values():
        assert ruolo in tema.PALETTE_GIOCO


def test_la_lacrima_resta_la_tinta_del_ricalco():
    """Quella tinta nel file non e' solo la goccia: e' anche la frangia lungo i
    contorni della faccia (411 frammenti nel solo pulcino triste). Spostarla su
    un azzurro piu' deciso accenderebbe tutte quelle schegge intorno agli occhi
    -- e' la trappola delle macchie del 29 agosto, presa in tempo."""
    import math

    assert math.dist(tema.PALETTE_GIOCO["lacrima"], (183, 218, 230)) < 12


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
