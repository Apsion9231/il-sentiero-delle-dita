"""Test del gioco "Il pranzo dell'orso" (secondo minigioco).

Sono le regole che il gioco delle marmotte non ha: le vite, la fine per vite
esaurite e le corsie che devono restare distanziate. Il gioco delle marmotte non
aveva nessun test -- questo si', perche' qui una partita puo' durare quanto vuole
e l'unica cosa che la chiude sono le vite.
"""
import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import profili
from core.impostazioni import Impostazioni
from core.lezioni import carica_lezioni
from giochi.gioco_base import disegna_pronti
from giochi.orso import PranzoOrso, _Caduta, _Mela
from ui import tema, widget

SCHERMO = (1280, 720)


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


def gioco(numero: int = 2, profilo=None, size=SCHERMO) -> PranzoOrso:
    """Un gioco gia' AVVIATO: quasi tutti i test collaudano la partita, non la
    schermata "pronti" che la precede (che ha i suoi test piu' sotto)."""
    g = PranzoOrso(AppFinta(profilo, size), numero)
    g.fase = "gioca"
    return g


# 4:3 e 16:10 non sono un lusso: la barra delle vite e' larga in frazione della
# LARGHEZZA mentre i pulsanti della velocita' si dimensionano sul corpo del
# carattere, che segue l'ALTEZZA. Il difetto che vive li' a 16:9 non si vede.
PROPORZIONI = [(1920, 1080), (1280, 720), (1024, 768), (1680, 1050)]


def _mela(g: PranzoOrso, carattere: str = "a", corsia: int = 0) -> _Mela:
    m = _Mela(corsia, carattere)
    g.mele.append(m)
    return m


# --- pool di lettere ----------------------------------------------------------
def test_il_pool_viene_dalla_lezione_e_non_e_mai_vuoto():
    g = gioco(1)
    assert g.pool
    assert set(g.pool) <= g.app.lezioni.caratteri_fino_a(1)


def test_la_mela_generata_porta_una_lettera_del_pool_e_si_sente():
    g = gioco()
    g._genera()
    assert len(g.mele) == 1
    assert g.mele[0].carattere in g.pool
    assert g.app.suoni.annunci  # la lettera viene letta a voce


# --- vite ---------------------------------------------------------------------
def test_la_lettera_giusta_non_toglie_vite_e_da_punti():
    g = gioco()
    _mela(g, "a")
    g._digita("a")
    assert g.vite == config.ORSO_VITE
    assert g.prese == 1
    assert g.punteggio == config.ORSO_PUNTI_MELA[g._nome_velocita()]
    assert "gioco_preso" in g.app.suoni.eventi


def test_la_lettera_sbagliata_toglie_una_vita():
    assert config.ORSO_VITA_SU_ERRORE  # se un giorno si spegne, questo test va rivisto
    g = gioco()
    _mela(g, "a")
    g._digita("z")
    assert g.vite == config.ORSO_VITE - 1
    assert len(g.mele) == 1  # la mela resta in scena: c'e' ancora tempo
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_la_mela_caduta_toglie_una_vita_e_resta_a_terra():
    g = gioco()
    m = _mela(g, "a")
    m.t = config.ORSO_VELOCITA[g._nome_velocita()]["durata_caduta_s"]
    g.aggiorna(0.02)
    assert g.mele == []
    assert g.vite == config.ORSO_VITE - 1
    assert g.prese == 0
    assert len(g.cadute) == 1


def test_a_vite_esaurite_la_partita_finisce():
    g = gioco()
    g.vite = 1
    _mela(g, "a")
    g._digita("z")
    assert g.vite == 0
    assert g.fase == "finito"
    assert g.mele == []


def test_finita_la_partita_i_tasti_non_cambiano_piu_il_punteggio():
    g = gioco()
    g.vite = 1
    g._digita("z")
    punti = g.punteggio
    g.aggiorna(1.0)
    assert g.fase == "finito" and g.punteggio == punti


# --- la partita non ha un tetto di mele ---------------------------------------
def test_la_partita_va_avanti_finche_ci_sono_vite():
    """Nessun tetto di mele: chi gioca bene continua (Riccardo, 13 agosto 2026)."""
    g = gioco()
    for _ in range(200):
        _mela(g, "a")
        g._digita("a")
    assert g.fase == "gioca"
    assert g.prese == 200
    assert g.vite == config.ORSO_VITE


# --- corsie -------------------------------------------------------------------
def test_le_mele_non_nascono_mai_in_corsie_adiacenti():
    g = gioco()
    _mela(g, "a", corsia=2)
    libere = g._corsie_libere()
    assert {1, 2, 3}.isdisjoint(libere)
    assert set(libere) == {0, 4, 5}


def test_non_si_superano_le_mele_della_velocita():
    g = gioco()
    massimo = config.ORSO_VELOCITA[g._nome_velocita()]["max_mele"]
    for _ in range(20):
        g._genera()
    assert len(g.mele) <= massimo


def test_la_velocita_veloce_arriva_a_tre_mele_sempre_distanziate():
    """Tre mele ci stanno (0-2-4), ma non a ogni partita: se la prima nasce in
    corsia 1 e la seconda in 4, non resta piu' posto per una terza. Si verifica
    che il massimo sia raggiungibile e che la distanza valga SEMPRE."""
    random.seed(7)
    massimo_visto = 0
    for _ in range(50):
        g = gioco()
        g.app.impostazioni.velocita_gioco = "veloce"
        for _ in range(10):
            g._genera()
        corsie = sorted(m.corsia for m in g.mele)
        assert len(corsie) <= 3
        assert all(b - a >= config.ORSO_CORSIE_DISTANZA_MIN
                   for a, b in zip(corsie, corsie[1:]))
        massimo_visto = max(massimo_visto, len(corsie))
    assert massimo_visto == 3


def test_nessuna_corsia_cade_sull_asse_del_tronco():
    """L'orso deve fermarsi a lato del melo, mai sopra (richiesta di Riccardo)."""
    g = gioco()
    campo = g._campo(SCHERMO)
    for corsia in range(config.ORSO_CORSIE):
        assert g._x_corsia(campo, corsia) != campo.centerx


# --- punteggio per velocita' --------------------------------------------------
@pytest.mark.parametrize("nome", ["lento", "medio", "veloce"])
def test_i_punti_seguono_la_velocita(nome):
    g = gioco()
    g.app.impostazioni.velocita_gioco = nome
    _mela(g, "a")
    g._digita("a")
    assert g.punteggio == config.ORSO_PUNTI_MELA[nome]


# Le cadute di prima del 30 ottobre 2026. E21 del piano di ottobre: l'educatrice
# ha chiesto mele piu' lente in tutte e tre le velocita', Riccardo ha scelto il 25 %.
_CADUTE_DI_PRIMA = {"lento": 6.0, "medio": 4.5, "veloce": 3.0}


@pytest.mark.parametrize("nome", ["lento", "medio", "veloce"])
def test_le_mele_cadono_un_quarto_piu_lente_di_prima(nome):
    durata = config.ORSO_VELOCITA[nome]["durata_caduta_s"]
    assert durata == pytest.approx(_CADUTE_DI_PRIMA[nome] * 1.25, abs=0.05)


def test_una_mela_a_meta_del_tempo_vecchio_non_e_ancora_caduta():
    """Il gioco legge davvero la durata nuova: a 4,5 s (la caduta intera di prima
    a Medio) la mela e' ancora in aria, e nessuna vita e' persa."""
    g = gioco()
    g.app.impostazioni.velocita_gioco = "medio"
    m = _mela(g, "a")
    m.t = _CADUTE_DI_PRIMA["medio"]
    g.tempo_spawn = -100.0   # nessuna mela nuova durante la prova
    g.aggiorna(0.0)
    assert m in g.mele and g.vite == config.ORSO_VITE


# --- bersaglio ----------------------------------------------------------------
def test_fra_due_mele_uguali_prende_la_piu_bassa():
    g = gioco()
    alta = _mela(g, "a", corsia=0)
    bassa = _mela(g, "a", corsia=2)
    bassa.t = 2.0
    g._digita("a")
    assert g.mele == [alta]


def test_l_orso_si_mette_sotto_la_mela_piu_bassa():
    g = gioco()
    _mela(g, "a", corsia=0)
    bassa = _mela(g, "b", corsia=4)
    bassa.t = 2.0
    g._insegue(0.016)
    assert g.corsia_orso == 4


# --- record del profilo -------------------------------------------------------
def test_il_record_e_separato_da_quello_delle_marmotte(tmp_path):
    p = profili.crea_profilo("Ada", "orso", cartella=tmp_path)
    p.stato_lezione(2).record_giochi["marmotte"] = 30
    g = gioco(2, profilo=p)
    g.punteggio = 7
    g._finisci()
    stato = p.stato_lezione(2)
    assert stato.record("orso") == 7
    assert stato.record("marmotte") == 30  # intatto
    assert g.record_battuto is True
    assert g.app.salvataggi == 1


# --- disegno (non deve sollevare a nessuna risoluzione) -----------------------
@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_il_disegno_regge_le_due_risoluzioni(size):
    g = gioco()
    g.app.schermo = pygame.Surface(size)
    _mela(g, "a", corsia=0)
    _mela(g, "b", corsia=2)
    g.cadute.append(_Caduta(4))
    g.vite = 3
    g.disegna(g.app.schermo)
    g.fase = "finito"
    g.disegna(g.app.schermo)


# --- revisione del 28 agosto 2026 (richieste dell'educatrice) -----------------
def test_rami_e_fiori_non_si_ritagliano_piu():
    """Richieste 1 e 5: via i due rami del melo e i due fiori dal prato.

    Si guardano i PEZZI preparati e non le costanti: un ritaglio che tornasse
    nel foglio senza essere disegnato non sarebbe un difetto, uno disegnato di
    nuovo si'.
    """
    g = gioco()
    g.disegna(g.app.schermo)
    for sparito in ("ramo_sx", "ramo_dx", "fiore_a", "fiore_b"):
        assert sparito not in g._pezzi


@pytest.mark.parametrize("size", PROPORZIONI)
def test_barra_vite_e_pulsanti_velocita_non_si_sovrappongono(size):
    """Stanno sulla stessa riga: la barra deve fermarsi prima dei pulsanti.

    Senza il blocco del bordo destro in `_barra_vite`, a 4:3 la barra ci finisce
    sotto di una decina di pixel -- e a 16:9, dove il difetto non si vede, si
    passerebbe oltre.
    """
    g = gioco(size=size)
    barra = g._barra_vite(size)
    for rect, i in g._zone_velocita(size):
        assert not barra.colliderect(rect), f"pulsante {i} sotto la barra vite"
        assert barra.right <= rect.left


@pytest.mark.parametrize("size", PROPORZIONI)
def test_il_campo_di_gioco_sta_sopra_la_riga_di_fondo(size):
    """Il campo si e' allungato in basso, ma non fin dentro la barra delle vite."""
    g = gioco(size=size)
    barra = g._barra_vite(size)
    campo = g._campo(size)
    assert campo.bottom < barra.top
    for rect, _ in g._zone_velocita(size):
        assert campo.bottom < rect.top
        assert rect.bottom <= size[1]
    assert barra.bottom <= size[1]


@pytest.mark.parametrize("size", PROPORZIONI)
def test_la_lettera_non_esce_mai_dall_ovale_chiaro_della_mela(size):
    """Redline del contrasto: nero sulla buccia rossa fa 4,2:1, sotto il 7:1.

    Il corpo della lettera non e' piu' un valore fisso ma si misura dentro la
    zona chiara (richiesta dell'educatrice: "al massimo possibile"), quindi
    serve un test che tenga il limite. Si parte dalla SCENA disegnata, non dalla
    formula che la scena usa: si guarda quale inchiostro la lettera ha aggiunto
    sopra la mela e si pretende che stia tutto dentro la macchia chiara.
    """
    P = tema.PALETTE_GIOCO
    g = gioco(15, size=size)      # pool completo: maiuscole e accentate comprese
    schermo = pygame.Surface(size)
    g.disegna(schermo)            # prepara gli asset
    mela = g._pezzi["mela"]
    campo = g._campo(size)

    def ritaglia(carattere: str):
        """La sola mela, ritagliata dalla scena vera, con quel carattere sopra."""
        g.mele = [_Mela(2, carattere)]
        g.disegna(schermo)
        centro = g._centro_mela(campo, g.mele[0])
        return schermo.subsurface(mela.get_rect(center=centro)).copy()

    # Il riferimento e' la stessa mela COMPOSTA sullo sfondo, non il ritaglio con
    # alpha: il contorno nero sfumato viene diverso nei due casi e la sottrazione
    # lascerebbe una frangia che sembra lettera.
    liscia = ritaglia(" ")
    nera_liscia = pygame.mask.from_threshold(liscia, P["testo_accento"], (24, 24, 24, 255))
    fuori = pygame.mask.from_threshold(liscia, P["mela_chiara"], (24, 24, 24, 255))
    fuori.invert()
    fuori.erase(nera_liscia, (0, 0))  # il contorno nero non e' un posto vietato

    for carattere in sorted(g.pool):
        if not carattere.strip():
            continue
        scritta = pygame.mask.from_threshold(
            ritaglia(carattere), P["testo_accento"], (24, 24, 24, 255))
        scritta.erase(nera_liscia, (0, 0))   # via il contorno della mela: resta la lettera
        assert scritta.count() > 0, f"la lettera {carattere!r} non si e' disegnata"
        assert scritta.overlap(fuori, (0, 0)) is None, (
            f"la lettera {carattere!r} sborda dall'ovale chiaro a {size}")


@pytest.mark.parametrize("size", [(1920, 1080), (1024, 768)])
def test_la_lettera_e_cresciuta_rispetto_al_corpo_fisso(size):
    """Il corpo misurato deve battere il ripiego fisso, se no misurarlo non serve."""
    g = gioco(15, size=size)
    g.disegna(pygame.Surface(size))
    ripiego = tema.crea_font(tema.px_da_frazione(size[1], config.FRAZIONE_FONT_ORSO_LETTERA))
    prima = ripiego.render("a", True, (0, 0, 0)).get_bounding_rect()
    ora = g._font_lettera.render("a", True, (0, 0, 0)).get_bounding_rect()
    assert ora.height > prima.height


def test_la_mela_caduta_si_vede_davanti_all_orso():
    """L'orso e' alto il doppio: dietro di lui una mela caduta sparirebbe.

    L'orso si mette proprio sotto la mela che sta per cadere, quindi la mela che
    tocca terra cade sempre nella corsia dov'e' fermo: se si disegnasse prima di
    lui -- com'era -- il bambino perderebbe il segnale di cosa e' successo.
    """
    P = tema.PALETTE_GIOCO
    g = gioco()
    g.corsia_orso = 3
    g.cadute.append(_Caduta(3))
    g.disegna(g.app.schermo)
    campo = g._campo(SCHERMO)
    caduta = g._pezzi["mela_caduta"]
    posto = caduta.get_rect(midbottom=(g._x_corsia(campo, 3), g._piano(campo)))
    visibile = pygame.mask.from_threshold(
        g.app.schermo.subsurface(posto), P["mela"], (24, 24, 24, 255))
    attesa = pygame.mask.from_threshold(caduta, P["mela"], (24, 24, 24, 255))
    # Non l'uguaglianza al pixel: composta sul prato la sagoma guadagna qualche
    # pixel di frangia. Dietro l'orso ne sparirebbe la meta'.
    assert visibile.count() >= attesa.count() * 0.98


@pytest.mark.parametrize("size", [(1920, 1080), (1280, 720)])
def test_l_orso_della_schermata_di_fine_non_arriva_sulla_scritta(size):
    """L'orso di fine partita e' scollegato da quello in gioco, e serve.

    Alla taglia di gioco coprirebbe "Bravo!". Si misura sul disegno vero: il
    manto dell'orso deve finire sopra il primo pixel del colore d'accento, che
    nella schermata di fine e' proprio quella scritta.
    """
    P = tema.PALETTE_GIOCO
    g = gioco(size=size)
    g.fase = "finito"
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    manto = pygame.mask.from_threshold(schermo, P["orso"], (24, 24, 24, 255))
    scritta = pygame.mask.from_threshold(schermo, P["accento"], (24, 24, 24, 255))
    assert manto.count() and scritta.count()
    fondo_orso = max(r.bottom for r in manto.get_bounding_rects())
    cima_scritta = min(r.top for r in scritta.get_bounding_rects())
    assert fondo_orso < cima_scritta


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
    _mela(g, "A")
    g._digita("A")  # il bambino ha premuto MAIUSC+a
    assert g.prese == 1
    assert "gioco_sbagliato" not in g.app.suoni.eventi


def test_un_bersaglio_maiuscolo_NON_si_prende_con_la_minuscola():
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _mela(g, "A")
    g._digita("a")
    assert not (g.prese == 1)
    assert "gioco_sbagliato" in g.app.suoni.eventi


def test_un_bersaglio_minuscolo_NON_si_prende_col_maiusc():
    """L'altro verso: la maiuscola premuta a sproposito e' un errore come un
    altro, se no il MAIUSC diventa un tasto che non sbaglia mai."""
    g = gioco(PRIMA_LEZIONE_MAIUSCOLE)
    _mela(g, "a")
    g._digita("A")
    assert not (g.prese == 1)
    assert "gioco_sbagliato" in g.app.suoni.eventi


# --- la fase "pronti" (29 agosto 2026) -----------------------------------------
def test_il_gioco_nasce_in_pausa_e_non_genera_mele():
    g = PranzoOrso(AppFinta(), 2)
    assert g.fase == "pronti"
    for _ in range(600):
        g.aggiorna(1 / 60)
    assert g.mele == [], "la schermata resta ferma finche' non si preme la barra"


def test_entrare_annuncia_le_istruzioni_a_voce():
    g = PranzoOrso(AppFinta(), 2)
    g.entra()
    assert (config.ORSO_SLUG_PRONTI,) in g.app.suoni.annunci


def test_la_barra_spazio_avvia_la_partita():
    g = PranzoOrso(AppFinta(), 2)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    assert g.fase == "gioca"


def test_un_tasto_normale_durante_pronti_non_conta_come_errore():
    g = PranzoOrso(AppFinta(), 2)
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    assert g.fase == "pronti"
    assert g.app.suoni.eventi == []


def test_la_barra_spazio_non_suona_come_un_errore_e_non_costa_una_vita():
    """Bug segnalato da Riccardo: pygame manda anche un TEXTINPUT(" ") dietro al
    KEYDOWN della barra spaziatrice. Senza lo scarto in gestisci_evento, lo
    spazio che fa partire la partita veniva letto come una lettera sbagliata --
    e qui costava anche una vita (ORSO_VITA_SU_ERRORE)."""
    g = PranzoOrso(AppFinta(), 2)
    g.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    g.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert g.fase == "gioca"
    assert g.vite == config.ORSO_VITE
    assert g.app.suoni.eventi == []


@pytest.mark.parametrize("size", PROPORZIONI)
def test_il_pannello_pronti_sta_dentro_al_campo(size):
    g = gioco(size=size)
    g.fase = "pronti"
    schermo = pygame.Surface(size)
    g.disegna(schermo)
    campo = g._campo(size)
    pannello = disegna_pronti(schermo, campo, config.ORSO_ISTRUZIONI_PRONTI)
    assert campo.contains(pannello)


def test_il_campo_e_cresciuto_liberando_lo_spazio_del_sottotitolo():
    """Il sottotitolo nell'intestazione non c'e' piu': quello spazio va al campo."""
    campo = widget.riquadro(config.ORSO_FRAZIONE_CAMPO, SCHERMO)
    assert campo.top < int(SCHERMO[1] * 0.13), "il campo doveva salire di piu'"


def test_le_istruzioni_pronti_hanno_la_loro_clip_nel_manifesto():
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(
        encoding="utf-8")
    righe = dict(riga.split(";", 1) for riga in manifesto.splitlines() if ";" in riga)
    atteso = config.ORSO_ISTRUZIONI_PRONTI.replace("\n", " ")
    assert righe[config.ORSO_SLUG_PRONTI] == atteso
