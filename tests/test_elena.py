"""Test del gioco "Pulisci il bosco" (decimo minigioco).

Le regole proprie di questo gioco sono quelle che lo distinguono dal suo
modello (`giochi/lupo.py`): il **sentiero e' dritto** (una quota fissa, non
`sentiero_y(x)`), e la **tappa non ha un traguardo fisico** -- scatta appena il
ventesimo rifiuto e' raccolto, senza bisogno di "raggiungere" nessuno.

La scadenza a tempo invece NON lo distingue piu' da niente: fino all'11
settembre 2026 il rifiuto restava finche' non veniva preso, e qui c'era scritto
che era una regola propria del gioco. Riccardo ha chiarito che era un errore, e
il timer invisibile e' arrivato con lui -- i test che lo proteggono stanno in
fondo, sotto "la scadenza del rifiuto".

Due invarianti geometriche valgono quanto una regola di gioco:

- **nessun tronco puo' coprire il rifiuto o il suo cartellino**: sono
  elementi di scena grandi in primo piano, e un rifiuto leggibile solo a
  meta' e' peggio di uno piccolo;
- **un rifiuto alla volta**, come le zampate del lupo.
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
from giochi import elena
from giochi.elena import PuliziaBosco, _Rifiuto, _FOGLIO_SCENA_MISURA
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
    tema.crea_font.cache_clear()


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


def gioco(numero: int = 3, profilo=None, size=SCHERMO) -> PuliziaBosco:
    """Un gioco gia' AVVIATO: quasi tutti i test collaudano la partita, non la
    schermata "pronti" che la precede (che ha i suoi test piu' sotto)."""
    g = PuliziaBosco(AppFinta(profilo, size), numero)
    g.fase = "gioca"
    return g


def _velocita(g: PuliziaBosco, nome: str) -> None:
    g.app.impostazioni.velocita_gioco = nome
    g.velocita = nome


def _accendi(g: PuliziaBosco, carattere: str = "a") -> _Rifiuto:
    """Accende a mano il rifiuto del punto in cui tocca."""
    g.rifiuto = _Rifiuto(g.spawn % len(config.ELENA_PUNTI), carattere, g.spawn)
    g.eta = 0.0          # come _genera: il rifiuto nuovo nasce col timer a zero
    g.spawn += 1
    return g.rifiuto


# --- pool di lettere ---------------------------------------------------------
def test_il_pool_viene_dalla_lezione_e_non_e_mai_vuoto():
    for numero in range(1, 16):
        g = gioco(numero)
        assert g.pool


def test_il_rifiuto_porta_una_lettera_del_pool_e_annuncia_a_voce():
    g = gioco(1)
    g._genera()
    assert g.rifiuto is not None
    assert g.rifiuto.carattere in g.pool
    assert g.app.suoni.annunci  # slugs_lettera ha annunciato qualcosa


def test_un_rifiuto_alla_volta():
    g = gioco(1)
    _accendi(g, "a")
    g._genera()
    assert g.rifiuto.carattere == "a"  # _genera non sovrascrive un rifiuto vivo


# --- lettera giusta / sbagliata -----------------------------------------------
def test_lettera_giusta_avanza_e_da_punti():
    g = gioco(1)
    _accendi(g, "a")
    prima = g.punteggio
    g._digita("a")
    assert g.rifiuto is None
    assert g.raccolti == 1
    assert g.totale == 1
    assert g.punteggio > prima
    assert g.vite == config.ELENA_VITE
    assert "gioco_preso" in g.app.suoni.eventi


def test_lettera_sbagliata_costa_una_vita_e_il_rifiuto_resta():
    g = gioco(1)
    _accendi(g, "a")
    g._digita("z")
    assert g.rifiuto is not None
    assert g.rifiuto.carattere == "a"
    assert g.vite == config.ELENA_VITE - 1
    assert g.raccolti == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi
    assert g.posa == "elena_delusa"


def test_senza_rifiuto_in_scena_digitare_non_conta():
    """A sentiero pulito (nessun bersaglio ancora nato) un tasto premuto non
    deve costare niente -- stessa scelta di `giochi/lupo.py::_digita`, che
    scarta l'input quando il bersaglio e' `None`."""
    g = gioco(1)
    assert g.rifiuto is None
    g._digita("a")
    assert g.vite == config.ELENA_VITE


def test_le_vite_esaurite_finiscono_la_partita():
    g = gioco(1)
    for _ in range(config.ELENA_VITE):
        _accendi(g, "a")
        g._digita("z")
    assert g.vite == 0
    assert g.fase == "finito"


def test_a_partita_finita_i_tasti_non_cambiano_piu_niente():
    g = gioco(1)
    g.fase = "finito"
    _accendi(g, "a")
    punteggio = g.punteggio
    g._digita("a")
    assert g.punteggio == punteggio


def test_il_confronto_e_esatto_maiuscola_compresa():
    """Regola non negoziabile in tutti e dieci i giochi (CLAUDE.md)."""
    g = gioco(7)
    _accendi(g, "A")
    g._digita("a")
    assert g.rifiuto is not None and g.rifiuto.carattere == "A"  # non presa
    g._digita("A")
    assert g.rifiuto is None  # presa


def test_bersaglio_minuscolo_non_si_prende_col_maiusc():
    g = gioco(7)
    _accendi(g, "a")
    g._digita("A")
    assert g.rifiuto is not None and g.rifiuto.carattere == "a"


@pytest.mark.parametrize("numero", range(7, 16))
def test_ogni_lettera_del_pool_e_prendibile_alle_lezioni_con_maiuscole(numero):
    """Le marmotte rifiutavano le maiuscole in tutti e due i versi (CLAUDE.md,
    'Trappole che si ripresentano'): girare tutto il pool di una lezione e'
    il collaudo che protegge anche il decimo gioco dallo stesso difetto.

    Si azzera `raccolti`/`fase` a ogni giro: senza, il pool di una lezione
    alta (piu' di venti caratteri) farebbe scattare la tappa a meta' del
    giro e i caratteri restanti smetterebbero di essere accettati per un
    motivo che non ha niente a che fare con quello che si sta collaudando.
    """
    g = gioco(numero)
    for carattere in g.pool:
        g.fase = "gioca"
        g.raccolti = 0
        _accendi(g, carattere)
        g._digita(carattere)
        assert g.rifiuto is None, f"{carattere!r} non prendibile alla lezione {numero}"


# --- i tre punti del rifiuto ----------------------------------------------------
# La scena e' fissa: il rifiuto compare in uno di tre punti del sentiero, in
# rotazione, e non si muove mai. Rimpicciolisce con la distanza; il cartellino
# con la lettera no (vedi piu' sotto).
def test_i_tre_punti_si_alternano_in_ordine():
    g = gioco()
    visti = []
    for _ in range(6):
        g._genera()
        visti.append(g.rifiuto.punto)
        g._digita(g.rifiuto.carattere)
    assert visti == [0, 1, 2, 0, 1, 2], f"la rotazione dei punti e' saltata: {visti}"


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1440, 1080)])
@pytest.mark.parametrize("punto", [0, 1, 2])
def test_ogni_punto_sta_dentro_il_campo_col_suo_rifiuto(size, punto):
    g = gioco(size=size)
    g.rifiuto = _Rifiuto(punto, g.pool[0], punto)
    g.disegna(pygame.Surface(size))
    campo = g._campo(size)
    assert campo.contains(g.rifiuto_rect(campo)), (
        f"a {size} il rifiuto del punto {punto} esce dal campo"
    )


def test_il_rifiuto_rimpicciolisce_con_la_distanza():
    g = gioco()
    campo = g._campo(SCHERMO)
    alti = []
    for punto in (0, 1, 2):
        g.rifiuto = _Rifiuto(punto, g.pool[0], punto)
        g.disegna(pygame.Surface(SCHERMO))
        alti.append(g.rifiuto_rect(campo).height)
    assert alti[0] > alti[1] > alti[2], f"la prospettiva non si vede: {alti}"


# --- i piedi toccano il sentiero DIPINTO ----------------------------------------
# "Sta dentro il campo" non basta: Elena poteva camminare per aria e un punto
# poteva cadere sull'erba invece che sulla terra battuta. Questo lo misura sui
# pixel VERI della scena, che sono l'unica cosa che sa dove passa il sentiero --
# le frazioni di `config.ELENA_PUNTI` sono misurate a occhio su una griglia, ed
# e' esattamente il genere di numero che si sbaglia di poco.
TERRA = {"bosco_terra", "bosco_terra_scura"}


def _ruolo_sotto(g: PuliziaBosco, punto: tuple[int, int], size) -> str:
    """Il ruolo di palette del pixel della scena sotto `punto`.

    Non si confronta il colore esatto: `smoothscale` mescola i bordi, e un pixel
    a cavallo di due tinte non e' nessuna delle due. Si prende il ruolo piu'
    VICINO, che e' quello che l'occhio vede.
    """
    P = tema.PALETTE_GIOCO
    scena = g.scena_rect(g._campo(size))
    colore = g._scena.get_at((punto[0] - scena.left, punto[1] - scena.top))[:3]
    ruoli = {r: P[r] for r in set(elena._RUOLI_SCENA.values())}
    return min(ruoli, key=lambda r: sum((a - b) ** 2 for a, b in zip(ruoli[r], colore)))


def test_elena_appoggia_sulla_terra_battuta():
    g = gioco()
    g.disegna(pygame.Surface(SCHERMO))
    piedi = g.elena_rect(g._campo(SCHERMO)).midbottom
    sotto = _ruolo_sotto(g, (piedi[0], piedi[1] - 2), SCHERMO)
    assert sotto in TERRA, (
        f"Elena non appoggia sul sentiero ma su '{sotto}': "
        "config.ELENA_PIEDI non e' sulla terra battuta"
    )


@pytest.mark.parametrize("punto", [0, 1, 2])
def test_ogni_rifiuto_appoggia_sul_sentiero(punto):
    g = gioco()
    g.rifiuto = _Rifiuto(punto, g.pool[0], punto)
    g.disegna(pygame.Surface(SCHERMO))
    base = g.rifiuto_rect(g._campo(SCHERMO)).midbottom
    sotto = _ruolo_sotto(g, (base[0], base[1] - 2), SCHERMO)
    assert sotto in TERRA, f"il punto {punto} cade su '{sotto}', non sul sentiero"


# --- la scena del bosco ---------------------------------------------------------
# `bosco_elena.svg` e' una scena INTERA (non un soggetto ritagliato): deve
# coprire tutto il campo a ogni risoluzione, e coprirlo RITAGLIANDO, mai
# deformando. Il primo giro del gioco disegnava invece un terreno a due fasce di
# colore, ed e' una delle due ragioni per cui e' stato bocciato.
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1440, 1080)])
def test_la_scena_copre_sempre_tutto_il_campo(size):
    g = gioco(size=size)
    campo = g._campo(size)
    scena = g.scena_rect(campo)
    assert scena.contains(campo), (
        f"a {size} la scena {scena} lascia scoperto un pezzo di campo {campo}"
    )
    largo, alto = _FOGLIO_SCENA_MISURA
    assert abs(scena.width / scena.height - largo / alto) < 0.01, (
        "la scena e' stata deformata invece che ritagliata"
    )


# --- Elena non esce dal campo ---------------------------------------------------
# E' il difetto che ha fatto bocciare il primo giro: Elena veniva scalata sulla
# LARGHEZZA del campo (copiando il lupo, che e' un quadrupede basso e largo)
# invece che sull'ALTEZZA, e la posa "contenta" -- 522x1274 px, due volte e mezzo
# piu' alta che larga -- usciva dal campo con la testa, che il `set_clip`
# tagliava via. Nessuno dei 52 test di allora lo prendeva.
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1440, 1080)])
@pytest.mark.parametrize("posa", ["elena_cammina", "elena_contenta", "elena_delusa"])
def test_elena_sta_tutta_dentro_il_campo(size, posa):
    g = gioco(size=size)
    g.posa = posa
    g.disegna(pygame.Surface(size))
    campo = g._campo(size)
    assert campo.contains(g.elena_rect(campo)), (
        f"a {size} la posa {posa} sborda dal campo e viene tagliata dal clip"
    )


def test_le_tre_pose_hanno_la_stessa_linea_di_base():
    g = gioco()
    g.disegna(pygame.Surface(SCHERMO))
    campo = g._campo(SCHERMO)
    basi, alti = set(), set()
    for posa in ("elena_cammina", "elena_contenta", "elena_delusa"):
        g.posa = posa
        basi.add(g.elena_rect(campo).bottom)
        alti.add(g._elena[posa].get_height())
    assert len(basi) == 1, "cambiare posa fa saltare Elena"
    assert len(alti) == 1, "le tre pose non hanno la stessa altezza"


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1440, 1080)])
def test_anche_la_schermata_finale_tiene_elena_dentro_lo_schermo(size):
    """La testa tagliata si vedeva PRIMA sulla schermata della festa: Elena e'
    disegnata a tutta figura anche da `_disegna_finito`, che non passa dal campo
    di gioco e va quindi misurata a parte."""
    g = gioco(size=size)
    g.fase = "finito"
    g.disegna(pygame.Surface(size))
    rect = g.elena_finale_rect(size)
    assert rect.top >= 0 and rect.bottom <= size[1], (
        f"a {size} Elena esce dallo schermo nella schermata finale: {rect}"
    )


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1440, 1080)])
def test_la_scritta_finale_non_finisce_addosso_a_elena(size):
    """Riccardo l'ha vista sovrapposta l'8 settembre 2026: Elena arrivava a
    0,587 dello schermo e la prima riga di testo sta a 0,46."""
    g = gioco(size=size)
    g.fase = "finito"
    g.disegna(pygame.Surface(size))
    titolo = g.app.font_titolo.render(config.TITOLO_FINE_PARTITA, True, (0, 0, 0)).get_rect(
        center=(size[0] // 2, int(size[1] * config.ELENA_FINALE_TITOLO)))
    assert g.elena_finale_rect(size).bottom <= titolo.top, (
        f"a {size} Elena ({g.elena_finale_rect(size)}) finisce sotto la scritta {titolo}"
    )


def test_la_schermata_finale_dice_e_legge_la_stessa_cosa():
    """Cio' che si legge e cio' che si sente devono coincidere.

    Dal 10 settembre 2026 la clip e' quella CONDIVISA dai dieci giochi: questo
    gioco e' stato il primo a dire "Ottimo lavoro!" e ora lo dicono tutti. Qui si
    verifica che parta davvero a fine partita -- il caso della parete, dove il
    collegamento c'era ma la clip non era mai stata generata, insegna che la voce
    e' l'unica cosa che tace senza far cadere niente.

    Qui la partita finisce a vite finite, quindi dal 22 ottobre 2026 (E16) la
    frase e' "Riprovaci!", scritta e detta.
    """
    g = gioco()
    g.vite = 1
    _accendi(g, "a")
    g._digita("z")
    assert g.fase == "finito"
    detti = [tuple(s for s in slugs if s) for slugs in g.app.suoni.annunci]
    assert (config.SLUG_RIPROVA,) in detti, (
        f"la fine partita non annuncia la clip condivisa: {g.app.suoni.annunci}"
    )
    assert g.titolo_fine() == config.TITOLO_RIPROVA


# --- il cartellino della lettera ------------------------------------------------
# Il rifiuto rimpicciolisce con la distanza, la LETTERA NO: il gioco e' per
# ipovedenti e la lettera si tiene la piu' grande che il campo regge, uguale in
# tutti e tre i punti.
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1440, 1080)])
def test_il_cartellino_ha_la_stessa_misura_nei_tre_punti(size):
    g = gioco(size=size)
    campo = g._campo(size)
    misure = set()
    for punto in (0, 1, 2):
        g.rifiuto = _Rifiuto(punto, g.pool[0], punto)
        g.disegna(pygame.Surface(size))
        cartello, _, _ = g._rettangolo_cartello(campo)
        misure.add(cartello.size)
    assert len(misure) == 1, (
        f"a {size} il cartellino cambia misura fra i punti: {misure}"
    )


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1440, 1080)])
@pytest.mark.parametrize("punto", [0, 1, 2])
def test_il_cartellino_non_sfora_dal_campo(size, punto):
    g = gioco(size=size)
    g.rifiuto = _Rifiuto(punto, g.pool[0], punto)
    g.disegna(pygame.Surface(size))
    campo = g._campo(size)
    cartello, _, punta = g._rettangolo_cartello(campo)
    assert campo.contains(cartello), (
        f"a {size} il cartellino del punto {punto} esce dal campo: {cartello}"
    )
    assert cartello.bottom + punta <= g.rifiuto_rect(campo).bottom, (
        "la punta del fumetto non arriva al rifiuto"
    )


# --- la tappa (fase "festa") ---------------------------------------------------
def test_dopo_venti_rifiuti_si_raggiunge_la_tappa():
    g = gioco(1)
    for _ in range(config.ELENA_RIFIUTI_PER_TAPPA):
        _accendi(g, "a")
        g._digita("a")
    assert g.fase == "festa"
    assert g.tappe == 1
    assert g.app.suoni.annunci[-1] == (config.ELENA_SLUG_TAPPA, config.ELENA_SLUG_SFIDA)


def test_durante_la_festa_un_tasto_normale_non_fa_ripartire():
    g = gioco(1)
    g.fase = "festa"
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    assert g.fase == "festa"


def test_la_barra_spazio_durante_la_festa_riparte_senza_ricaricare_le_vite():
    g = gioco(1)
    g.fase = "festa"
    g.vite = 2
    g.raccolti = config.ELENA_RIFIUTI_PER_TAPPA
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"
    assert g.raccolti == 0
    assert g.vite == 2


def test_ogni_tappa_sale_di_velocita_fino_alla_massima():
    g = gioco(1)
    _velocita(g, "lento")
    g.fase = "festa"
    g._prosegui()
    assert g.velocita == "medio"
    g.fase = "festa"
    g._prosegui()
    assert g.velocita == "veloce"
    g.fase = "festa"
    g._prosegui()  # gia' alla massima: resta li', il viaggio continua comunque
    assert g.velocita == "veloce"
    assert g.fase == "gioca"


def test_la_salita_di_velocita_non_riscrive_l_impostazione_dell_educatrice():
    g = gioco(1)
    _velocita(g, "lento")
    g.app.impostazioni.velocita_gioco = "lento"
    g.fase = "festa"
    g._prosegui()
    assert g.velocita == "medio"
    assert g.app.impostazioni.velocita_gioco == "lento"


# --- fase "pronti" -------------------------------------------------------------
def test_il_gioco_nasce_in_pausa_e_resta_fermo():
    g = PuliziaBosco(AppFinta(), 1)
    assert g.fase == "pronti"
    g.aggiorna(1.0)
    assert g.rifiuto is None, "in pausa non deve comparire nessun rifiuto"
    assert g.spawn == 0


def test_entrare_annuncia_le_istruzioni_a_voce():
    g = PuliziaBosco(AppFinta(), 1)
    g.entra()
    assert g.app.suoni.annunci[-1] == (config.ELENA_SLUG_PRONTI,)


def test_la_barra_spazio_avvia_la_partita():
    g = PuliziaBosco(AppFinta(), 1)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"


def test_un_tasto_normale_durante_pronti_non_conta_come_errore():
    g = PuliziaBosco(AppFinta(), 1)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    assert g.vite == config.ELENA_VITE


def test_la_barra_spazio_non_suona_come_errore_arrivando_come_textinput():
    """pygame manda un TEXTINPUT(" ") dietro al KEYDOWN della barra spaziatrice
    (stessa nota in giochi/lupo.py e giochi/silvia.py)."""
    g = gioco(1)
    _accendi(g, "a")
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert g.vite == config.ELENA_VITE
    assert g.rifiuto is not None


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_pannello_pronti_sta_dentro_il_campo(size):
    g = PuliziaBosco(AppFinta(size=size), 1)
    superficie = pygame.Surface(size)
    g.disegna(superficie)  # non deve sollevare eccezioni ne' sforare (misurato sotto)
    campo = g._campo(size)
    pad = int(campo.height * config.GIOCO_PRONTI_MARGINE)
    dentro = campo.inflate(-2 * pad, -2 * pad)
    from giochi.gioco_base import font_righe, rettangolo_pannello
    font = font_righe(dentro, config.ELENA_ISTRUZIONI_PRONTI)
    pannello = rettangolo_pannello(config.ELENA_ISTRUZIONI_PRONTI, campo.center, font=font)
    assert campo.contains(pannello)


# --- record ---------------------------------------------------------------
def test_il_record_e_separato_dagli_altri_giochi(tmp_path):
    profilo = profili.crea_profilo("Prova", "marmotta", cartella=tmp_path)
    g = gioco(1, profilo=profilo)
    g.punteggio = 42
    for _ in range(config.ELENA_VITE):
        g._perdi_vita()
    assert profilo.stato_lezione(1).record("elena") == 42
    assert profilo.stato_lezione(1).record("lupo") == 0


# --- layout a piu' risoluzioni --------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_disegno_regge_a_ogni_risoluzione(size):
    g = gioco(1, size=size)
    superficie = pygame.Surface(size)
    g.disegna(superficie)  # non deve sollevare eccezioni


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_barra_vite_e_pulsanti_velocita_non_si_toccano(size):
    g = gioco(1, size=size)
    barra = g._barra_vite(size)
    for rect, _ in g._zone_velocita(size):
        assert not barra.colliderect(rect)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_conto_vite_sta_dentro_la_barra(size):
    g = gioco(1, size=size)
    g._prepara_asset(size)
    g.raccolti = 12345  # numero lungo apposta, per forzare il restringimento
    testo, font, sinistra, resto = g.conto_vite(size)
    assert font.size(testo)[0] <= resto.width


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_riga_di_fondo_non_entra_nel_campo(size):
    g = gioco(1, size=size)
    campo = g._campo(size)
    barra = g._barra_vite(size)
    assert barra.top >= campo.bottom - g._bordo(campo)


# --- le clip vocali coincidono con lo schermo -----------------------------------
@pytest.mark.parametrize("slug,testo", [
    (config.ELENA_SLUG_PRONTI, config.ELENA_ISTRUZIONI_PRONTI),
    (config.ELENA_SLUG_TAPPA, config.ELENA_FRASE_TAPPA),
    (config.ELENA_SLUG_SFIDA, config.ELENA_ISTRUZIONI_SFIDA),
])
def test_ogni_frase_ha_la_sua_clip_nel_manifesto(slug, testo):
    """Quello che si vede e quello che si sente non possono divergere."""
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    assert righe[slug] == testo.replace("\n", " ")


def test_il_titolo_del_gioco_ha_la_sua_clip_nel_manifesto():
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    assert righe["gioco_elena"] == "Pulisci il bosco"


# --- la scadenza del rifiuto (11 settembre 2026) --------------------------------
# Il decimo gioco e' nato senza scadenza: il rifiuto restava li' e il bambino
# poteva star fermo quanto voleva. Riccardo ha chiarito che era un ERRORE e non
# una semplificazione voluta, quindi ora ha il timer invisibile degli altri nove
# (la forma viene da `giochi/pastore.py`). Qui si collauda quello che non
# farebbe cadere niente: un timer che non scatta mai lascia il gioco identico a
# prima, e i 91 test che c'erano passavano tutti.
def _tempo(g: PuliziaBosco) -> float:
    return config.ELENA_VELOCITA[g.velocita]["tempo_visibile_s"]


def test_il_rifiuto_scade_e_costa_una_vita():
    g = gioco(1)
    _accendi(g, "a")
    g.aggiorna(_tempo(g) + 0.01)
    assert g.rifiuto is None, "il rifiuto scaduto deve andarsene da solo"
    assert g.vite == config.ELENA_VITE - 1
    assert "gioco_sbagliato" in g.app.suoni.eventi
    assert g.posa == "elena_delusa"
    assert g.raccolti == 0 and g.totale == 0


def test_un_attimo_prima_della_scadenza_il_rifiuto_e_ancora_li():
    """La rete dell'altro verso: un timer troppo corto si prenderebbe il
    rifiuto mentre il bambino lo sta ancora leggendo."""
    g = gioco(1)
    _accendi(g, "a")
    g.aggiorna(_tempo(g) - 0.01)
    assert g.rifiuto is not None
    assert g.vite == config.ELENA_VITE


def test_la_lettera_sbagliata_non_regala_tempo():
    """Il rifiuto resta (regola del gioco), ma il timer continua a correre:
    altrimenti pestare i tasti a caso sarebbe il modo di non scadere mai."""
    g = gioco(1)
    _accendi(g, "a")
    g.aggiorna(_tempo(g) * 0.9)
    g._digita("z")                      # sbagliata: il rifiuto resta
    assert g.rifiuto is not None
    g.aggiorna(_tempo(g) * 0.2)         # si supera comunque la scadenza
    assert g.rifiuto is None
    assert g.vite == config.ELENA_VITE - 2   # una per l'errore, una per la scadenza


def test_dopo_la_scadenza_il_rifiuto_successivo_arriva_da_solo():
    """La strada del rifiuto nuovo e' quella che c'era gia' (`pausa_s`)."""
    g = gioco(1)
    _accendi(g, "a")
    g.aggiorna(_tempo(g) + 0.01)
    assert g.rifiuto is None
    g.aggiorna(config.ELENA_VELOCITA[g.velocita]["pausa_s"] + 0.01)
    assert g.rifiuto is not None, "dopo la pausa deve comparire il rifiuto dopo"


def test_il_rifiuto_preso_azzera_il_timer_del_successivo():
    """Il tempo maturato sul rifiuto raccolto non si eredita: quello dopo
    nascerebbe gia' quasi scaduto."""
    g = gioco(1)
    _accendi(g, "a")
    g.aggiorna(_tempo(g) * 0.9)
    g._digita("a")
    g.aggiorna(config.ELENA_VELOCITA[g.velocita]["pausa_s"] + 0.01)
    assert g.rifiuto is not None
    g.aggiorna(_tempo(g) * 0.5)
    assert g.rifiuto is not None, "il rifiuto nuovo e' nato col timer gia' avviato"


def test_le_tre_velocita_hanno_un_tempo_visibile_e_sono_in_ordine():
    tempi = [config.ELENA_VELOCITA[nome]["tempo_visibile_s"]
             for nome in ("lento", "medio", "veloce")]
    assert tempi == sorted(tempi, reverse=True), tempi
    # Stessi numeri dei quattro giochi con la forma identica a questo: bersaglio
    # fermo in punti fissi, timer invisibile, lettera sul cartellino.
    for altro in (config.AQUILA_VELOCITA, config.PESCA_VELOCITA,
                  config.PASTORE_VELOCITA, config.LUNA_VELOCITA):
        assert tempi == [altro[n]["tempo_visibile_s"]
                         for n in ("lento", "medio", "veloce")]


def test_in_pausa_e_alla_festa_il_timer_non_corre():
    """Sotto il pannello la schermata e' ferma: un rifiuto non puo' scadere
    mentre il bambino legge le istruzioni."""
    for fase in ("pronti", "festa"):
        g = gioco(1)
        _accendi(g, "a")
        g.fase = fase
        g.aggiorna(_tempo(g) * 3)
        assert g.rifiuto is not None, fase
        assert g.vite == config.ELENA_VITE, fase


def test_il_cartellino_sparisce_insieme_al_rifiuto_scaduto():
    """La regola comune ai dieci: la lettera si vede solo quando il bersaglio
    e' fermo e c'e'. Qui non si muove niente, quindi basta che il cartellino se
    ne vada nello stesso fotogramma del rifiuto -- e' quello che si guarda."""
    size = SCHERMO
    g = gioco(1, size=size)
    _accendi(g, "a")
    campo = g._campo(size)
    tinta = tuple(tema.PALETTE_GIOCO["cartello"])
    acceso = pygame.Surface(size)
    g.disegna(acceso)                 # prepara anche il font della lettera
    cartello, _, _ = g._rettangolo_cartello(campo)

    def pixel_di_cartello(superficie):
        return sum(superficie.get_at((x, y))[:3] == tinta
                   for x in range(cartello.left, cartello.right)
                   for y in range(cartello.top, cartello.bottom))

    assert pixel_di_cartello(acceso) > 0, "il cartellino non era acceso nemmeno prima"

    g.aggiorna(_tempo(g) + 0.01)
    spento = pygame.Surface(size)
    g.disegna(spento)
    assert pixel_di_cartello(spento) == 0, "il cartellino resta acceso senza rifiuto"


def test_le_vite_finiscono_anche_solo_lasciando_scadere():
    g = gioco(1)
    for _ in range(config.ELENA_VITE):
        _accendi(g, "a")
        g.aggiorna(_tempo(g) + 0.01)
    assert g.vite == 0
    assert g.fase == "finito"


# --- niente alberi dietro Elena (E25 del piano di ottobre, 30 ottobre 2026) ----
_RUOLI_ALBERO = ("bosco_corteccia", "bosco_corteccia_scura", "bosco_chioma",
                 "bosco_chioma_scura")


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720), (1024, 768), (1280, 1024)])
def test_dietro_elena_non_c_e_nessun_albero(size):
    """L'educatrice: Elena sui tronchi marroni si leggeva male (capelli sul
    tronco 1,95:1). Il secondo ricalco toglie i due alberi a sinistra del
    sentiero e mette un abete fra Elena e il sentiero, che non deve toccarla.

    Si guardano i PIXEL: la sagoma vera di ogni posa contro la macchia dei colori
    d'albero della scena (tronchi e chiome), con un margine di 1 % del campo verso
    destra. Le proporzioni contano: Elena e' ancorata al campo e la scena no, quindi
    piu' lo schermo e' stretto piu' lei scivola verso l'abete. Il 5:4 e' il caso
    peggiore fra quelli comuni."""
    g = gioco(size=size)
    g._prepara_asset(size)
    campo = g._campo(size)
    scena = g.scena_rect(campo)
    P = tema.PALETTE_GIOCO
    colori = pygame.mask.Mask(g._scena.get_size())
    for ruolo in _RUOLI_ALBERO:
        colori.draw(pygame.mask.from_threshold(
            g._scena, pygame.Color(*P[ruolo]), (10, 10, 10, 255)), (0, 0))
    # Solo le MACCHIE, non le briciole: lo smoothscale mescola il nero dei contorni
    # col prato e con la terra, e qualche pixel isolato lungo la collina e il bordo
    # del sentiero esce del colore di un tronco (misurati: 1-3 px l'uno). Il tronco
    # piu' piccolo della scena, quello dell'abete, e' molte volte piu' grande.
    alberi = pygame.mask.Mask(g._scena.get_size())
    minima = 0.0001 * scena.width * scena.height
    for macchia in colori.connected_components():
        if macchia.count() >= minima:
            alberi.draw(macchia, (0, 0))
    margine = int(campo.width * 0.01)
    for posa in elena._POSE:
        g.posa = posa
        sagoma = pygame.mask.from_surface(g._elena[posa], 40)
        dove = g.elena_rect(campo).move(-scena.left, -scena.top)
        for spinta in (0, margine):
            addosso = alberi.overlap_area(sagoma, (dove.left + spinta, dove.top))
            assert addosso == 0, f"{posa}: {addosso} px di albero sotto Elena"
