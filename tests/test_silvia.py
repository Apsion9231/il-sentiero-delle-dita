"""Test del gioco "Lo zaino di Silvia" (quinto minigioco).

Le regole proprie di questo gioco, quelle che gli altri quattro non hanno:

- si digita una PAROLA e non una lettera, quindi il progresso e' un prefisso e si
  colora man mano (richiesta di Riccardo, 16 agosto 2026);
- **una lettera sbagliata non costa una vita** (`SILVIA_VITA_SU_ERRORE` falso, dove
  orso e aquila ce l'hanno vero): quattro o cinque battute per parola brucerebbero
  tutte e cinque le vite dentro una parola sola;
- le due schermate parlate **non accettano la barra spaziatrice prima che la guida
  abbia finito di parlare** (punto 9 della richiesta). E' l'unico punto dell'app in
  cui un input aspetta la fine di una clip, e senza test si romperebbe alla prima
  rigenerazione delle voci;
- il tempo che resta e' **quanto e' scesa la parola**, ed e' la quinta risposta alla
  stessa domanda dopo marmotte, orso, lupo e aquila.

E tre invarianti che valgono quanto una regola:

- **il cartellino resta sempre dentro il campo**, per tutta la caduta: un bersaglio
  col suo tempo che scorre mentre nessuno lo puo' leggere e' il bug peggiore
  possibile qui;
- **la salita di velocita' non viene persistita**: e' della partita, non
  dell'educatrice, che altrimenti se la ritroverebbe cambiata alla lezione dopo;
- **le parole di un viaggio sono tutte diverse** e della fascia di lunghezza della
  velocita' in corso.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import random

import pygame
import pytest

import config
from core import profili
from core.impostazioni import Impostazioni
from core.lezioni import carica_lezioni
from core.parole import slug_parola
from giochi.silvia import (
    _ARRIVO_TESTA,
    _CICLO_PASSI,
    _FOGLIO_RIFUGIO,
    _FOGLIO_SENTIERO,
    _RUOLI_RIFUGIO,
    _RUOLI_SENTIERO,
    _SCENA_SENTIERO,
    NOME_GIOCO,
    ZainoSilvia,
    _Parola,
    _fondale,
    arrivo_x,
    fascia_di,
    partenza_x,
    zone_arrivo,
)
from ui import tema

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
    def __init__(self, durata: float = 2.0):
        self.annunci: list[tuple[str, ...]] = []
        self.eventi: list[str] = []
        self.voci_fermate = 0
        self.durata = durata

    def annuncia(self, *slugs: str, fallback: str | None = None) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str) -> None:
        self.eventi.append(evento)

    def durata_voce(self, *slugs: str) -> float:
        # Una durata PER CLIP, non una durata sola: dal 29 agosto 2026 l'intro
        # ne accoda due e aspetta solo la prima, e con un finto che ignora
        # quante gliene chiedi quella distinzione non si potrebbe collaudare.
        return self.durata * len([s for s in slugs if s])

    def ferma_voce(self) -> None:
        self.voci_fermate += 1


class AppFinta:
    def __init__(self, profilo=None, size=SCHERMO):
        self.lezioni = carica_lezioni()
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(size)
        self.impostazioni = Impostazioni()
        self.profilo_attivo = profilo
        self.salvataggi = 0
        self.chiusure = 0
        altezza = size[1]
        self.font_titolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_PICCOLO))

    def salva_profilo_attivo(self) -> None:
        self.salvataggi += 1

    def pop(self) -> None:
        self.chiusure += 1


def gioco(numero: int = 5, profilo=None, velocita: str = "lento",
          size=SCHERMO) -> ZainoSilvia:
    app = AppFinta(profilo, size)
    app.impostazioni.velocita_gioco = velocita
    return ZainoSilvia(app, numero)


def in_cammino(velocita: str = "lento", **kwargs) -> ZainoSilvia:
    """Un gioco gia' in marcia, saltando la schermata d'ingresso."""
    g = gioco(velocita=velocita, **kwargs)
    g.fase = "cammino"
    g.attesa = 0.0
    return g


def _tasto(codice: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=codice)


def _scrivi(g: ZainoSilvia, testo: str) -> None:
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=testo))


# --- il corpus si adatta alla lezione (29 agosto 2026) ------------------------
# Prima di quel giorno questo gioco era l'unico dei cinque a ignorare
# `caratteri_fino_a`: serviva sempre tutte le parole, quindi chiedeva lettere non
# ancora insegnate alle lezioni 1-4 e dalla 5 in su non cambiava mai piu'.
def test_le_parole_servite_usano_solo_i_tasti_della_lezione():
    lezioni = carica_lezioni()
    for numero in lezioni.numeri:
        ammessi = lezioni.caratteri_fino_a(numero)
        for velocita in config.SILVIA_LUNGHEZZA_PER_VELOCITA:
            g = gioco(numero=numero, velocita=velocita)
            assert g.coda
            for parola in g.coda:
                fuori = {c for c in parola if c not in ammessi}
                assert not fuori, (
                    f"lezione {numero}: {parola!r} usa {sorted(fuori)}, "
                    f"che il bambino non ha ancora visto"
                )


def test_una_lezione_alta_serve_parole_che_una_bassa_non_puo_servire():
    """L'altro verso: il filtro non deve solo togliere, deve anche far entrare
    qualcosa di nuovo, se no il gioco resta fermo come lo era."""
    bassa = set(gioco(numero=5, velocita="veloce").corpus.fino_a(
        config.SILVIA_LUNGHEZZA_MAX, carica_lezioni().caratteri_fino_a(5)))
    alta = set(gioco(numero=9, velocita="veloce").corpus.fino_a(
        config.SILVIA_LUNGHEZZA_MAX, carica_lezioni().caratteri_fino_a(9)))
    assert alta - bassa


def test_una_parola_col_maiuscolo_vuole_il_maiusc_sulla_prima_lettera():
    """Dalla lezione 8 il corpus contiene nomi propri, quindi la prima lettera si
    batte col MAIUSC -- come "!" si fa con MAIUSC+1. Il resto della parola e'
    minuscolo e si batte normalmente."""
    g = in_cammino(numero=8)
    g._genera(g._campo(SCHERMO))
    g.parola.testo = "Roma"
    g.parola.digitati = 0
    for lettera in "Roma":
        _scrivi(g, lettera)
    assert g.parola is None          # completata
    assert g.fatte == 1
    assert "gioco_sbagliato" not in g.app.suoni.eventi


def test_una_parola_col_maiuscolo_NON_si_digita_tutta_in_minuscolo():
    g = in_cammino(numero=8)
    g._genera(g._campo(SCHERMO))
    g.parola.testo = "Roma"
    g.parola.digitati = 0
    _scrivi(g, "r")
    assert g.parola.digitati == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_le_parole_vengono_dal_corpus_e_sono_della_fascia_giusta():
    for velocita, lunghezza in config.SILVIA_LUNGHEZZA_PER_VELOCITA.items():
        g = gioco(velocita=velocita)
        assert g.coda
        assert all(p in g.corpus.tutte for p in g.coda)
        assert all(len(p) <= lunghezza for p in g.coda)


def test_le_parole_di_un_viaggio_sono_tutte_diverse():
    g = gioco()
    assert len(set(g.coda)) == len(g.coda) == config.SILVIA_PAROLE_PER_VIAGGIO


def test_la_parola_che_esce_viene_letta_a_voce():
    g = in_cammino()
    g._genera(g._campo(SCHERMO))
    assert (slug_parola(g.parola.testo),) in g.app.suoni.annunci


# --- digitazione --------------------------------------------------------------
def test_una_lettera_giusta_avanza_di_uno():
    g = in_cammino()
    g._genera(g._campo(SCHERMO))
    g.parola.testo = "casa"
    _scrivi(g, "c")
    assert g.parola.digitati == 1


def test_una_lettera_sbagliata_non_avanza_e_non_toglie_vite():
    """La regola che distingue questo gioco da orso e aquila."""
    g = in_cammino()
    g._genera(g._campo(SCHERMO))
    g.parola.testo = "casa"
    _scrivi(g, "z")
    assert g.parola.digitati == 0
    assert g.vite == config.SILVIA_VITE
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_la_parola_non_si_perde_per_una_lettera_sbagliata():
    g = in_cammino()
    g._genera(g._campo(SCHERMO))
    g.parola.testo = "casa"
    _scrivi(g, "c")
    _scrivi(g, "z")
    _scrivi(g, "a")
    assert g.parola is not None
    assert g.parola.digitati == 2


def test_la_parola_completata_da_punti_e_avanza_il_conto():
    g = in_cammino()
    g._genera(g._campo(SCHERMO))
    g.parola.testo = "casa"
    for lettera in "casa":
        _scrivi(g, lettera)
    assert g.parola is None
    assert g.fatte == 1
    assert g.totali == 1
    assert g.punteggio == config.SILVIA_PUNTI_PAROLA["lento"]
    assert "gioco_preso" in g.app.suoni.eventi


def test_la_maiuscola_a_sproposito_e_un_errore():
    """Fino al 29 agosto 2026 qui si pretendeva il contrario ("le maiuscole
    valgono come minuscole"). Riccardo ha chiesto il confronto esatto in tutti e
    cinque i giochi: se il MAIUSC non sbagliasse mai, non ci sarebbe niente da
    imparare a premerlo."""
    g = in_cammino()
    g._genera(g._campo(SCHERMO))
    g.parola.testo = "casa"
    _scrivi(g, "C")
    assert g.parola.digitati == 0
    assert "gioco_sbagliato" in g.app.suoni.eventi


# --- vite e caduta ------------------------------------------------------------
def test_la_parola_che_tocca_terra_toglie_una_vita():
    g = in_cammino()
    g._genera(g._campo(SCHERMO))
    g.parola.y = config.SILVIA_QUOTA_ARRIVO
    g._muovi(1 / 60)
    assert g.parola is None
    assert g.vite == config.SILVIA_VITE - 1


def test_la_partita_finisce_quando_finiscono_le_vite():
    g = in_cammino()
    for _ in range(config.SILVIA_VITE):
        g._genera(g._campo(SCHERMO))
        g.parola.y = config.SILVIA_QUOTA_ARRIVO
        g._muovi(1 / 60)
    assert g.vite == 0
    assert g.fase == "finito"


def test_le_vite_non_si_ricaricano_al_rifugio():
    g = in_cammino()
    g.vite = 2
    g.fatte = config.SILVIA_PAROLE_PER_VIAGGIO
    g._arriva_al_rifugio()
    g.attesa = 0.0
    g._riparte()
    assert g.vite == 2


# --- le due schermate parlate -------------------------------------------------
def test_la_barra_spazio_non_parte_prima_che_la_guida_abbia_finito():
    g = gioco()
    g.entra()
    assert g.fase == "intro"
    assert not g.pronta()
    g.gestisci_evento(_tasto(pygame.K_SPACE))
    assert g.fase == "intro"


def test_la_barra_spazio_porta_alle_istruzioni_non_al_gioco():
    """29 agosto 2026: fra intro e partita c'e' la schermata "pronti"."""
    g = gioco()
    g.entra()
    g.aggiorna(g.attesa + 0.01)
    assert g.pronta()
    g.gestisci_evento(_tasto(pygame.K_SPACE))
    assert g.fase == "pronti"


def test_il_gioco_parte_alla_seconda_barra_spazio():
    g = gioco()
    g.entra()
    g.aggiorna(g.attesa + 0.01)
    g.gestisci_evento(_tasto(pygame.K_SPACE))     # intro -> pronti
    assert not g.pronta()                          # parla il pannello
    g.gestisci_evento(_tasto(pygame.K_SPACE))
    assert g.fase == "pronti"                      # non prima della clip
    g.aggiorna(g.attesa + 0.01)
    g.gestisci_evento(_tasto(pygame.K_SPACE))
    assert g.fase == "cammino"


def test_le_istruzioni_del_gioco_si_leggono_a_voce():
    g = gioco()
    g.entra()
    g.aggiorna(g.attesa + 0.01)
    g.gestisci_evento(_tasto(pygame.K_SPACE))
    assert (config.SILVIA_SLUG_PRONTI,) in g.app.suoni.annunci


def test_in_pronti_non_nasce_nessuna_parola():
    """La scena e' ferma: niente parole, niente vite perse, niente tempo."""
    g = gioco()
    g.entra()
    g.aggiorna(g.attesa + 0.01)
    g.gestisci_evento(_tasto(pygame.K_SPACE))
    for _ in range(60 * 30):
        g.aggiorna(1 / 60)
    assert g.parola is None
    assert g.vite == config.SILVIA_VITE
    assert g.fase == "pronti"


def test_senza_audio_l_attesa_e_quella_di_riserva():
    """Su una macchina muta la schermata non deve restare bloccata."""
    g = gioco()
    g.app.suoni.durata = 0.0
    g.entra()
    assert g.attesa == pytest.approx(config.SILVIA_ATTESA_VOCE_S)


def test_l_ingresso_legge_la_battuta_e_anche_l_invito():
    """29 agosto 2026: la voce non legge piu' solo quello che dice la guida.

    Due clip accodate sono il massimo riproducibile (canale voce monofonico),
    ed e' anche il motivo per cui l'invito e' una clip sua e non una coda della
    battuta: cosi' l'attesa puo' finire fra le due.
    """
    g = gioco()
    g.entra()
    atteso = (config.SILVIA_SLUG_INTRO, config.SILVIA_SLUG_INVITO)
    assert atteso in g.app.suoni.annunci


def test_l_invito_compare_quando_la_voce_lo_comincia():
    """L'attesa e' quella della SOLA prima clip, non di tutte e due."""
    g = gioco()
    g.entra()
    assert g.attesa == pytest.approx(g.app.suoni.durata)


def test_uscendo_la_voce_si_ferma():
    """La battuta e' lunga: non deve continuare sulla schermata dopo."""
    g = gioco()
    g.entra()
    g.esce()
    assert g.app.suoni.voci_fermate == 1


def test_al_rifugio_si_arriva_dopo_venti_parole():
    g = in_cammino()
    for _ in range(config.SILVIA_PAROLE_PER_VIAGGIO):
        g._genera(g._campo(SCHERMO))
        for lettera in g.parola.testo:
            _scrivi(g, lettera)
    assert g.fase == "rifugio"
    assert (config.SILVIA_SLUG_RIFUGIO,
            config.SILVIA_SLUG_INVITO_RIFUGIO) in g.app.suoni.annunci
    assert "gioco_sentiero" in g.app.suoni.eventi


def test_al_rifugio_la_barra_aspetta_la_fine_della_battuta():
    g = in_cammino()
    g.fatte = config.SILVIA_PAROLE_PER_VIAGGIO
    g._arriva_al_rifugio()
    g.gestisci_evento(_tasto(pygame.K_SPACE))
    assert g.fase == "rifugio"
    g.aggiorna(g.attesa + 0.01)
    g.gestisci_evento(_tasto(pygame.K_SPACE))
    assert g.fase == "cammino"


def test_il_rifugio_da_il_bonus():
    g = in_cammino()
    prima = g.punteggio
    g._arriva_al_rifugio()
    assert g.punteggio == prima + config.SILVIA_BONUS_RIFUGIO


# --- velocita' ----------------------------------------------------------------
def test_ogni_viaggio_e_piu_veloce_del_precedente():
    g = in_cammino(velocita="lento")
    assert g.velocita == "lento"
    g._riparte()
    assert g.velocita == "medio"
    g._riparte()
    assert g.velocita == "veloce"


def test_arrivati_a_veloce_i_viaggi_continuano():
    """La scala finisce, i viaggi no: a chiudere restano solo le vite.

    E' la correzione che Riccardo aveva gia' chiesto sul lupo.
    """
    g = in_cammino(velocita="veloce")
    g._riparte()
    assert g.velocita == "veloce"
    assert g.fase == "cammino"
    g._riparte()
    assert g.viaggi == 2
    assert g.fase == "cammino"


def test_la_salita_di_velocita_non_viene_persistita():
    """L'impostazione e' dell'educatrice: il gioco non gliela riscrive alle spalle."""
    g = in_cammino(velocita="lento")
    g._riparte()
    g._riparte()
    assert g.velocita == "veloce"
    assert g.app.impostazioni.velocita_gioco == "lento"


def test_il_pulsante_dell_educatrice_scrive_anche_l_impostazione():
    g = in_cammino(velocita="lento")
    g._imposta_velocita("veloce")
    assert g.velocita == "veloce"
    assert g.app.impostazioni.velocita_gioco == "veloce"


def test_i_pulsanti_mostrano_la_velocita_in_corso_non_quella_salvata():
    g = in_cammino(velocita="lento")
    g._riparte()
    assert g._nome_velocita() == "medio"
    assert g.app.impostazioni.velocita_gioco == "lento"


def test_salendo_di_velocita_le_parole_possono_allungarsi():
    g = in_cammino(velocita="lento")
    corte = max(len(p) for p in g.coda)
    g._riparte()
    g._riparte()
    lunghe = config.SILVIA_LUNGHEZZA_PER_VELOCITA["veloce"]
    assert corte <= config.SILVIA_LUNGHEZZA_PER_VELOCITA["lento"] <= lunghe
    assert all(len(p) <= lunghe for p in g.coda)


def test_le_durate_restano_quelle_del_16_agosto():
    """Seconda taratura (Riccardo, 16 agosto 2026): la prima era troppo lenta
    perfino in modalita' veloce. Nate come l'orso piu' 20 %, dal 30 ottobre 2026
    NON seguono piu' l'orso: le sue mele sono rallentate (E21) e Silvia doveva
    restare com'era. Un ritorno al calcolo dall'orso le porterebbe a 9,0 s."""
    durate = {n: v["durata_caduta_s"] for n, v in config.SILVIA_VELOCITA.items()}
    assert durate == {"lento": 7.2, "medio": 5.4, "veloce": 3.6}
    durate = [v["durata_caduta_s"] for v in config.SILVIA_VELOCITA.values()]
    assert durate == sorted(durate, reverse=True)


# --- dove cadono le parole ----------------------------------------------------
def test_le_zone_di_arrivo_stanno_nella_loro_fascia():
    for zona in range(zone_arrivo()):
        sinistra, destra = fascia_di(zona)
        for quanto in (0.0, 0.5, 1.0):
            assert sinistra <= arrivo_x(zona, quanto) <= destra


def test_meta_zone_a_sinistra_e_meta_a_destra():
    lati = {fascia_di(z) for z in range(zone_arrivo())}
    assert lati == {config.SILVIA_ARRIVI_SINISTRA, config.SILVIA_ARRIVI_DESTRA}


def test_la_parola_nasce_dal_lato_verso_cui_va_e_si_allontana():
    """Non basta farla scivolare mentre scende: parte all'altezza dello zaino, e
    la sua corsa sta tutta dentro l'altezza di Silvia."""
    for zona in range(zone_arrivo()):
        sinistra, destra = fascia_di(zona)
        partenza = partenza_x(zona)
        assert partenza in (sinistra, destra)
        # Da li' in poi si allontana soltanto: verso sinistra se e' la fascia di
        # sinistra, verso destra se e' quella di destra.
        arrivo = arrivo_x(zona, 0.5)
        if zona < config.SILVIA_ARRIVI_PER_LATO:
            assert arrivo <= partenza
        else:
            assert arrivo >= partenza


def test_due_parole_di_fila_non_arrivano_nella_stessa_zona():
    g = in_cammino()
    campo = g._campo(SCHERMO)
    precedente = None
    for _ in range(30):
        g._genera(campo)
        assert g.parola.zona != precedente
        precedente = g.parola.zona
        g.parola = None


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_parola_non_passa_mai_sopra_silvia(size):
    """Richiesta di Riccardo (16 agosto 2026): il cartellino non deve mai coprirla.

    Non e' una questione di eleganza: Silvia e' l'unica cosa che spiega da dove
    arrivano le parole, e un cartellino che le sta addosso per meta' caduta la
    cancella proprio mentre il bambino guarda li'.
    """
    g = in_cammino(size=size)
    g.disegna(g.app.schermo)
    campo = g._campo(size)
    random.seed(4)
    zone = set()
    guardati = 0
    for _ in range(60 * 300):
        if g.fase == "rifugio":
            g.attesa = 0.0
            g._riparte()
        g.aggiorna(1 / 60)
        if g.fase != "cammino" or g.parola is None:
            continue
        guardati += 1
        zone.add(g.parola.zona)
        cartello, _, _ = g._rettangolo_cartello(campo)
        assert not cartello.colliderect(g.rettangolo_guida(campo)), (
            f"il cartellino copre Silvia (zona {g.parola.zona})")
        # Quasi a terra si completa la parola: se no le cinque vite finiscono in
        # meno di un minuto e il test guarda cinque cadute invece di cinquanta.
        if g.parola.avanzamento() > 0.92:
            for lettera in g.parola.testo:
                g._digita(lettera)
    assert guardati > 60 * 120
    assert zone == set(range(zone_arrivo()))   # tutte e quattro esercitate


def test_la_parola_scivola_verso_il_suo_punto_di_arrivo():
    g = in_cammino()
    g._genera(g._campo(SCHERMO))
    parola = g.parola
    partenza = parola.x
    while g.parola is not None:
        g._muovi(1 / 60)
    assert parola.x == pytest.approx(parola.x1, abs=0.02)
    assert parola.x != pytest.approx(partenza, abs=1e-6) or parola.x1 == partenza


def test_l_avanzamento_va_da_zero_a_uno():
    parola = _Parola("casa", (0.5, 0.2), 0.8, 0)
    assert parola.avanzamento() == pytest.approx(0.0)
    parola.y = config.SILVIA_QUOTA_ARRIVO
    assert parola.avanzamento() == pytest.approx(1.0)
    assert parola.a_terra()


# --- il cartellino ------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_resta_sempre_dentro_il_campo(size):
    """Un bersaglio che sconfina e' illeggibile proprio mentre il suo tempo scorre."""
    g = in_cammino(size=size)
    g.disegna(g.app.schermo)   # prepara gli asset
    campo = g._campo(size)
    random.seed(11)
    acceso = 0
    for _ in range(60 * 90):
        g.aggiorna(1 / 60)
        if g.fase != "cammino" or g.parola is None:
            continue
        acceso += 1
        cartello, _, _ = g._rettangolo_cartello(campo)
        assert campo.contains(cartello), (cartello, campo)
    assert acceso > 60 * 30   # il bersaglio c'e' stato per davvero


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_a_fine_caduta_il_cartellino_arriva_in_fondo_al_campo(size):
    """`SILVIA_QUOTA_ARRIVO` e' tarata su mezzo cartellino, non scelta a occhio."""
    g = in_cammino(size=size)
    g.disegna(g.app.schermo)
    campo = g._campo(size)
    g._genera(campo)
    g.parola.y = config.SILVIA_QUOTA_ARRIVO
    cartello, _, _ = g._rettangolo_cartello(campo)
    assert 0 <= campo.bottom - cartello.bottom <= int(campo.height * 0.03)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_cartellino_scende_fino_all_ultimo_istante(size):
    """Il tempo che resta E' la posizione: negli ultimi istanti, che sono quelli
    che contano, il cartellino non deve restare fermo contro il bordo."""
    g = in_cammino(size=size)
    g.disegna(g.app.schermo)
    campo = g._campo(size)
    g._genera(campo)
    g.parola.y = config.SILVIA_QUOTA_ARRIVO - (
        config.SILVIA_QUOTA_ARRIVO - g.parola.y0) * 0.10
    prima = g._rettangolo_cartello(campo)[0].bottom
    g.parola.y = config.SILVIA_QUOTA_ARRIVO
    assert g._rettangolo_cartello(campo)[0].bottom > prima


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_parola_piu_lunga_ci_sta_nel_campo(size):
    g = in_cammino(size=size)
    g.disegna(g.app.schermo)
    campo = g._campo(size)
    piu_lunga = max(g.corpus.tutte, key=lambda p: g._font_parola.size(p)[0])
    g._genera(campo)
    g.parola.testo = piu_lunga
    cartello, _, _ = g._rettangolo_cartello(campo)
    assert cartello.width < campo.width
    assert cartello.height < campo.height


def test_la_parte_digitata_si_colora_e_il_resto_no():
    g = in_cammino()
    g.disegna(g.app.schermo)
    g._genera(g._campo(SCHERMO))
    g.parola.testo = "casa"
    g.parola.digitati = 2
    _, glifi, _ = g._rettangolo_cartello(g._campo(SCHERMO))
    P = tema.PALETTE_GIOCO
    assert [c for _, c in glifi] == [P["parola_fatta"]] * 2 + [P["testo_accento"]] * 2


def test_il_rosso_della_parte_digitata_regge_la_redline():
    """Il colore da solo non basta mai, ma deve comunque stare sopra 7:1."""
    P = tema.PALETTE_GIOCO
    assert _contrasto(P["parola_fatta"], P["cartello"]) >= 7.0
    assert _contrasto(P["testo_accento"], P["cartello"]) >= 7.0


def _contrasto(a, b) -> float:
    def canale(v: int) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    def luminanza(c) -> float:
        r, g, bl = (canale(x) for x in c)
        return 0.2126 * r + 0.7152 * g + 0.0722 * bl

    la, lb = luminanza(a), luminanza(b)
    if la < lb:
        la, lb = lb, la
    return (la + 0.05) / (lb + 0.05)


# --- lo zaino -----------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_parole_nascono_dallo_zaino_di_silvia(size):
    g = in_cammino(size=size)
    g.disegna(g.app.schermo)
    campo = g._campo(size)
    sagoma = g.rettangolo_guida(campo)
    x, y = g.posto_zaino(campo)
    px, py = g._punto(campo, (x, y))
    assert sagoma.left <= px <= sagoma.right
    assert sagoma.top <= py <= sagoma.bottom


def test_il_ciclo_di_passo_alterna_falcata_e_gambe_unite():
    """La posa a gambe unite compare due volte, ed e' giusto: da dietro le due
    fasi di passaggio si distinguono solo per quale gamba sta davanti, che e'
    esattamente quello che da dietro non si vede."""
    assert len(_CICLO_PASSI) == 4
    assert _CICLO_PASSI[1] == _CICLO_PASSI[3] == "unite"
    assert _CICLO_PASSI[0] != _CICLO_PASSI[2]


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_pose_del_passo_hanno_tutte_lo_stesso_rettangolo(size):
    """I ritagli sono di misura uguale e centrati sullo zaino apposta: con
    rettangoli diversi Silvia scivolerebbe di lato a ogni fotogramma."""
    g = in_cammino(size=size)
    g.disegna(g.app.schermo)
    campo = g._campo(size)
    rettangoli = set()
    for i in range(len(g._passi)):
        g.tempo = i * g._preset()["passo_s"]
        rettangoli.add(tuple(g.rettangolo_guida(campo)))
    assert len(rettangoli) == 1


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_lo_zaino_non_si_sposta_fra_i_fotogrammi_del_passo(size):
    """La misura che promuove o boccia il foglio del ciclo di passo.

    Se lo zaino ballasse da una posa all'altra, le parole nascerebbero da posti
    diversi sessanta volte al secondo.
    """
    g = in_cammino(size=size)
    g.disegna(g.app.schermo)
    campo = g._campo(size)
    punti = set()
    for i in range(len(g._passi) * 3):
        g.tempo = i * g._preset()["passo_s"]
        punti.add(g.posto_zaino(campo))
    assert len(punti) == 1


# --- fine partita -------------------------------------------------------------
def test_il_punteggio_finale_diventa_record_del_profilo(tmp_path):
    # `cartella=tmp_path` sempre: senza, `crea_profilo` scrive nella cartella dati
    # VERA e la suite lascia profili finti sul computer dell'educatrice. Da qui
    # nascono i dodici "Ada" del 16 agosto 2026 (vedi tests/conftest.py).
    profilo = profili.crea_profilo("Ada", "marmotta", cartella=tmp_path)
    g = in_cammino(profilo=profilo)
    g.punteggio = 42
    g._finisci()
    assert g.fase == "finito"
    assert profilo.stato_lezione(5).record(NOME_GIOCO) == 42
    assert g.record_battuto
    assert g.app.salvataggi == 1


def test_il_record_non_calpesta_quelli_degli_altri_giochi(tmp_path):
    profilo = profili.crea_profilo("Ada", "marmotta", cartella=tmp_path)
    profili.registra_record_gioco(profilo, 5, 99, "marmotte")
    g = in_cammino(profilo=profilo)
    g.punteggio = 10
    g._finisci()
    assert profilo.stato_lezione(5).record("marmotte") == 99
    assert profilo.stato_lezione(5).record(NOME_GIOCO) == 10


def test_a_partita_finita_un_tasto_torna_indietro(monkeypatch):
    """Ma non subito: per GIOCO_FINE_ATTESA_S la schermata e' sorda (R5)."""
    ora = [100.0]
    monkeypatch.setattr(ZainoSilvia, "orologio", staticmethod(lambda: ora[0]))
    g = in_cammino()
    g._finisci()
    g.gestisci_evento(_tasto(pygame.K_a))
    assert g.app.chiusure == 0, "il tasto in corsa ha chiuso la schermata finale"
    ora[0] += config.GIOCO_FINE_ATTESA_S
    g.gestisci_evento(_tasto(pygame.K_a))
    assert g.app.chiusure == 1


def test_a_partita_finita_non_si_digita_piu():
    g = in_cammino()
    g._genera(g._campo(SCHERMO))
    g.parola.testo = "casa"
    g._finisci()
    _scrivi(g, "c")
    assert g.parola is None
    assert g.punteggio == 0


# --- la schermata dell'arrivo -------------------------------------------------
# Riccardo l'ha segnalato due volte: prima il fumetto stava sopra il tetto, poi ci
# tornava sopra a finestra piu' stretta. Da qui il test, e non a occhio: le
# proporzioni della finestra cambiano dove sta la baita e quanto e' largo il
# fumetto, e a occhio se ne guarda una alla volta. Dal 29 agosto 2026 la baita e
# Silvia stanno dentro il DISEGNO, e dove finiscono a schermo lo dice la scena
# (`fasce_rifugio`): rifarne il conto qui vorrebbe dire collaudare il test.
@pytest.mark.parametrize("size", RISOLUZIONI + [(1289, 746), (1600, 900), (1024, 768)])
def test_il_fumetto_non_copre_mai_la_baita(size):
    g = in_cammino(size=size)
    g.fase = "rifugio"
    superficie = g.app.schermo
    g.disegna(superficie)
    guida, baita, _ = g.fasce_rifugio(size)
    testa_x, _ = g.punto_arrivo(size, _ARRIVO_TESTA)
    fumetto = g._disegna_fumetto(
        superficie, config.SILVIA_FUMETTO_RIFUGIO,
        (testa_x, guida.top), guida.top - int(size[1] * 0.02),
        larghezza_max=config.SILVIA_FUMETTO_LARGHEZZA_RIFUGIO,
        evita=baita)
    assert not fumetto.colliderect(baita), (fumetto, baita)
    assert superficie.get_rect().contains(fumetto)


@pytest.mark.parametrize("size", RISOLUZIONI + [(1289, 746), (1024, 768)])
def test_l_invito_a_ripartire_sta_tutto_nello_schermo(size):
    """Su una finestra piu' bassa di 16:9 l'ultima riga finiva tagliata a meta'."""
    g = in_cammino(size=size)
    g.fase = "rifugio"
    g.disegna(g.app.schermo)
    _, _, fascia = g.fasce_rifugio(size)
    pannello = g._disegna_pannello(
        g.app.schermo, config.SILVIA_INVITO_RIFUGIO, fascia.centery,
        font=g.font_rifugio(size))
    assert g.app.schermo.get_rect().contains(pannello)


@pytest.mark.parametrize("size", RISOLUZIONI + [(1289, 746), (1024, 768)])
def test_l_invito_a_ripartire_non_copre_silvia(size):
    """La richiesta di Riccardo era "ingrandiscilo, senza coprire Silvia": il
    pannello cresce fin dove ci sta, e dove ci sta lo dice la striscia sotto i
    suoi piedi. Senza questo test l'ingrandimento se la mangerebbe in silenzio."""
    g = in_cammino(size=size)
    g.fase = "rifugio"
    g.disegna(g.app.schermo)
    guida, _, fascia = g.fasce_rifugio(size)
    pannello = g._disegna_pannello(
        g.app.schermo, config.SILVIA_INVITO_RIFUGIO, fascia.centery,
        font=g.font_rifugio(size))
    assert not pannello.colliderect(guida), (pannello, guida)


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_l_invito_a_ripartire_e_cresciuto(size):
    """Era `font_piccolo`, cioe' una frazione fissa dell'altezza; ora si misura
    nella striscia libera. Il corpo lo dice la SCENA, non il test."""
    g = in_cammino(size=size)
    g.fase = "rifugio"
    g.disegna(g.app.schermo)
    assert g.font_rifugio(size).get_height() > g.app.font_piccolo.get_height()


def test_l_arrivo_legge_la_battuta_e_anche_l_invito():
    """Fino al 29 agosto 2026 "Vuoi seguire Silvia..." era scritto e muto, ed e'
    l'unica cosa che dice come si riparte. Come nell'intro sono DUE clip: la
    seconda si accoda, e l'attesa resta quella della sola prima."""
    g = in_cammino()
    g._arriva_al_rifugio()
    assert (config.SILVIA_SLUG_RIFUGIO,
            config.SILVIA_SLUG_INVITO_RIFUGIO) in g.app.suoni.annunci
    assert g.attesa == pytest.approx(g.app.suoni.durata)


def test_l_invito_dell_arrivo_ha_la_sua_clip_nel_manifesto():
    """La clip esiste solo se slug e testo stanno nel manifesto: e' da li' che
    genera_voci.ps1 la sintetizza. Il testo si confronta per intero, non solo lo
    slug: un testo ritoccato in config e un manifesto non rigenerato farebbero
    dire alla voce la frase vecchia, e a schermo si leggerebbe quella nuova."""
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(
        encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    atteso = config.SILVIA_INVITO_RIFUGIO.replace("\n", " ")
    assert righe[config.SILVIA_SLUG_INVITO_RIFUGIO] == atteso


# --- le schegge del ricalco ---------------------------------------------------
# I due fogli di questo gioco sono ricalchi Inkscape di illustrazioni, e un ricalco
# porta sempre centinaia di SCHEGGE: frammenti di pochi pixel di una tinta dentro
# il campo di un'altra. Nel disegno non si vedono, perche' le due tinte sono quasi
# uguali. Si vedono se la palette le manda su due ruoli che stanno lontani -- ed e'
# successo il 29 agosto 2026: macchie marroni sulla faccia di Silvia e una fascia
# maculata sul prato. Il prato e i suoi ciuffi distano 7 nel ricalco e distavano 42
# in palette, sei volte tanto.
#
# Da qui il test. Non guarda l'immagine: guarda le DISTANZE, che sono la causa.
_ALLARGAMENTO_MAX = 12
_VICINE_NEL_RICALCO = 30


def _esadecimale_in_rgb(h: str) -> tuple[int, int, int]:
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def _distanza(a, b) -> float:
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


@pytest.mark.parametrize("nome,ruoli", [("sentiero", _RUOLI_SENTIERO),
                                        ("rifugio", _RUOLI_RIFUGIO)])
def test_la_palette_non_accende_le_schegge_del_ricalco(nome, ruoli):
    """Due tinte che il ricalco tiene vicine devono restare vicine in palette.

    E' la regola con cui sono stati ricavati i valori di `PALETTE_GIOCO` per
    questi due fogli: si ancora la tinta dominante di ogni famiglia e le altre si
    ricavano col delta del ricalco. Ritoccarne uno a occhio -- che e' la cosa che
    viene naturale fare -- rimette le macchie senza rompere niente, ed e' proprio
    il genere di difetto che non si vede finche' non lo si guarda ingrandito.
    """
    P = tema.PALETTE_GIOCO
    voci = [(h, _esadecimale_in_rgb(h), P[r]) for h, r in ruoli.items()]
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


# --- il prato piu' chiaro (E26 del piano di ottobre, 30 ottobre 2026) ---------
def _luminanza(rgb) -> float:
    def lineare(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lineare(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


@pytest.mark.parametrize("foglio,ruoli,misura,scena", [
    (_FOGLIO_SENTIERO, _RUOLI_SENTIERO, (1242, 548), _SCENA_SENTIERO),
    (_FOGLIO_RIFUGIO, _RUOLI_RIFUGIO, (1365, 768), (0.0, 0.0, 1.0, 1.0)),
])
def test_il_prato_dello_zaino_e_piu_chiaro_di_quello_degli_altri_giochi(
        foglio, ruoli, misura, scena):
    """L'educatrice ha chiesto il prato "un po' piu' chiaro" solo qui. Il verde
    di prima, `terra`, e' quello di marmotte, orso, parete e pastore, quindi lo
    zaino ha un ruolo suo, `prato_zaino`. Due cose possono riportare indietro il
    prato senza che niente cada: un ricalco nuovo che rimanda le sue tinte su
    `terra`, o un ritocco che riavvicina i due valori. Il test si accorge di
    tutte e due: il colore che copre piu' superficie del foglio dev'essere il
    prato nuovo, e il prato nuovo dev'essere davvero piu' luminoso dell'altro.
    """
    P = tema.PALETTE_GIOCO
    fondo = _fondale(foglio, ruoli, P, misura, f"test-prato-{foglio}", P["neve"],
                     scena=scena)
    conti: dict = {}
    for y in range(0, misura[1], 4):
        for x in range(0, misura[0], 4):
            colore = tuple(fondo.get_at((x, y)))[:3]
            conti[colore] = conti.get(colore, 0) + 1
    assert max(conti, key=conti.get) == P["prato_zaino"]
    assert _luminanza(P["prato_zaino"]) >= 1.15 * _luminanza(P["terra"])


# --- il ritaglio della scena dal foglio del sentiero --------------------------
# I due blu dell'intestazione, nel ricalco: si cercano nel foglio NON ricolorato,
# se no si confondono con l'antialiasing fra il contorno nero e il cielo.
_BLU_INTESTAZIONE = {(0x10, 0x2c, 0x3a), (0x12, 0x37, 0x47)}


def _striscia_intestazione(scena) -> int:
    """La riga piu' lunga di pixel d'intestazione dentro la scena ritagliata.

    Si conta una STRISCIA e non un totale perche' e' la striscia a dire se e'
    entrata la fascia del titolo: quei due blu compaiono anche dentro la scena,
    ma solo come frange di uno o due pixel sui contorni delle nuvole (misurate:
    la piu' lunga e' 18). La fascia vera e' larga tutto il foglio, quindi al
    primo pixel che entra la striscia salta a piu' di mille.
    """
    misura = (1242, 548)
    fondale = _fondale(_FOGLIO_SENTIERO, {}, {}, misura,
                       "test-ritaglio", (255, 255, 255), scena=scena)
    piu_lunga = 0
    for y in range(misura[1]):
        corrente = 0
        for x in range(misura[0]):
            if fondale.get_at((x, y))[:3] in _BLU_INTESTAZIONE:
                corrente += 1
                piu_lunga = max(piu_lunga, corrente)
            else:
                corrente = 0
    return piu_lunga


def test_nella_scena_non_entra_la_fascia_dell_intestazione():
    """`sentiero.svg` e' il ricalco del MOCK INTERO della schermata: dentro ci
    sono anche la barra del titolo con scritto "PUNTI 21", il badge, la barra
    VITE e i pulsanti della velocita', congelati in un fotogramma. Il ritaglio li
    lascia fuori, e questo test e' l'unica cosa che se ne accorgerebbe: un pezzo
    di intestazione di troppo non fa cadere niente, disegna solo un secondo badge
    sotto quello vero.

    La seconda meta' e' il collaudo del test: alzando il ritaglio di trenta
    millesimi -- ventitre pixel sul foglio -- la fascia entra davvero, e se non lo
    vedesse questo controllo non servirebbe a niente.
    """
    assert _striscia_intestazione(_SCENA_SENTIERO) < 40
    fx, fy, fw, fh = _SCENA_SENTIERO
    assert _striscia_intestazione((fx, fy - 0.03, fw, fh)) > 500


# --- disegno ------------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_le_scritte_dell_intro_sono_cresciute(size):
    """Richiesta dell'educatrice: "ingrandire tutte le scritte nel limite del
    possibile". Prima erano `font_corpo` (fumetto) e `font_piccolo` (invito),
    cioe' due frazioni fisse dell'altezza; ora si misurano nelle fasce libere.
    Il corpo lo dice la SCENA (`font_intro`): rifarne il conto qui vorrebbe dire
    collaudare il test invece della schermata."""
    g = gioco(size=size)
    g.attesa = 0.0
    g.disegna(g.app.schermo)
    fumetto, invito = g.font_intro(size)
    assert fumetto.get_height() > g.app.font_corpo.get_height()
    assert invito.get_height() > g.app.font_piccolo.get_height()


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_le_tre_fasce_dell_intro_non_si_accavallano(size):
    """Fumetto sopra la testa, invito sotto i piedi: le fasce in cui si misura
    il corpo non devono toccare la sagoma, se no le scritte le finiscono
    addosso proprio mentre crescono."""
    g = gioco(size=size)
    g.disegna(g.app.schermo)
    fascia_fumetto, silvia, fascia_invito = g.fasce_intro(size)
    assert fascia_fumetto.bottom <= silvia.top
    assert fascia_invito.top >= silvia.bottom
    assert pygame.Rect(0, 0, *size).contains(fascia_fumetto)
    assert pygame.Rect(0, 0, *size).contains(fascia_invito)


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_il_pannello_delle_istruzioni_sta_dentro_il_campo(size):
    """Il box della fase "pronti" e' la scritta piu' importante del gioco: il
    corpo si misura nel campo, e il risultato non deve sbordare."""
    g = in_cammino(size=size)
    g.fase = "pronti"
    g.disegna(g.app.schermo)
    campo = g._campo(size)
    pannello = g._disegna_pronti(g.app.schermo, campo)
    assert campo.contains(pannello)


@pytest.mark.parametrize("size", RISOLUZIONI)
@pytest.mark.parametrize("fase", ["intro", "pronti", "cammino", "rifugio",
                                  "finito"])
def test_ogni_schermata_si_disegna_a_tutte_le_risoluzioni(size, fase):
    g = in_cammino(size=size)
    g.fase = fase
    if fase == "cammino":
        g._genera(g._campo(size))
    g.disegna(g.app.schermo)


def test_la_barra_vite_e_quella_di_famiglia():
    """La riga di fondo resta quella dell'orso: barra e pulsanti affiancati.

    Il CAMPO invece coincide col suo dal 29 agosto 2026: fino a quel giorno
    Silvia era l'unica dei cinque ad aver perso la riga di sottotitolo
    nell'intestazione, quindi il suo bordo alto poteva salire dove gli altri
    non potevano. Ora tutti e cinque hanno perso quella riga (e' confluita nel
    pannello della fase "pronti"), e il campo di Silvia e quello dell'orso --
    che condividono anche la riga di fondo -- tornano a essere la STESSA
    frazione. Il test lo dice invece di tacerlo.
    """
    assert config.SILVIA_FRAZIONE_BARRA_VITE == config.ORSO_FRAZIONE_BARRA_VITE
    assert config.SILVIA_FRAZIONE_CAMPO == config.ORSO_FRAZIONE_CAMPO


def test_il_campo_e_cresciuto_sopra_e_sotto():
    """Richiesta dell'educatrice: la scena di gioco piu' grande da tutte e due
    le parti. Le due misure che l'hanno permesso -- sottotitolo tolto in alto,
    riga unica in basso -- sono altrove; qui si guarda il risultato."""
    x, y, larga, alta = config.SILVIA_FRAZIONE_CAMPO
    assert y < 0.16                    # era 0.16: il bordo alto e' salito
    assert y + alta > 0.16 + 0.66      # e quello basso e' sceso
    assert alta > 0.66


def test_il_campo_non_finisce_sotto_il_pulsante_indietro():
    """Il bordo alto e' salito fin dove poteva, non oltre: il pulsante
    Indietro globale di main.py arriva a 0.110 dell'altezza e sta sopra ogni
    scena, campo compreso."""
    _, y, _, _ = config.SILVIA_FRAZIONE_CAMPO
    assert y >= 0.02 + 0.090           # main.py::_rect_indietro


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_barra_vite_e_pulsanti_stanno_sulla_stessa_riga_senza_toccarsi(size):
    """La riga di fondo dell'orso, portata qui: la larghezza della barra e' un
    massimo che si blocca contro i pulsanti, se no a 4:3 ci finisce sotto."""
    g = in_cammino(size=size)
    barra = g._barra_vite(size)
    for rect, _ in g._zone_velocita(size):
        assert not barra.colliderect(rect)
        assert barra.top <= rect.centery <= barra.bottom
    assert barra.bottom <= size[1]


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_il_conto_delle_vite_sta_dentro_la_barra(size):
    """A 4:3 la barra si accorcia contro i pulsanti e "PAROLE 7/20" finiva
    tagliato a meta'. Il corpo si misura nello spazio che resta davvero."""
    g = in_cammino(size=size)
    g.disegna(g.app.schermo)
    testo, font, sinistra, _ = g.conto_vite(size)
    assert sinistra + font.size(testo)[0] <= g._barra_vite(size).right


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_la_riga_di_fondo_non_entra_nel_campo(size):
    g = in_cammino(size=size)
    campo = g._campo(size)
    assert not campo.colliderect(g._barra_vite(size))
    for rect, _ in g._zone_velocita(size):
        assert not campo.colliderect(rect)


def test_la_velocita_nuova_vale_subito_per_le_parole_del_viaggio():
    """R7: cambiando velocita' coi pulsanti, le parole gia' sorteggiate per il
    viaggio in corso si risorteggiano nella fascia nuova. La riga che lo faceva
    stava dopo un `return` e non partiva mai: le parole restavano corte fino al
    viaggio dopo."""
    random.seed(3)
    g = gioco(numero=9, velocita="lento")
    corta = config.SILVIA_LUNGHEZZA_PER_VELOCITA["lento"]
    lunga = config.SILVIA_LUNGHEZZA_PER_VELOCITA["veloce"]
    assert lunga > corta
    assert max(len(p) for p in g.coda) <= corta
    g._imposta_velocita("veloce")
    assert max(len(p) for p in g.coda) == lunga, g.coda


def test_senza_parole_della_lezione_non_cade_niente_e_non_si_rompe():
    """R18: se nessuna parola del corpus e' fatta solo di lettere della lezione,
    `sorteggia` torna vuoto. Il gioco non deve ne' fermarsi con un errore ne'
    pescare una parola fuori lezione: semplicemente non cade niente."""
    from core.parole import Parole
    g = gioco()
    g.corpus = Parole(["bosco", "neve"])
    g.ammessi = set("al")
    g.coda = []
    g.parola = None
    g._genera(g._campo(g.app.schermo.get_size()))
    assert g.parola is None
