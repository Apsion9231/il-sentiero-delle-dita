"""Test dell'annuncio vocale di "Come si fa" (Fase 3).

Segnalazione dell'educatrice: un carattere che si ottiene con DUE tasti veniva
annunciato solo col tasto finale, e il MAIUSC non si sentiva. A schermo c'era
gia' tutto -- due dita che si muovono, il tasto modificatore acceso, la scritta
"!  -  indice sinistro  +  MAIUSC" -- e sbagliava solo la voce, che e' il caso
peggiore: niente cade e niente si vede, semplicemente un bambino che non legge
ancora bene non sa che deve tenere premuto qualcosa.

Dal 9 settembre 2026 sul tasto composto la seconda clip diceva il MODIFICATORE
invece del dito, perche' il canale voce ne reggeva due. Dal 7 novembre 2026,
su richiesta dell'educatrice, le clip sono tre -- tasto, dito, modificatore --
e il gestore audio le tiene in fila (`tests/test_voci.py`, la coda).
"""
from pathlib import Path
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import dita
from core.lezioni import carica_lezioni
from core import lezioni as mod_lezioni
from ui import tema
from ui.scena_tutorial import ScenaTutorial

SCHERMO = (1280, 720)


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

    def annuncia(self, *slugs: str, fallback: str | None = None,
                 antirimbalzo: float = 0.0, protetta: bool = False,
                 cede: bool = False) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str, *, protetta: bool = False) -> None:
        self.eventi.append(evento)


class AppFinta:
    def __init__(self):
        self.lezioni = carica_lezioni()
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(SCHERMO)
        alt = SCHERMO[1]
        self.font_titolo = tema.crea_font(tema.px_da_frazione(alt, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(alt, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(tema.px_da_frazione(alt, config.FRAZIONE_FONT_PICCOLO))


def _annuncio(numero: int, voce: str) -> tuple[str, ...]:
    """Le clip che la scena manda in fila quando si chiede quel tasto."""
    scena = ScenaTutorial(AppFinta(), numero)
    scena.app.suoni.annunci.clear()
    scena._mostra(voce)
    assert len(scena.app.suoni.annunci) == 1
    return scena.app.suoni.annunci[0]


def _composti() -> list[tuple[int, str]]:
    """Ogni tasto nuovo che ha bisogno di un modificatore, lezione per lezione."""
    lez = carica_lezioni()
    return [(numero, voce)
            for numero in lez.numeri
            for voce in lez.tasti_da_mostrare(numero)
            if dita.modificatore_di(voce)]


def test_ci_sono_davvero_dei_tasti_composti():
    """Se un giorno non ce ne fossero piu', i test qui sotto passerebbero a vuoto."""
    assert len(_composti()) >= 10


def test_il_tasto_composto_dice_il_modificatore():
    for numero, voce in _composti():
        slugs = _annuncio(numero, voce)
        atteso = ("maiuscolo_destro", "maiuscolo_sinistro", "tasto_altgr")
        assert slugs[-1] in atteso, f"L{numero} '{voce}': {slugs}"


def test_il_tasto_composto_dice_anche_il_dito():
    """Tasto, dito, modificatore: lo stesso ordine della scritta sotto la tastiera.

    Richiesta dell'educatrice (7 novembre 2026): sui caratteri col MAIUSC si
    sentiva "maiuscolo destro" e non il dito che preme il tasto.
    """
    scena = ScenaTutorial(AppFinta(), 10)
    for numero, voce in _composti():
        slugs = _annuncio(numero, voce)
        assert len(slugs) == 3, f"L{numero} '{voce}': {slugs}"
        assert slugs[1] == scena._slug_dito(scena._dito_principale(voce)), (voce, slugs)


def test_l_esclamativo_si_annuncia_per_intero():
    """Un caso scritto per esteso: si legge senza conoscere le regole sopra."""
    assert _annuncio(10, "!") == ("let_esclamativo", "mignolo_sinistro", "maiuscolo_destro")
    assert _annuncio(15, "@") == ("let_chiocciola", "mignolo_destro", "tasto_altgr")


def test_ogni_clip_annunciata_esiste():
    """Ogni clip che le Istruzioni chiedono, in ogni lezione, sta davvero su disco.

    Una clip che manca non fa cadere niente: `annuncia` salta in silenzio quella
    parola. Cosi' fino al 7 novembre 2026 lo spazio diceva "spazio" e non il dito:
    il dito cercava "pollice_destro", che non e' mai esistita.
    """
    cartella = Path(config.CARTELLA_AUDIO) / "voce"
    if not cartella.is_dir():
        pytest.skip("clip vocali non generate su questa macchina")
    lez = carica_lezioni()
    mancano = []
    for numero in lez.numeri:
        for voce in lez.tasti_da_mostrare(numero):
            for slug in _annuncio(numero, voce):
                if not (cartella / f"{slug}.wav").is_file():
                    mancano.append((numero, voce, slug))
    assert not mancano


def test_lo_spazio_e_alt_gr_dicono_il_pollice():
    assert _annuncio(1, "spazio") == ("spazio", "pollice")
    assert _annuncio(15, "altgr") == ("tasto_altgr", "pollice")


def _clic_sul_tasto(codice: str) -> tuple[str, ...] | None:
    """Clicca sulla tastiera disegnata il tasto `codice` e dice cosa si sente."""
    scena = ScenaTutorial(AppFinta(), 15)
    scena.passo_dita = None
    rect = scena._rect_tastiera(SCHERMO)
    centro = dict(scena.tastiera.disposizione(rect))[codice].center
    scena.app.suoni.annunci.clear()
    scena.gestisci_evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=centro))
    return scena.app.suoni.annunci[-1] if scena.app.suoni.annunci else None


def test_cliccare_i_tasti_che_non_scrivono_li_descrive():
    """MAIUSC, ALT GR e INVIO sulla tastiera disegnata: prima non dicevano niente."""
    assert _clic_sul_tasto(dita.TASTO_ALTGR) == ("tasto_altgr", "pollice")
    assert _clic_sul_tasto(dita.TASTO_MAIUSC_SX) == ("maiuscolo_sinistro", "mignolo_sinistro")
    assert _clic_sul_tasto(dita.TASTO_MAIUSC_DX) == ("maiuscolo_destro", "mignolo_destro")
    assert _clic_sul_tasto(dita.tasto_invio()) == ("tasto_invio", "mignolo_destro")


def test_premere_alt_gr_da_solo_lo_descrive():
    """Il tasto vero: ALT GR non scrive niente, quindi arriva solo come KEYDOWN."""
    scena = ScenaTutorial(AppFinta(), 15)
    scena.passo_dita = None
    scena.app.suoni.annunci.clear()
    scena.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RALT, mod=0,
                                             unicode="", scancode=0))
    assert scena.app.suoni.annunci == [("tasto_altgr", "pollice")]
    assert scena.tasto_corrente == mod_lezioni.NUOVO_ALTGR


def test_il_maiusc_annunciato_e_quello_della_mano_opposta():
    """Il MAIUSC lo tiene il mignolo della mano che NON preme la lettera.

    Il dito bersaglio lo sa gia' `core/dita.py`: qui si verifica che la voce
    dica lo stesso, se no il bambino sente "destro" e vede muoversi il mignolo
    sinistro.
    """
    scena = ScenaTutorial(AppFinta(), 10)
    for numero, voce in _composti():
        if dita.modificatore_di(voce) != "maiusc":
            continue
        id_dito = scena._dito_principale(voce)
        mano = "destro" if dita.dito_maiusc(id_dito) == "mignolo_dx" else "sinistro"
        assert _annuncio(numero, voce)[-1] == f"maiuscolo_{mano}", (voce, id_dito)


def test_il_tasto_semplice_dice_ancora_il_dito():
    """Quello che non e' composto non cambia: "effe" + "indice sinistro"."""
    assert _annuncio(1, "f") == ("let_f", "indice_sinistro")


def test_il_maiusc_come_tasto_nuovo_dice_il_dito():
    """Alla lezione 8 il MAIUSC E' il bersaglio, non il modificatore.

    Li' la seconda clip resta il dito, perche' il tasto da premere e' uno solo.
    """
    assert _annuncio(8, "maiusc_dx") == ("maiuscolo_destro", "mignolo_destro")


# --- il pulsante TUTTI, tolto il 10 settembre 2026 ---------------------------
#
# Richiesta dell'educatrice: la tastiera deve gia' mostrare tutti i tasti
# evidenziati all'ingresso, esattamente come faceva premendo TUTTI, e il pulsante
# sparisce. La vista d'insieme non si perde -- e' lo stato di partenza -- si perde
# solo il modo di TORNARCI dopo aver chiesto un tasto.


def test_nessun_pulsante_senza_tasto():
    """Ogni pulsante e' un tasto vero: il None di TUTTI non c'e' piu'.

    Era in testa a `voci`, e da li' arrivava a `_mostra`, al disegno
    dell'etichetta e all'annuncio "tutti".
    """
    for numero in range(1, 16):
        scena = ScenaTutorial(AppFinta(), numero)
        assert None not in scena.voci, f"lezione {numero}: c'e' ancora una voce nulla"
        assert scena.voci == scena.tasti_nuovi
        assert len(scena.voci) == len(scena._zone_bottoni(SCHERMO)), (
            f"lezione {numero}: pulsanti e voci non corrispondono"
        )


def test_all_ingresso_la_tastiera_accende_tutti_i_tasti_nuovi():
    """Lo stato d'ingresso e' quello che prima dava il pulsante TUTTI.

    Si guarda cosa la scena manda DAVVERO alla tastiera (`stato_tastiera`), non
    il solo campo `tasto_corrente`. Nella lezione 1 l'ingresso vero viene dopo
    la pagina "Dove mettere le dita" (E15), che si attraversa col PROSEGUI.
    """
    for numero in range(1, 16):
        scena = ScenaTutorial(AppFinta(), numero)
        while scena.passo_dita is not None:
            scena.prosegui_dita()
        evidenziati, bersaglio = scena.stato_tastiera()
        attesi = {mod_lezioni.tasto_di(v) for v in scena.tasti_nuovi}
        assert bersaglio is None, f"lezione {numero}: c'e' gia' un bersaglio all'ingresso"
        assert evidenziati == {c for c in attesi if c}, (
            f"lezione {numero}: all'ingresso non sono accesi tutti i tasti nuovi"
        )


def test_chiedere_un_tasto_lo_accende_da_solo():
    """Tolto TUTTI, il resto della schermata continua a fare quello che faceva."""
    scena = ScenaTutorial(AppFinta(), 1)
    scena._mostra(scena.voci[0])
    evidenziati, bersaglio = scena.stato_tastiera()
    assert bersaglio == mod_lezioni.tasto_di(scena.voci[0])
    assert bersaglio not in evidenziati, "il bersaglio non e' anche un evidenziato"


def test_nessun_annuncio_dice_piu_tutti():
    """La clip `tutti` e' orfana: nessuna voce della scena la chiede piu'."""
    for numero in range(1, 16):
        scena = ScenaTutorial(AppFinta(), numero)
        for voce in scena.voci:
            scena.app.suoni.annunci.clear()
            scena._mostra(voce)
            for slugs in scena.app.suoni.annunci:
                assert "tutti" not in slugs, f"lezione {numero}, voce {voce!r}"


def test_ogni_tasto_nuovo_si_puo_chiedere_senza_cadere():
    """Difetto vecchio, trovato il 10 settembre 2026 scrivendo i test qui sopra.

    `core.lezioni.dita_di` leggeva `_TASTO_DEL_TOKEN[voce]`, dove l'INVIO non
    c'e' (il suo codice dipende dalla disposizione): chiedere INVIO nella lezione
    6 -- col pulsante, con la freccia o premendolo davvero -- alzava un KeyError e
    faceva cadere l'app. Non c'entra col pulsante TUTTI: cadeva anche prima.
    """
    for numero in range(1, 16):
        scena = ScenaTutorial(AppFinta(), numero)
        for voce in scena.voci:
            scena._mostra(voce)
            evidenziati, bersaglio = scena.stato_tastiera()
            assert bersaglio is not None, f"lezione {numero}, voce {voce!r}"


# --- le scritte dei pulsanti, E6 (24 ottobre 2026) ----------------------------
#
# Richiesta dell'educatrice: "le lettere che appaiono nei riquadri sono un po'
# piccole". Erano in font_piccolo, un corpo pensato per le didascalie, dentro
# pulsanti che ne avrebbero tenuto uno doppio.


def test_un_carattere_solo_riempie_il_suo_pulsante():
    """Un pulsante di un carattere ha una scritta alta almeno meta' pulsante.

    Prima era un terzo scarso (49 px in 107 a 1080p), e per "!", "-" o '"' il
    segno vero e proprio era una lineetta.
    """
    for schermo in ((1920, 1080), (1280, 720)):
        for numero in range(1, 16):
            scena = ScenaTutorial(AppFinta(), numero)
            for rect, i in scena._zone_bottoni(schermo):
                testo = scena.scritta(scena.voci[i])
                font = scena.font_pulsante(rect, testo)
                assert font.size(testo)[0] <= rect.width, (
                    f"{schermo} lezione {numero}: {testo!r} esce dal pulsante")
                if len(testo) == 1:
                    assert font.get_height() >= rect.height * 0.5, (
                        f"{schermo} lezione {numero}: {testo!r} e' alta "
                        f"{font.get_height()} px in un pulsante di {rect.height}")


# --- MAIUSC + lettera, R22 (24 ottobre 2026) ----------------------------------
#
# Rilievo del revisore esterno: premendo MAIUSC+a la schermata mostrava e diceva
# "a", perche' il TEXTINPUT passava da un .lower(). Proprio cio' che le lezioni
# dei MAIUSC insegnano spariva.


def _premi(scena, testo: str) -> None:
    scena.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=testo))


def _oltre_le_dita(scena) -> ScenaTutorial:
    """Attraversa la pagina "Dove mettere le dita", che ignora le lettere."""
    while scena.passo_dita is not None:
        scena.prosegui_dita()
    return scena


def test_maiusc_piu_a_si_vede_e_si_sente_maiuscola():
    scena = _oltre_le_dita(ScenaTutorial(AppFinta(), 8))
    scena.app.suoni.annunci.clear()
    _premi(scena, "A")
    assert scena.tasto_corrente == "A"
    evidenziati, bersaglio = scena.stato_tastiera()
    assert bersaglio == "lett_a"
    # La A e' della mano sinistra: il MAIUSC e' quello destro.
    assert "maiusc_dx" in evidenziati
    assert scena.app.suoni.annunci[-1][-1] == "maiuscolo_destro"


def test_la_minuscola_resta_minuscola():
    scena = _oltre_le_dita(ScenaTutorial(AppFinta(), 8))
    scena.app.suoni.annunci.clear()
    _premi(scena, "a")
    assert scena.tasto_corrente == "a"
    evidenziati, bersaglio = scena.stato_tastiera()
    assert bersaglio == "lett_a" and not evidenziati
    assert scena.app.suoni.annunci[-1] == ("let_a", "mignolo_sinistro")


def test_i_pulsanti_scrivono_le_lettere_come_si_digitano():
    """Sui pulsanti "a s d f l", non "A S D F L": a e A devono restare due cose."""
    scena = ScenaTutorial(AppFinta(), 1)
    scritte = [scena.scritta(v) for v in scena.voci]
    assert scritte[:5] == ["a", "s", "d", "f", "l"]
    assert scritte[5] == mod_lezioni.etichetta_di("spazio")
    assert ScenaTutorial.scritta("A") == "A"


# --- "Dove mettere le dita", E15 (24 ottobre 2026) ----------------------------
#
# Richiesta dell'educatrice: manca una parte che spieghi dove si appoggiano le
# dita. E' una pagina in due passi in testa alle Istruzioni di ogni lezione: la
# posizione di partenza e' sempre la stessa (Riccardo, 24 ottobre 2026).


def _tasti_di_riposo(dita_accese) -> set[str]:
    return {dita.TASTO_RIPOSO[d] for d in dita_accese}


def test_ogni_lezione_si_apre_sulle_dita():
    for numero in range(1, 16):
        assert ScenaTutorial(AppFinta(), numero).passo_dita == 0, numero


def test_ogni_passo_accende_i_tasti_di_riposo_delle_sue_dita():
    """Prima la fila base intera, F e J comprese; poi la barra per i pollici."""
    scena = ScenaTutorial(AppFinta(), 1)
    attesi = [{"lett_a", "lett_s", "lett_d", "lett_f",
               "lett_j", "lett_k", "lett_l", "o_grave"},
              {"spazio"}]
    for atteso in attesi:
        evidenziati, bersaglio = scena.stato_tastiera()
        assert evidenziati == atteso and bersaglio is None
        scena.prosegui_dita()


def test_le_dita_accese_restano_ferme_sul_loro_tasto():
    """Alle mani arriva ogni dito del passo col SUO tasto di riposo.

    E' il contratto di ui/mani.py::disegna_mani: un dito il cui bersaglio e' il
    tasto di riposo si accende e non si muove. Cosi' la pagina non ridisegna le
    mani, e quando cambieranno (pacchetto 10) le prendera' cambiate.
    """
    scena = ScenaTutorial(AppFinta(), 1)
    tutte: set[str] = set()
    for _, _, _, dita_accese in config.ISTRUZIONI_PASSI_DITA:
        assert scena.bersagli_mani() == {d: dita.TASTO_RIPOSO[d] for d in dita_accese}
        tutte |= set(dita_accese)
        scena.prosegui_dita()
    assert tutte == set(dita.TASTO_RIPOSO), "qualche dito non si accende mai"


def test_ogni_passo_si_sente():
    scena = ScenaTutorial(AppFinta(), 1)
    scena.entra()
    for slug, _, _, _ in config.ISTRUZIONI_PASSI_DITA:
        assert scena.app.suoni.annunci[-1] == (slug,)
        scena.prosegui_dita()


def test_dopo_l_ultimo_passo_le_istruzioni_di_sempre():
    scena = ScenaTutorial(AppFinta(), 1)
    for _ in config.ISTRUZIONI_PASSI_DITA:
        scena.prosegui_dita()
    assert scena.passo_dita is None
    evidenziati, _ = scena.stato_tastiera()
    assert evidenziati == {mod_lezioni.tasto_di(v) for v in scena.tasti_nuovi}


def test_la_barra_e_le_lettere_non_saltano_il_passo():
    """Il bambino sta appoggiando le dita: un pollice sulla barra non e' un si'."""
    scena = ScenaTutorial(AppFinta(), 1)
    scena.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    scena.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    scena.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="f"))
    assert scena.passo_dita == 0
    scena.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert scena.passo_dita == 1


def test_le_clip_dei_passi_sono_nel_manifesto():
    slug_manifesto = {riga.split(";", 1)[0] for riga in (
        config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8").splitlines()}
    for slug, _, _, _ in config.ISTRUZIONI_PASSI_DITA:
        assert slug in slug_manifesto, slug
