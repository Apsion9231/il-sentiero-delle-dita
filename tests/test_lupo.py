"""Test del gioco "Le tracce del lupo" (terzo minigioco).

Le regole proprie di questo gioco sono tre, e sono quelle che gli altri due non
hanno: le impronte che si DISSOLVONO invece di cadere o scomparire di colpo, il
mondo che SCORRE (una zampata alla volta, sempre un passo piu' avanti, e la camera
che insegue) e la famiglia come traguardo che si ripete senza ricaricare le vite.

Ci sono poi tre invarianti che valgono quanto una regola di gioco:

- **nessun albero puo' finire dentro al corridoio del sentiero** — ne' sulla fascia
  ne' sulla striscia sopra dove va la lettera. La zampata sbiadisce, quindi un
  albero dietro traspare e la lettera si ritrova su fogliame verde, dove il nero fa
  5:1 invece di 16,8:1;
- **la camera non fa scatti**, che e' la richiesta da cui e' nato questo giro;
- **l'opacita' della lettera non scende mai** sotto `LUPO_ALFA_MIN_LETTERA`, che e'
  il punto in cui il nero composto sul manto tocca ancora 7:1.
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
from giochi.gioco_base import disegna_pronti
from giochi.lupo import TracceLupo, _Zampata, posto_step, sentiero_y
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


def gioco(numero: int = 3, profilo=None, size=SCHERMO) -> TracceLupo:
    """Un gioco gia' AVVIATO: quasi tutti i test collaudano la partita, non la
    schermata "pronti" che la precede (che ha i suoi test piu' sotto)."""
    g = TracceLupo(AppFinta(profilo, size), numero)
    g.fase = "gioca"
    return g


def _velocita(g: TracceLupo, nome: str) -> None:
    """La velocita' in corso e quella salvata insieme, come fa il pulsante."""
    g.app.impostazioni.velocita_gioco = nome
    g.velocita = nome


def _accendi(g: TracceLupo, carattere: str = "a", eta: float = 0.0) -> _Zampata:
    """Accende a mano la zampata del passo successivo."""
    g.zampata = _Zampata(g.passo + 1, carattere)
    g.zampata.t = eta
    return g.zampata


# --- pool di lettere ----------------------------------------------------------
def test_il_pool_viene_dalla_lezione_e_non_e_mai_vuoto():
    g = gioco(1)
    assert g.pool
    assert set(g.pool) <= set(g.app.lezioni.caratteri_fino_a(1))


def test_la_zampata_accesa_porta_una_lettera_del_pool_e_si_sente():
    g = gioco(3)
    g._genera()
    assert g.zampata is not None
    assert g.zampata.carattere in g.pool
    assert g.app.suoni.annunci, "la lettera che compare va letta a voce"


# --- regole -------------------------------------------------------------------
def test_la_lettera_giusta_non_toglie_vite_e_da_punti():
    g = gioco()
    zampata = _accendi(g, "e")
    g._digita("e")
    assert g.zampata is None
    assert g.vite == config.LUPO_VITE
    assert g.punteggio == g._punti_orma()
    assert g.orme == 1 and g.totale == 1
    assert g.passo == zampata.indice
    assert "gioco_preso" in g.app.suoni.eventi


def test_la_lettera_sbagliata_toglie_una_vita_e_la_zampata_resta():
    g = gioco()
    zampata = _accendi(g, "e")
    g._digita("z")
    assert g.zampata is zampata, "sbagliando la zampata non sparisce"
    assert g.vite == config.LUPO_VITE - 1
    assert g.punteggio == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_la_zampata_dissolta_toglie_una_vita_e_non_fa_avanzare_il_passo():
    g = gioco()
    _accendi(g, "a")
    prima = g.passo
    g.aggiorna(g._preset()["durata_orma_s"] + 0.01)
    assert g.zampata is None
    assert g.vite == config.LUPO_VITE - 1
    assert g.orme == 0 and g.passo == prima, "i venti passi si fanno indovinando"


def test_a_vite_esaurite_la_partita_finisce():
    g = gioco()
    for _ in range(config.LUPO_VITE):
        _accendi(g, "a")
        g._digita("z")
    assert g.vite == 0
    assert g.fase == "finito"
    assert g.zampata is None


def test_battere_col_sentiero_pulito_non_costa_una_vita():
    g = gioco()
    assert g.zampata is None
    g._digita("a")
    assert g.vite == config.LUPO_VITE
    assert g.punteggio == 0


def test_finita_la_partita_i_tasti_non_cambiano_il_punteggio():
    g = gioco()
    g._finisci()
    g._digita("a")
    assert g.punteggio == 0


def test_l_eta_della_zampata_cresce_col_tempo():
    g = gioco()
    zampata = _accendi(g, "a")
    g.aggiorna(0.5)
    assert zampata.t == pytest.approx(0.5)


@pytest.mark.parametrize("velocita", ["lento", "medio", "veloce"])
def test_la_velocita_decide_quanto_dura_una_zampata(velocita):
    g = gioco()
    _velocita(g, velocita)
    _accendi(g, "a")
    g.aggiorna(config.LUPO_VELOCITA[velocita]["durata_orma_s"] - 0.05)
    assert g.zampata is not None
    g.aggiorna(0.1)
    assert g.zampata is None


@pytest.mark.parametrize("velocita", ["lento", "medio", "veloce"])
def test_i_punti_seguono_la_velocita(velocita):
    g = gioco()
    _velocita(g, velocita)
    _accendi(g, "a")
    g._digita("a")
    assert g.punteggio == config.LUPO_PUNTI_ORMA[velocita]


# --- una zampata alla volta, sempre avanti ------------------------------------
def test_una_sola_zampata_alla_volta():
    g = gioco()
    g._genera()
    prima = g.zampata
    g._genera()
    assert g.zampata is prima, "finche' c'e' un bersaglio non ne nasce un altro"


def test_al_punto_di_partenza_non_ci_sono_impronte():
    """Punto 10 della richiesta: il lupo parte da neve pulita."""
    g = gioco()
    assert g.zampata is None and not g.scia
    g._genera()
    assert g.zampata.indice == 1, "la prima zampata nasce un passo piu' avanti"
    partenza = posto_step(0)[0]
    for fx, _, _ in g.zampata.impronte:
        assert fx > partenza


def test_la_zampata_nasce_sempre_un_passo_avanti_al_lupo():
    g = gioco()
    for atteso in range(1, 6):
        g._genera()
        assert g.zampata.indice == atteso
        g._digita(g.zampata.carattere)
    assert g.passo == 5


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_ogni_zampata_nasce_dentro_al_campo(size):
    """Il bersaglio non puo' MAI accendersi fuori dallo schermo.

    E' il bug trovato da Riccardo al primo branco: fermo accanto alla famiglia il
    lupo sta a 20,17 passi, la zampata nasce a `passo + 1` = 22 e cadeva a 1,83
    passi da lui — oltre il bordo destro, col suo tempo che scorreva senza che
    nessuno la potesse vedere. Si simula una partita intera a 60 fps.
    """
    g = gioco()
    g._prepara_asset(size)
    campo = g._campo(size)
    spazio = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)
    viste = 0
    for _ in range(60 * 240):
        prima = g.zampata
        g.aggiorna(1 / 60)
        if g.zampata is not None and g.zampata is not prima:
            viste += 1
            for fx, fy, nome in g.zampata.impronte:
                orma = g._piu_vicina(g._orme_scalate[nome], fy, config.LUPO_QUOTE_LUPO)
                rect = orma.get_rect(midbottom=g._punto(campo, (fx, fy)))
                assert campo.contains(rect.clip(campo)) and rect.width == rect.clip(campo).width, \
                    f"zampata {g.zampata.indice} accesa fuori dal campo"
            g._digita(g.zampata.carattere)
        if g.fase == "festa":
            g.gestisci_evento(spazio)
        if g.fase == "finito":
            break
    assert viste > config.LUPO_ORME_PER_BRANCO, "la partita dev'essere andata oltre un branco"


def test_dopo_la_festa_il_lupo_oltrepassa_la_famiglia():
    """Se restasse fermo accanto a lei, il passo dopo cadrebbe fuori campo."""
    g = gioco()
    _fino_alla_famiglia(g)
    famiglia = g._posto_famiglia()[0]    # dopo lo spazio `branchi` sale e indica la prossima
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.meta[0] > famiglia, "riparte a camminare, non resta li'"
    assert g.meta == posto_step(g.passo)


def test_la_zampata_non_si_accende_mentre_il_lupo_cammina():
    g = gioco()
    _accendi(g, "a")
    g._digita("a")
    assert g.posto != g.meta, "il lupo si e' messo in marcia"
    for _ in range(60):
        g.aggiorna(1 / 60)
        if g.zampata is not None:
            assert g.posto == g.meta, "il bersaglio si accende a lupo fermo"
            return
    raise AssertionError("nessuna zampata accesa in un secondo")


def test_le_impronte_stanno_sul_sentiero():
    g = gioco()
    g._genera()
    for fx, fy, _ in g.zampata.impronte:
        scarto = abs(fy - sentiero_y(fx))
        assert scarto <= config.LUPO_ZAMPATA_SCARTO + 1e-9


def test_le_impronte_sono_quattro_o_cinque_e_sempre_le_stesse():
    minimo, massimo = config.LUPO_IMPRONTE_PER_STEP
    for indice in range(1, 30):
        una = _Zampata(indice, "a")
        altra = _Zampata(indice, "b")
        assert minimo <= len(una.impronte) <= massimo
        assert una.impronte == altra.impronte, "lo stesso passo si disegna uguale"


def test_la_scia_non_cresce_all_infinito():
    g = gioco()
    for _ in range(config.LUPO_SCIA_PASSI + 4):
        g._genera()
        g._digita(g.zampata.carattere)
    assert len(g.scia) == config.LUPO_SCIA_PASSI


# --- il lupo e la camera ------------------------------------------------------
def test_il_lupo_va_sulle_impronte_indovinate_e_non_si_muove_se_sbaglia():
    g = gioco()
    _accendi(g, "a")
    g._digita("z")
    assert g.meta == g.posto, "sbagliando resta dov'e'"
    zampata = _accendi(g, "a")
    g._digita("a")
    assert g.meta == posto_step(zampata.indice)


def test_il_lupo_resta_sempre_sul_sentiero():
    g = gioco()
    _accendi(g, "a")
    g._digita("a")
    for _ in range(40):
        g.aggiorna(1 / 60)
        assert g.posto[1] == pytest.approx(sentiero_y(g.posto[0]))


def test_la_camera_non_fa_mai_uno_scatto():
    """La richiesta da cui e' nato questo giro: "scorre in modo fluido"."""
    g = gioco()
    tetto = config.LUPO_ANDATURA / 60 * 1.5   # mai piu' veloce del lupo, con margine
    for _ in range(12):
        g._genera()
        g._digita(g.zampata.carattere)
        for _ in range(60):
            prima = g.camera
            g.aggiorna(1 / 60)
            assert abs(g.camera - prima) <= tetto


def test_la_camera_insegue_il_lupo_e_lo_raggiunge():
    g = gioco()
    _accendi(g, "a")
    g._digita("a")
    for _ in range(300):
        g.aggiorna(1 / 60)
    assert g.camera == pytest.approx(g.posto[0] - config.LUPO_LUPO_A_SCHERMO, abs=1e-3)


def test_quello_che_sta_in_fondo_e_piu_piccolo():
    g = gioco()
    assert g._scala(config.LUPO_QUOTA_LONTANA) < g._scala(config.LUPO_QUOTA_VICINA)


def test_le_impronte_rimpiccioliscono_meno_di_tutto_il_resto():
    g = gioco()
    quota = config.LUPO_QUOTA_LONTANA
    assert g._scala_orma(quota) > g._scala(quota)


# --- la famiglia --------------------------------------------------------------
def test_dopo_venti_passi_si_raggiunge_la_famiglia():
    g = gioco()
    for _ in range(config.LUPO_ORME_PER_BRANCO):
        assert g.fase == "gioca"
        g._genera()
        g._digita(g.zampata.carattere)
    assert g.fase == "festa"
    assert g.orme == config.LUPO_ORME_PER_BRANCO
    assert "gioco_sentiero" in g.app.suoni.eventi


def test_la_famiglia_aspetta_oltre_il_ventesimo_passo():
    g = gioco()
    assert g._passo_famiglia() == config.LUPO_ORME_PER_BRANCO
    traguardo = posto_step(config.LUPO_ORME_PER_BRANCO)[0]
    assert g._posto_famiglia()[0] > traguardo


def _fino_alla_famiglia(g: TracceLupo) -> None:
    for _ in range(config.LUPO_ORME_PER_BRANCO):
        g._genera()
        g._digita(g.zampata.carattere)


def test_durante_la_festa_la_famiglia_non_si_sposta():
    """`branchi` sale solo alla ripartenza: alzarlo prima farebbe sparire in avanti
    proprio la famiglia intorno a cui si sta facendo festa."""
    g = gioco()
    _fino_alla_famiglia(g)
    dove = g._posto_famiglia()
    for _ in range(120):
        g.aggiorna(1 / 60)
    assert g.fase == "festa", "la festa non scade da sola: aspetta la barra spaziatrice"
    assert g._posto_famiglia() == dove
    # Il lupo si ferma ACCANTO alla famiglia, non sopra: mandandolo sul loro punto
    # le sagome si sovrappongono e la festa diventa un groviglio di lupi.
    assert g.meta == g._posto_incontro()
    assert 0 < dove[0] - g.meta[0] <= config.LUPO_PASSO_STEP


def test_la_barra_spazio_fa_ripartire_il_viaggio_senza_ricaricare_le_vite():
    g = gioco()
    g.vite = 2
    _fino_alla_famiglia(g)
    prima_camera = g.camera
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"
    assert g.branchi == 1
    assert g.orme == 0
    assert g.vite == 2, "le vite non si ricaricano"
    assert g.passo > config.LUPO_ORME_PER_BRANCO, "si prosegue, non si riparte da capo"
    assert g.camera >= prima_camera, "nessun salto all'indietro della camera"
    assert g._passo_famiglia() == 2 * config.LUPO_ORME_PER_BRANCO


def test_ogni_viaggio_va_a_una_velocita_piu_alta_fino_alla_massima():
    """lento -> medio -> veloce, e poi si continua a veloce: la scala finisce, i
    viaggi no. A chiudere la partita restano solo le vite."""
    g = gioco()
    _velocita(g, "lento")
    for attesa in ("medio", "veloce", "veloce", "veloce"):
        _fino_alla_famiglia(g)
        assert g.fase == "festa"
        g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
        assert g.fase == "gioca", "alla velocita' massima si va avanti lo stesso"
        assert g._nome_velocita() == attesa
    assert g.branchi == 4


def test_chi_parte_gia_veloce_puo_comunque_fare_altri_branchi():
    g = gioco()
    _velocita(g, "veloce")
    _fino_alla_famiglia(g)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"
    assert g._nome_velocita() == "veloce"


def test_la_salita_di_velocita_non_riscrive_l_impostazione_dell_educatrice():
    g = gioco()
    _velocita(g, "lento")
    _fino_alla_famiglia(g)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g._nome_velocita() == "medio"
    assert g.app.impostazioni.velocita_gioco == "lento", \
        "l'impostazione dell'educatrice non si tocca alle sue spalle"


def test_i_tasti_normali_non_fanno_ripartire_la_festa():
    g = gioco()
    _fino_alla_famiglia(g)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a))
    assert g.fase == "festa"
    assert g.vite == config.LUPO_VITE, "battere durante la festa non costa vite"


# --- contrasto ----------------------------------------------------------------
def test_l_alfa_della_lettera_non_scende_mai_sotto_il_pavimento():
    g = gioco()
    zampata = _accendi(g, "a")
    durata = g._preset()["durata_orma_s"]
    pavimento = int(255 * config.LUPO_ALFA_MIN_LETTERA)
    for passo in range(0, 41):
        zampata.t = durata * passo / 40
        assert g._alfa_lettera() >= pavimento
    zampata.t = durata * 2      # oltre la scadenza, se mai ci arrivasse
    assert g._alfa_lettera() >= pavimento


def test_la_lettera_sbiadisce_ma_meno_delle_impronte():
    g = gioco()
    zampata = _accendi(g, "a")
    zampata.t = g._preset()["durata_orma_s"] * 0.9
    alfa_impronte = int(255 * (1.0 - zampata.t / g._preset()["durata_orma_s"]))
    assert alfa_impronte < g._alfa_lettera() < 255


# --- il bosco -----------------------------------------------------------------
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_nessun_albero_entra_nel_corridoio_del_sentiero(size):
    """L'invariante grafica che vale quanto una regola.

    Si prova sui RETTANGOLI VERI degli alberi gia' scalati, non su una stima delle
    proporzioni: e' proprio una stima ad aver lasciato passare un abete dietro a
    un'orma al giro scorso.
    """
    g = gioco()
    g._prepara_asset(size)
    campo = g._campo(size)
    alto, basso = g._corridoio(size)
    cima = campo.top + campo.height * alto
    fondo = campo.top + campo.height * basso
    visti = 0
    for indice in range(0, 24):
        for _, fy, img in g._piastrella(indice, size):
            base = campo.top + campo.height * fy
            assert not (base > cima and base - img.get_height() < fondo)
            visti += 1
    assert visti > 200, "il bosco dev'essere fitto, non due alberi in croce"


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_nessun_albero_viene_tagliato_dal_bordo_alto(size):
    """Richiesta di Riccardo: "non tagliare mai gli alberi".

    Un abete con la cima tranciata di netto dalla cornice non e' un abete lontano,
    e' un errore di disegno.
    """
    g = gioco()
    g._prepara_asset(size)
    campo = g._campo(size)
    for indice in range(0, 24):
        for _, fy, img in g._piastrella(indice, size):
            cima = campo.top + campo.height * fy - img.get_height()
            assert cima >= campo.top + g._bordo(campo)


def test_il_corridoio_lascia_spazio_alla_lettera():
    """Sopra le impronte ci deve stare tutta la lettera, piu' un margine."""
    g = gioco()
    alto, basso = g._corridoio(SCHERMO)
    campo_h = SCHERMO[1] * config.LUPO_FRAZIONE_CAMPO[3]
    alto_lettera = g._corpo_lettera(SCHERMO) / campo_h
    cima_impronte = (config.LUPO_SENTIERO_CENTRO - config.LUPO_SENTIERO_AMPIEZZA
                     - config.LUPO_ZAMPATA_SCARTO - config.LUPO_ORMA_SU_CAMPO)
    assert cima_impronte - alto <= 1e-9 + alto_lettera + config.LUPO_LETTERA_SOPRA \
        + config.LUPO_BOSCO_MARGINE
    assert alto < cima_impronte - alto_lettera
    assert basso > config.LUPO_SENTIERO_CENTRO + config.LUPO_SENTIERO_AMPIEZZA


def test_il_bosco_e_lo_stesso_a_ogni_partita_ma_cambia_mentre_si_avanza():
    uno, due = gioco(), gioco()
    uno._prepara_asset(SCHERMO)
    due._prepara_asset(SCHERMO)
    posti = lambda g, i: [(fx, fy) for fx, fy, _ in g._piastrella(i, SCHERMO)]  # noqa: E731
    assert posti(uno, 5) == posti(due, 5), "un bambino che rigioca ritrova la stessa scena"
    scostati = [(fx - 5 * config.LUPO_TILE_LARGHEZZA, fy) for fx, fy in posti(uno, 5)]
    altri = [(fx - 6 * config.LUPO_TILE_LARGHEZZA, fy) for fx, fy in posti(uno, 6)]
    assert scostati != altri, "due piastrelle diverse non sono la stessa foresta"


def test_le_piastrelle_lontane_non_restano_in_memoria():
    """Il viaggio non ha una fine prestabilita: la cache non puo' crescere sempre."""
    g = gioco()
    g._prepara_asset(SCHERMO)
    for passo in range(0, 60):
        g.camera = passo * config.LUPO_PASSO_STEP
        g._bosco_visibile(SCHERMO)
    assert len(g._piastrelle) <= 10


# --- record e disegno ---------------------------------------------------------
def test_il_record_e_separato_da_quello_degli_altri_giochi(tmp_path):
    profilo = profili.crea_profilo("Ada", "lupo", cartella=tmp_path)
    profilo.stato_lezione(3).record_giochi["marmotte"] = 99
    g = gioco(3, profilo)
    g.punteggio = 7
    g._finisci()
    stato = profilo.stato_lezione(3)
    assert stato.record("lupo") == 7
    assert stato.record("marmotte") == 99  # intatto
    assert g.record_battuto is True
    assert g.app.salvataggi == 1


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_il_disegno_regge_le_due_risoluzioni(size):
    g = gioco()
    superficie = pygame.Surface(size)
    g._genera()
    g.scia = [_Zampata(i, "a") for i in (1, 2)]
    g.disegna(superficie)
    g.fase = "festa"
    g.disegna(superficie)
    g.fase = "finito"
    g.disegna(superficie)


# --- la riga di fondo: VITE, ALLA FAMIGLIA e i pulsanti sulla stessa riga ------
# Portato dall'orso/Silvia il 29 agosto 2026: VITE e ALLA FAMIGLIA stavano in due
# barre affiancate su una riga tutta loro, sopra i pulsanti della velocita' su
# un'altra; ora sono un conto solo dentro la barra delle vite, e la riga libera
# passa al campo di gioco (vedi `LUPO_FRAZIONE_CAMPO` in config.py).
@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_barra_vite_e_pulsanti_stanno_sulla_stessa_riga_senza_toccarsi(size):
    """La larghezza della barra e' un massimo che si blocca contro i pulsanti,
    se no a 4:3 ci finisce sotto (stessa guardia dell'orso e di Silvia)."""
    g = gioco(size=size)
    barra = g._barra_vite(size)
    for rect, _ in g._zone_velocita(size):
        assert not barra.colliderect(rect)
        assert barra.top <= rect.centery <= barra.bottom
    assert barra.bottom <= size[1]


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_il_conto_delle_vite_sta_dentro_la_barra(size):
    """A 4:3 la barra si accorcia contro i pulsanti e "ALLA FAMIGLIA 0/20"
    finirebbe tagliato: il corpo si misura nello spazio che resta davvero."""
    g = gioco(size=size)
    g.disegna(pygame.Surface(size))
    testo, font, sinistra, _ = g.conto_vite(size)
    assert sinistra + font.size(testo)[0] <= g._barra_vite(size).right


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_la_riga_di_fondo_non_entra_nel_campo(size):
    g = gioco(size=size)
    campo = g._campo(size)
    assert not campo.colliderect(g._barra_vite(size))
    for rect, _ in g._zone_velocita(size):
        assert not campo.colliderect(rect)


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_il_cartello_della_festa_non_copre_ne_il_lupo_ne_la_famiglia(size):
    """Richiesta di Riccardo: la scritta dell'incontro non deve sovrapporsi ai lupi."""
    g = gioco()
    superficie = pygame.Surface(size)
    _fino_alla_famiglia(g)
    for _ in range(600):            # il lupo arriva fino alla famiglia
        g.aggiorna(1 / 60)
    g.disegna(superficie)
    campo = g._campo(size)
    lupo = g._lupo_corrente().get_rect(midbottom=g._punto(campo, g.posto))
    famiglia = g._pezzi["famiglia"].get_rect(
        midbottom=g._punto(campo, g._posto_famiglia()))
    # Si ricostruisce il cartello con la stessa aritmetica del disegno.
    pad = max(8, int(campo.height * 0.030))
    assert g._cima_lupi(campo) - pad > campo.top, "il cartello ci deve stare sopra"
    assert min(lupo.top, famiglia.top) == g._cima_lupi(campo)


# --- bersaglio maiuscolo: il MAIUSC si preme davvero (29 agosto 2026) ---------
# Una lettera maiuscola e' un tasto che si fa col MAIUSC, come "!" si fa con
# MAIUSC+1: se il bersaglio e' "!" e il bambino preme "1" e' un errore, e per la
# stessa ragione se il bersaglio e' "A" premere "a" e' un errore. Vale in tutti e
# cinque i giochi ed e' quello che gia' faceva l'esercizio Tasti.
PRIMA_LEZIONE_MAIUSCOLE = 8


def test_dalla_lezione_otto_il_pool_contiene_maiuscole():
    """Se smettesse di essere vero, i due test qui sotto non proverebbero piu'
    niente pur continuando a passare."""
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    assert any(c.isupper() for c in g.pool)


def test_un_bersaglio_maiuscolo_si_prende_col_maiusc():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _accendi(g, "A")
    g._digita("A")  # il bambino ha premuto MAIUSC+a
    assert g.orme == 1
    assert "gioco_sbagliato" not in g.app.suoni.eventi


def test_un_bersaglio_maiuscolo_NON_si_prende_con_la_minuscola():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _accendi(g, "A")
    g._digita("a")
    assert not (g.orme == 1)
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_un_bersaglio_minuscolo_NON_si_prende_col_maiusc():
    """L'altro verso: la maiuscola premuta a sproposito e' un errore come un
    altro, se no il MAIUSC diventa un tasto che non sbaglia mai."""
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _accendi(g, "a")
    g._digita("A")
    assert not (g.orme == 1)
    assert "gioco_sbagliato" in g.app.suoni.eventi


# --- la fase "pronti" (29 agosto 2026) -----------------------------------------
def test_il_gioco_nasce_in_pausa_e_resta_fermo():
    g = TracceLupo(AppFinta(), 3)
    assert g.fase == "pronti"
    posto, camera = g.posto, g.camera
    for _ in range(600):
        g.aggiorna(1 / 60)
    assert g.zampata is None, "la schermata resta ferma finche' non si preme la barra"
    assert g.posto == posto and g.camera == camera


def test_entrare_annuncia_le_istruzioni_a_voce():
    g = TracceLupo(AppFinta(), 3)
    g.entra()
    assert (config.LUPO_SLUG_PRONTI,) in g.app.suoni.annunci


def test_la_barra_spazio_avvia_la_partita():
    g = TracceLupo(AppFinta(), 3)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"


def test_un_tasto_normale_durante_pronti_non_conta_come_errore():
    g = TracceLupo(AppFinta(), 3)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    assert g.fase == "pronti"
    assert g.app.suoni.eventi == []


def test_la_barra_spazio_non_suona_come_un_errore_con_una_zampata_attiva():
    """Stesso bug del report di Riccardo su marmotte/orso, verificato qui col
    caso piu' esigente: una zampata vera in scena, non il campo vuoto. pygame
    manda anche un TEXTINPUT(" ") dietro al KEYDOWN della barra spaziatrice, e
    senza lo scarto in gestisci_evento sarebbe stato letto come una lettera
    sbagliata."""
    g = TracceLupo(AppFinta(), 3)
    g.fase = "gioca"
    zampata = _accendi(g, "a")
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert g.zampata is zampata
    assert g.vite == config.LUPO_VITE
    assert g.app.suoni.eventi == []


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_il_pannello_pronti_sta_dentro_al_campo(size):
    g = gioco()
    g.fase = "pronti"
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    campo = g._campo(size)
    pannello = disegna_pronti(schermo, campo, config.LUPO_ISTRUZIONI_PRONTI)
    assert campo.contains(pannello)


def test_il_campo_e_cresciuto_liberando_lo_spazio_del_sottotitolo():
    """Il sottotitolo nell'intestazione non c'e' piu': quello spazio va al campo."""
    campo = widget.riquadro(config.LUPO_FRAZIONE_CAMPO, SCHERMO)
    assert campo.top < int(SCHERMO[1] * 0.13), "il campo doveva salire di piu'"


def test_le_istruzioni_pronti_hanno_la_loro_clip_nel_manifesto():
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(
        encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    atteso = config.LUPO_ISTRUZIONI_PRONTI.replace("\n", " ")
    assert righe[config.LUPO_SLUG_PRONTI] == atteso
