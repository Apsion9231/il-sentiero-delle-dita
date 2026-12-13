"""Test della schermata "Scegli il gioco" (`ui/scena_scelta_gioco.py`).

Le cose che si collaudano qui sono quelle che NON farebbero cadere niente da
sole, e che si vedrebbero solo aprendo l'app: un quadrato vuoto diventato
cliccabile (si aprirebbe un gioco che non esiste), la freccia "avanti" ancora
presente sull'ultima pagina, un titolo che sfonda la propria card, un corpo del
carattere diverso da card a card, le orme che sconfinano sotto le card, o un
posto del sentiero che sparisce perche' le pagine non coprono tutto l'elenco.

Si parte SEMPRE dalla scena, mai da `ui/widget.py`: misurare li' vorrebbe dire
collaudare il widget invece del collegamento (e' la trappola gia' annotata in
tests/test_scena_tastiere.py).
"""
import csv
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import impostazioni, profili
from core.lezioni import carica_lezioni
from giochi import elenco
from ui import tema, widget
from ui.scena_scelta_gioco import ScenaSceltaGioco, pagine, posti

RISOLUZIONI = [(1920, 1080), (1280, 720)]
MANIFESTO = Path(__file__).resolve().parent.parent / "scripts" / "voci_manifest.csv"


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    tema.applica_font(impostazioni.FONT_DEFAULT)
    pygame.quit()
    tema.svuota_cache_font()  # vedi la nota in archivio/test_scena_crediti.py


class SuoniFinti:
    def __init__(self):
        self.annunci: list[tuple[str, ...]] = []
        self.eventi: list[str] = []

    def annuncia(self, *slugs: str, **kw) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str, **kw) -> None:
        self.eventi.append(evento)


class AppFinta:
    """Solo cio' che la scena tocca davvero.

    I corpi si ricavano dalle frazioni VERE di config: con corpi fissi si
    collauderebbe un font che l'app non usa mai (lezione di test_scena_tastiere).
    """

    def __init__(self, size=(1920, 1080)):
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(size)
        self.altezza = size[1]
        self.lezioni = carica_lezioni()
        self.profilo_attivo = profili.Profilo(nome="Emi", avatar="marmotta")
        # I giochi la leggono appena nascono (velocita' scelta dall'educatrice).
        self.impostazioni = impostazioni.Impostazioni()
        self.aperte: list = []
        h = size[1]
        self.font_titolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_PICCOLO))

    def push(self, scena) -> None:
        self.aperte.append(scena)


def _scena(size=(1920, 1080), pagina=0, lezione=1):
    app = AppFinta(size)
    scena = ScenaSceltaGioco(app, lezione)
    scena.pagina = pagina
    scena.selezione = 0
    return app, scena


def _stanza(size):
    """Scena con gli asset gia' ritagliati (le orme servono misurate)."""
    app, scena = _scena(size)
    scena._prepara_asset(size)
    return app, scena


def _tipi(scena, size):
    return [tipo for _, tipo, _ in scena._voci(size)]


def _tasto(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key)


# --- il sentiero: dodici posti in quattro pagine ------------------------------
def test_i_posti_sono_il_rifugio_i_dieci_giochi_e_la_vetta():
    elenco_posti = posti()
    assert len(elenco_posti) == config.TOTALE_GIOCHI + 2
    assert elenco_posti[0][0] == "rifugio"
    assert elenco_posti[-1][0] == "vetta"
    assert [p[1] for p in elenco_posti[1:-1]] == list(elenco.GIOCHI)


def test_le_pagine_coprono_tutti_i_posti_senza_perderne_nessuno():
    """Un posto oltre l'ultima pagina sparirebbe in silenzio."""
    _, scena = _scena()
    visti = []
    for pagina in range(pagine()):
        visti += [(tipo, posto) for _, tipo, posto in scena._slot((1920, 1080), pagina)]
    assert visti == posti()


def test_le_quattro_pagine_sono_quelle_chieste():
    """rifugio+2, 3, 3, 2+vetta: e' l'impianto deciso con l'educatrice."""
    _, scena = _scena()
    attesi = [
        ["rifugio", "gioco", "gioco"],
        ["gioco", "gioco", "gioco"],
        ["gioco", "gioco", "gioco"],
        ["gioco", "gioco", "vetta"],
    ]
    assert pagine() == len(attesi)
    for pagina, atteso in enumerate(attesi):
        assert [t for _, t, _ in scena._slot((1920, 1080), pagina)] == atteso


# --- le voci attive: cosa si puo' scegliere e cosa no -------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_prima_pagina_non_ha_la_freccia_indietro(size):
    _, scena = _scena(size, pagina=0)
    assert "sx" not in _tipi(scena, size)
    assert _tipi(scena, size)[-1] == "dx"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_l_ultima_pagina_non_ha_la_freccia_avanti(size):
    _, scena = _scena(size, pagina=pagine() - 1)
    assert "dx" not in _tipi(scena, size)
    assert _tipi(scena, size)[0] == "sx"


def test_le_pagine_di_mezzo_hanno_tutte_e_due_le_frecce():
    size = (1920, 1080)
    for pagina in range(1, pagine() - 1):
        _, scena = _scena(size, pagina=pagina)
        tipi = _tipi(scena, size)
        assert tipi[0] == "sx" and tipi[-1] == "dx"


def test_rifugio_e_vetta_non_sono_voci():
    """Sono scenografia: non si cliccano e non prendono il focus."""
    size = (1920, 1080)
    for pagina in (0, pagine() - 1):
        _, scena = _scena(size, pagina=pagina)
        for _, tipo, _ in scena._voci(size):
            assert tipo in ("sx", "dx", "card")


def test_i_quadrati_vuoti_non_sono_voci():
    """Un gioco che non esiste non deve poter essere aperto."""
    size = (1920, 1080)
    for pagina in range(pagine()):
        _, scena = _scena(size, pagina=pagina)
        for _, tipo, posto in scena._voci(size):
            if tipo == "card":
                assert posto.esiste


def test_le_card_giocabili_ci_sono_tutte():
    """Nessun gioco esistente resta irraggiungibile da qualche pagina."""
    size = (1920, 1080)
    trovati = []
    for pagina in range(pagine()):
        _, scena = _scena(size, pagina=pagina)
        trovati += [p.chiave for _, t, p in scena._voci(size) if t == "card"]
    assert trovati == [p.chiave for p in elenco.GIOCHI if p.esiste]


def test_le_voci_seguono_l_ordine_a_schermo():
    """Il TAB deve seguire l'occhio: da sinistra a destra."""
    size = (1920, 1080)
    for pagina in range(pagine()):
        _, scena = _scena(size, pagina=pagina)
        x = [rect.centerx for rect, _, _ in scena._voci(size)]
        assert x == sorted(x)


def test_zone_e_voci_sono_la_stessa_cosa():
    """`_zone` e' quello che usa il mouse: se divergesse dal ciclo del TAB, un
    clic aprirebbe un gioco diverso da quello a fuoco."""
    size = (1920, 1080)
    for pagina in range(pagine()):
        _, scena = _scena(size, pagina=pagina)
        voci = scena._voci(size)
        assert scena._zone(size) == [(r, i) for i, (r, _, _) in enumerate(voci)]


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_mai_piu_di_cinque_elementi_a_schermata(size):
    """REDLINE: <= 5 elementi. Tre posti piu' due frecce fa esattamente cinque,
    ed e' il motivo per cui i posti per pagina sono tre."""
    _, scena = _scena(size)
    for pagina in range(pagine()):
        scena.pagina = pagina
        elementi = len(scena._slot(size, pagina)) + len(
            [t for t in _tipi(scena, size) if t in ("sx", "dx")])
        assert elementi <= 5


# --- aprire un gioco ----------------------------------------------------------
def test_la_card_apre_il_suo_gioco_con_la_lezione_giusta():
    """Il gioco si adatta alla lezione: il numero deve arrivargli intatto."""
    size = (1920, 1080)
    app, scena = _scena(size, pagina=0, lezione=7)
    voci = scena._voci(size)
    scena.selezione = next(i for i, (_, t, _) in enumerate(voci) if t == "card")
    scena._attiva()
    assert len(app.aperte) == 1
    aperto = app.aperte[0]
    assert isinstance(aperto, voci[scena.selezione][2].classe)
    assert aperto.numero == 7


def test_ogni_card_apre_il_gioco_del_proprio_posto():
    size = (1920, 1080)
    for pagina in range(pagine()):
        app, scena = _scena(size, pagina=pagina)
        for i, (_, tipo, posto) in enumerate(scena._voci(size)):
            if tipo != "card":
                continue
            app.aperte.clear()
            scena.selezione = i
            scena._attiva()
            assert isinstance(app.aperte[0], posto.classe)


def test_un_clic_su_un_quadrato_vuoto_non_apre_niente():
    """E' il difetto peggiore possibile qui: aprire un gioco che non c'e'.

    Si cercano i segnaposto in TUTTE le pagine invece di fissare quella che oggi
    ne ha di piu': ogni gioco nuovo ne riempie uno, e un test che nomina la
    pagina smette di collaudare qualcosa nel momento in cui quella si riempie.

    Dal decimo gioco ("Pulisci il bosco", 7 settembre 2026) i dieci posti sono
    TUTTI pieni: non esiste piu' nessun segnaposto da cliccare. Il test resta
    -- e torna a collaudare davvero il giorno che un undicesimo gioco alza
    `config.TOTALE_GIOCHI` e riapre un posto vuoto -- ma non deve fallire nel
    frattempo per l'assenza stessa della cosa che protegge.
    """
    size = (1920, 1080)
    vuoti = 0
    for pagina in range(pagine()):
        app, scena = _scena(size, pagina=pagina)
        for rect, tipo, posto in scena._slot(size, pagina):
            if tipo != "gioco" or posto.esiste:
                continue
            vuoti += 1
            scena.gestisci_evento(pygame.event.Event(
                pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        assert app.aperte == []
    if not vuoti:
        pytest.skip("nessun segnaposto: tutti e dieci i posti del sentiero esistono")


def test_un_clic_sul_rifugio_non_apre_niente():
    size = (1920, 1080)
    app, scena = _scena(size, pagina=0)
    rect = scena._slot(size, 0)[0][0]
    scena.gestisci_evento(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
    assert app.aperte == []


# --- sfogliare ----------------------------------------------------------------
def test_la_freccia_avanti_gira_pagina():
    size = (1920, 1080)
    _, scena = _scena(size, pagina=0)
    scena.selezione = len(scena._voci(size)) - 1     # la freccia avanti
    scena._attiva()
    assert scena.pagina == 1


def test_la_freccia_indietro_torna_alla_pagina_prima():
    size = (1920, 1080)
    _, scena = _scena(size, pagina=2)
    scena.selezione = 0                              # la freccia indietro
    scena._attiva()
    assert scena.pagina == 1


def test_non_si_esce_dal_sentiero():
    """Oltre l'ultima pagina non c'e' niente: suono e basta, nessun salto."""
    size = (1920, 1080)
    app, scena = _scena(size, pagina=pagine() - 1)
    scena._gira(+1)
    assert scena.pagina == pagine() - 1
    assert "elemento_bloccato" in app.suoni.eventi


def test_girando_avanti_il_focus_va_sulla_prima_card():
    size = (1920, 1080)
    _, scena = _scena(size, pagina=0)
    scena._gira(+1)
    _, tipo, posto = scena._voci(size)[scena.selezione]
    assert tipo == "card"
    assert posto.chiave == elenco.GIOCHI[2].chiave    # il terzo gioco


def test_tornando_indietro_il_focus_va_sull_ultima_card():
    """E' quella da cui si arriva: il focus non salta dall'altra parte."""
    size = (1920, 1080)
    _, scena = _scena(size, pagina=2)
    scena._gira(-1)
    voci = scena._voci(size)
    carte = [i for i, (_, t, _) in enumerate(voci) if t == "card"]
    assert scena.selezione == carte[-1]


def test_su_una_pagina_senza_card_il_focus_resta_sulla_freccia_giusta():
    """Su una pagina tutta segnaposto il focus deve finire su una FRECCIA, e su
    quella che porta avanti quando c'e': senza, finirebbe sulla freccia indietro
    e per proseguire servirebbe un TAB in piu'.

    Le pagine vuote si CERCANO invece di nominarle. Fino al quinto gioco quella
    tutta vuota era la terza; col sesto e' rimasta solo l'ultima; col nono
    ("L'ululato del lupo", 6 settembre 2026) quell'ultima pagina ha preso un
    gioco vero e la pagina tutta segnaposto e' sparita -- e da qui non torna
    piu': al decimo gioco i segnaposto saranno zero, non due. Il test resta
    (si riattiva da solo se un giorno il roster si accorciasse) ma non ha piu'
    nulla da collaudare: si salta invece di fallire.
    """
    size = (1920, 1080)
    _, base = _scena(size, pagina=0)
    vuote = [p for p in range(1, pagine())
             if not any(t == "gioco" and posto.esiste
                        for _, t, posto in base._slot(size, p))]
    if not vuote:
        pytest.skip("nessuna pagina tutta segnaposto con il roster attuale")
    for vuota in vuote:
        _, scena = _scena(size, pagina=vuota - 1)
        scena._gira(+1)
        assert scena.pagina == vuota
        tipi = [t for _, t, _ in scena._voci(size)]
        assert set(tipi) <= {"sx", "dx"}
        assert scena._voci(size)[scena.selezione][1] == ("dx" if "dx" in tipi else "sx")


def test_col_mouse_il_focus_resta_sotto_il_puntatore_e_non_parla():
    """Difetto segnalato da Riccardo: cliccando "avanti" col mouse si sentiva
    subito il nome della prima card della pagina nuova, col puntatore ancora
    fermo sulla freccia. Col mouse il focus E' il puntatore."""
    size = (1920, 1080)
    app, scena = _scena(size, pagina=0)
    freccia = [r for r, t, _ in scena._voci(size) if t == "dx"][0]
    app.suoni.annunci.clear()
    scena.gestisci_evento(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, button=1, pos=freccia.center))
    assert scena.pagina == 1
    # Il puntatore e' ancora sulla freccia avanti, che nella pagina nuova sta
    # nello stesso punto: il focus e' li', e non si e' annunciato nessun gioco.
    assert scena._voci(size)[scena.selezione][1] == "dx"
    assert app.suoni.annunci == []


def test_con_la_tastiera_invece_il_focus_va_sulla_card_e_la_annuncia():
    """Li' non c'e' nessun puntatore da rispettare, e il nome serve a sapere
    dove si e' finiti."""
    size = (1920, 1080)
    app, scena = _scena(size, pagina=0)
    scena.selezione = len(scena._voci(size)) - 1
    app.suoni.annunci.clear()
    scena.gestisci_evento(_tasto(pygame.K_RETURN))
    assert scena.pagina == 1
    assert scena._voci(size)[scena.selezione][1] == "card"
    assert app.suoni.annunci == [("gioco_lupo",)]


def test_durante_lo_scorrimento_non_si_ascolta_niente():
    """I rettangoli sono gia' quelli della pagina d'arrivo, che sta ancora
    entrando: un clic ci aprirebbe un gioco che il dito non ha visto."""
    size = (1920, 1080)
    app, scena = _scena(size, pagina=0)
    scena._gira(+1)
    assert scena._resta > 0
    prima = scena.selezione
    scena.gestisci_evento(_tasto(pygame.K_TAB))
    scena.gestisci_evento(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, button=1, pos=scena._voci(size)[0][0].center))
    assert scena.selezione == prima
    assert app.aperte == []


def test_lo_scorrimento_finisce_entro_il_tetto_della_redline():
    _, scena = _scena()
    scena._gira(+1)
    assert scena._resta <= config.DURATA_ANIMAZIONE_MS / 1000
    scena.aggiorna(config.DURATA_ANIMAZIONE_MS / 1000)
    assert scena._resta == 0


def test_con_riduci_movimento_la_pagina_cambia_di_colpo():
    _, scena = _scena()
    config.RIDUCI_MOVIMENTO = True
    try:
        scena._gira(+1)
        assert scena._resta == 0
    finally:
        config.RIDUCI_MOVIMENTO = False


# --- tastiera -----------------------------------------------------------------
def test_il_tab_gira_fra_le_voci_della_pagina():
    size = (1920, 1080)
    _, scena = _scena(size, pagina=1)
    n = len(scena._voci(size))
    for atteso in range(1, n + 1):
        scena.gestisci_evento(_tasto(pygame.K_TAB))
        assert scena.selezione == atteso % n


def test_al_confine_solo_sull_ultima_voce():
    """E' quello che manda il TAB al pulsante Indietro globale."""
    size = (1920, 1080)
    app, scena = _scena(size, pagina=1)
    app.schermo = pygame.Surface(size)
    n = len(scena._voci(size))
    for i in range(n):
        scena.selezione = i
        assert scena.al_confine() == (i == n - 1)


def test_l_indietro_globale_resta_visibile():
    """Qui non c'e' un secondo Indietro al centro, quindi quello grande serve."""
    _, scena = _scena()
    assert scena.mostra_indietro()


# --- voce ---------------------------------------------------------------------
def test_all_entrata_si_annuncia_il_titolo():
    app, scena = _scena()
    scena.entra()
    assert app.suoni.annunci == [("scegli_il_gioco",)]


def test_ogni_voce_ha_una_clip_che_esiste_nel_manifesto():
    """Uno slug inventato non fa cadere niente: la voce semplicemente tace."""
    with MANIFESTO.open(encoding="utf-8", newline="") as f:
        slug_noti = {riga[0] for riga in csv.reader(f, delimiter=";") if riga}
    size = (1920, 1080)
    for pagina in range(pagine()):
        _, scena = _scena(size, pagina=pagina)
        for i in range(len(scena._voci(size))):
            assert scena._etichetta_vocale(i) in slug_noti


def test_le_frecce_dicono_avanti_e_indietro():
    size = (1920, 1080)
    _, scena = _scena(size, pagina=1)
    voci = scena._voci(size)
    assert scena._etichetta_vocale(0) == "indietro"
    assert scena._etichetta_vocale(len(voci) - 1) == "avanti"


# --- geometria ----------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_card_e_quadrata_e_non_si_deforma(size):
    """La cella e' uno SPAZIO DISPONIBILE, non una forma da riempire: e' la
    lezione dei tasti schiacciati della tastiera virtuale."""
    _, scena = _scena(size)
    for rect in scena._celle(size):
        assert rect.width == rect.height == scena._lato_card(size)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_lato_e_il_minimo_fra_i_due_vincoli(size):
    larghezza, altezza = size
    _, scena = _scena(size)
    cella = int(larghezza * config.FASCIA_POSTI_SCELTA) / config.POSTI_PER_PAGINA_SCELTA
    assert scena._lato_card(size) == int(min(
        cella * config.FRAZIONE_CARD_SCELTA,
        altezza * config.FRAZIONE_ALTEZZA_CARD_SCELTA))


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_card_non_si_toccano(size):
    """Fra due card ci vanno le orme: senza varco non c'e' sentiero."""
    _, scena = _scena(size)
    celle = scena._celle(size)
    for sinistra, destra in zip(celle, celle[1:]):
        assert destra.left > sinistra.right


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_tutto_sta_dentro_lo_schermo(size):
    """Card, titoli e frecce: niente esce dai bordi a nessuna risoluzione."""
    schermo = pygame.Rect(0, 0, *size)
    _, scena = _scena(size)
    for rect in scena._celle(size):
        assert schermo.contains(rect)
        assert schermo.contains(scena._rect_titolo(rect, size))
    for verso in ("sx", "dx"):
        assert schermo.contains(scena._rect_freccia(size, verso))


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_frecce_stanno_fuori_dalla_fascia_delle_card(size):
    """Se ci entrassero, la pagina che scorre le coprirebbe."""
    _, scena = _scena(size)
    banda = pygame.Rect(0, 0, int(size[0] * config.FASCIA_POSTI_SCELTA), size[1])
    banda.centerx = size[0] // 2
    for verso in ("sx", "dx"):
        assert not banda.colliderect(scena._rect_freccia(size, verso))


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_card_non_finiscono_sotto_il_titolo(size):
    _, scena = _scena(size)
    base_titolo = int(size[1] * config.CENTRO_Y_TITOLO_SCELTA) \
        + AppFinta(size).font_titolo.get_height() // 2
    assert scena._celle(size)[0].top > base_titolo


# --- i titoli sotto le card ---------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_ogni_titolo_sta_nel_suo_riquadro(size):
    """Su due righe al massimo, e nessuna riga piu' larga della card."""
    _, scena = _scena(size)
    rect = scena._rect_titolo(scena._celle(size)[0], size)
    font = scena._font_titolo_card(size)
    passo = int(font.get_height() * tema.INTERLINEA)
    for posto in elenco.GIOCHI:
        if not posto.esiste:
            continue
        righe = widget.avvolgi(posto.titolo, font, int(rect.width * 0.92))
        assert len(righe) <= config.RIGHE_TITOLO_SCELTA
        assert max(font.size(r)[0] for r in righe) <= rect.width * 0.92
        alta = (len(righe) - 1) * passo + font.get_height()
        assert alta <= rect.height * 0.92


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_un_corpo_solo_per_tutte_le_card(size):
    """Dieci corpi diversi si leggerebbero come dieci cose di importanza diversa
    (e' la lezione della pagina Record giochi)."""
    _, scena = _scena(size)
    celle = scena._celle(size)
    corpi = {scena._font_titolo_card(size).get_height() for _ in celle}
    assert len(corpi) == 1


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_corpo_del_titolo_e_misurato_non_fisso(size):
    """Un corpo fisso non si accorgerebbe di un titolo nuovo piu' lungo. Con un
    titolo lunghissimo il corpo DEVE scendere."""
    _, scena = _scena(size)
    prima = scena._font_titolo_card(size).get_height()
    lungo = elenco.Posto(elenco.GIOCHI[0].classe, "x",
                         "Un titolo molto molto piu' lungo di tutti gli altri", "marmotta")
    originali = elenco.GIOCHI
    elenco.GIOCHI = (lungo,) + originali[1:]
    try:
        assert scena._font_titolo_card(size).get_height() < prima
    finally:
        elenco.GIOCHI = originali


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_corpo_si_misura_su_TUTTI_i_titoli_non_sul_primo(size):
    """Misurarlo sul primo e' il difetto plausibile: il primo gioco resterebbe
    leggibile e sarebbe il SECONDO a sfondare, cioe' proprio il caso che non si
    guarda. Qui il titolo lungo sta in fondo."""
    _, scena = _scena(size)
    prima = scena._font_titolo_card(size).get_height()
    # In FONDO all'elenco, e con una classe vera: i segnaposto non hanno titolo
    # da misurare, quindi non direbbero niente.
    lungo = elenco.Posto(elenco.GIOCHI[0].classe, "x",
                         "Un titolo molto molto piu' lungo di tutti gli altri", "marmotta")
    originali = elenco.GIOCHI
    elenco.GIOCHI = originali[:-1] + (lungo,)
    try:
        assert scena._font_titolo_card(size).get_height() < prima
    finally:
        elenco.GIOCHI = originali


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_titolo_non_scende_mai_sotto_il_corpo_piccolo_dell_app(size):
    """Il pavimento: e' la scritta che dice quale gioco e', e sotto il corpo piu'
    piccolo che l'app usa altrove non la legge piu' nessuno."""
    app, scena = _scena(size)
    assert scena._font_titolo_card(size).get_height() >= app.font_piccolo.get_height()


# --- le orme ------------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_orme_stanno_nel_varco_e_non_sotto_le_card(size):
    """Difetto trovato guardando una resa: sconfinando finivano SOTTO le card,
    che sono disegnate dopo, e se ne vedeva fuori solo una scheggia sul bordo.

    Le posizioni si chiedono alla SCENA (`orme_in_fila`), non si ricalcolano
    qui: rifare la formula nel test collauderebbe la formula, non il disegno.
    """
    _, scena = _stanza(size)
    for pagina in range(pagine()):
        fila = scena._slot(size, pagina)
        assert scena.orme_in_fila(fila)
        posti_rect = [r for r, _, _ in fila]
        for _, rect in scena.orme_in_fila(fila):
            # Dentro un varco, mai sopra a nessuno dei tre posti -- e i posti
            # sono i rettangoli VERI, quindi rifugio e vetta contano ingranditi.
            assert not any(rect.colliderect(c) for c in posti_rect)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_orme_di_un_tratto_non_si_accavallano(size):
    """Due impronte sovrapposte si leggono come una macchia sola. In x si
    toccano per forza (il varco e' stretto): a tenerle staccate e' lo scarto
    verticale, ed e' quello che questo test protegge."""
    _, scena = _stanza(size)
    per_tratto = config.ORME_PER_TRATTO_SCELTA
    for pagina in range(pagine()):
        messe = scena.orme_in_fila(scena._slot(size, pagina))
        for k in range(0, len(messe), per_tratto):
            tratto = [r for _, r in messe[k:k + per_tratto]]
            for i, uno in enumerate(tratto):
                for altro in tratto[i + 1:]:
                    assert not uno.colliderect(altro)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_varco_e_uguale_su_tutte_le_pagine(size):
    """La scenografia cresce verso FUORI: se crescesse verso la card accanto,
    l'arco delle orme si accartoccerebbe sulla pagina del rifugio e su quella
    della vetta, e non su quelle di mezzo."""
    _, scena = _scena(size)
    varchi = set()
    for pagina in range(pagine()):
        fila = [r for r, _, _ in scena._slot(size, pagina)]
        varchi |= {d.left - s.right for s, d in zip(fila, fila[1:])}
    assert len(varchi) == 1


# Cinque proporzioni di finestra, non solo le due canoniche: e' la lezione del
# fumetto del gioco di Silvia -- le proporzioni cambiano quanto e' larga la cella
# e quanto sporge la scenografia, e a occhio se ne guarda una alla volta.
PROPORZIONI = [(1920, 1080), (1280, 720), (1266, 705), (1024, 768), (800, 600)]


@pytest.mark.parametrize("size", PROPORZIONI)
def test_la_scenografia_resta_dentro_lo_schermo(size):
    """Cresce nel margine esterno, dove non c'e' la freccia -- ma il margine ha
    comunque un fondo."""
    schermo = pygame.Rect(0, 0, *size)
    _, scena = _scena(size)
    for pagina in range(pagine()):
        for rect, tipo, _ in scena._slot(size, pagina):
            if tipo != "gioco":
                assert schermo.contains(rect)


@pytest.mark.parametrize("size", PROPORZIONI)
def test_la_scenografia_non_si_fa_tagliare_dal_ritaglio(size):
    """Il difetto vero visto da Riccardo: il rifugio tagliato a sinistra e la
    montagna a destra. Crescono nel margine, e il ritaglio della fascia che
    scorre finiva prima -- non e' il rettangolo a sfondare, e' la forbice a
    chiudersi troppo."""
    _, scena = _scena(size)
    for pagina in range(pagine()):
        scena.pagina = pagina
        banda = scena._fascia_scorrimento(size)
        for rect, tipo, _ in scena._slot(size, pagina):
            if tipo != "gioco":
                assert banda.contains(rect), (size, pagina, tipo)


@pytest.mark.parametrize("size", PROPORZIONI)
def test_il_ritaglio_non_arriva_mai_sotto_una_freccia(size):
    """L'altra meta' del conto: la fascia che scorre non deve passare sotto i
    comandi, se no la pagina in movimento li copre."""
    _, scena = _scena(size)
    for pagina in range(pagine()):
        scena.pagina = pagina
        banda = scena._fascia_scorrimento(size)
        for rect, tipo, _ in scena._voci(size):
            if tipo in ("sx", "dx"):
                assert not banda.colliderect(rect)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_sei_orme_sono_tutte_ritagliate(size):
    _, scena = _scena(size)
    scena._prepara_asset(size)
    assert len(scena._orme) == 6
    for impronta in scena._orme.values():
        assert impronta.get_bounding_rect().width > 0


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_rifugio_e_vetta_sono_ritagliati(size):
    _, scena = _scena(size)
    scena._prepara_asset(size)
    # Le voci "card_*" sono le illustrazioni dedicate di alcune card (aquila
    # dal 30 agosto, salmone dal 31): stesso dizionario, scala diversa (quella
    # della card, non della scenografia) -- vedi test sotto. Si derivano
    # dall'elenco invece di riscriverle, cosi' il test non cade al settimo gioco.
    dedicate = {f"card_{p.card}" for p in elenco.GIOCHI if p.esiste and p.card}
    assert set(scena._disegni) == {"rifugio", "vetta"} | dedicate
    lato = scena._lato_scenografia(size)
    for nome in ("rifugio", "vetta"):
        disegno = scena._disegni[nome]
        assert max(disegno.get_size()) == lato
        assert disegno.get_bounding_rect().width > 0


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_illustrazioni_dedicate_sono_ritagliate_e_scalate_alla_card(size):
    """Le card che dichiarano `CARD_GIOCO` mostrano un'illustrazione dedicata
    (non l'avatar), scalata dentro la card come `avatar.disegna_avatar` fa per
    le altre."""
    _, scena = _scena(size)
    scena._prepara_asset(size)
    dedicate = [p.card for p in elenco.GIOCHI if p.esiste and p.card]
    assert dedicate, "nessuna card dedicata: il test non collauderebbe niente"
    atteso = int(scena._lato_card(size) * config.FRAZIONE_ILLUSTRAZIONE_AVATAR)
    for nome in dedicate:
        disegno = scena._disegni[f"card_{nome}"]
        assert max(disegno.get_size()) == atteso
        assert disegno.get_bounding_rect().width > 0


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_rifugio_e_vetta_sono_piu_grandi_delle_card(size):
    """Non sono tessere da premere: sono l'inizio e la fine del sentiero."""
    _, scena = _scena(size)
    assert scena._lato_scenografia(size) > scena._lato_card(size)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_scenografia_non_esce_dalla_propria_cella(size):
    """Oltre la cella si mangerebbe il varco in cui vanno le orme."""
    larghezza = size[0]
    cella = int(larghezza * config.FASCIA_POSTI_SCELTA) // config.POSTI_PER_PAGINA_SCELTA
    _, scena = _scena(size)
    assert scena._lato_scenografia(size) <= cella


# --- i due fogli della scenografia -------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_scenografia_e_ritagliata_sull_inchiostro(size):
    """Nei due fogli il soggetto non tocca i bordi -- la montagna comincia a un
    decimo dall'alto. Scalando il foglio intero il disegno verrebbe piu' piccolo
    del dovuto e scentrato in basso, e il ritaglio non si vedrebbe: si vedrebbe
    solo un disegno un po' piccolo."""
    _, scena = _stanza(size)
    for disegno in scena._disegni.values():
        assert disegno.get_bounding_rect() == disegno.get_rect()


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_scenografia_non_si_porta_dietro_briciole(size):
    """Sotto la montagna il ricalco lascia una fila di briciole attaccate al
    bordo basso del foglio: senza `ripulisci` si vedrebbero come una riga
    tratteggiata, e allargherebbero il ritaglio sull'inchiostro."""
    _, scena = _stanza(size)
    for disegno in scena._disegni.values():
        assert len(pygame.mask.from_surface(disegno, 8).connected_components()) == 1


def test_la_scenografia_non_posa_su_nessun_pannello():
    """Rifugio e vetta stanno sul fondo NUDO (richiesta di Riccardo): il pannello
    chiaro dice "questa e' una tessera", e loro non lo sono."""
    size = (1920, 1080)
    app, scena = _scena(size)
    scena.disegna(app.schermo)
    rect = [r for r, tipo, _ in scena._slot(size, 0) if tipo == "rifugio"][0]
    # Fascia alta del rettangolo: il disegno e' piu' basso che largo, quindi li'
    # non c'e' inchiostro e si deve vedere il fondo della palette. NON l'angolo:
    # un pannello con gli angoli arrotondati li' lascerebbe passare il fondo lo
    # stesso, e il test non si accorgerebbe di niente.
    for frazione in (0.25, 0.5, 0.75):
        x = rect.left + int(rect.width * frazione)
        assert app.schermo.get_at((x, rect.top + 3))[:3] == tema.COLORE_SFONDO


def test_ogni_campitura_dichiarata_ha_un_ruolo():
    """Una campitura senza ruolo non fa cadere niente: tiene il colore del
    ricalco, e nella monocromatica diventa una macchia colorata in una schermata
    che di colori non ne ha. Si parte dai `fill` DICHIARATI nel file."""
    import re

    from ui import scena_scelta_gioco as mod

    for nome, file in mod._FOGLI_SCENOGRAFIA.items():
        testo = (config.CARTELLA_GRAFICA / file).read_text(encoding="utf-8")
        dichiarati = {m.group(1).lower()
                      for m in re.finditer(r"fill:(#[0-9a-fA-F]{6})", testo)}
        ruoli = mod._RUOLI_SCENOGRAFIA[nome]
        assert dichiarati - set(ruoli) == set(), (file, dichiarati - set(ruoli))
        assert set(ruoli) - dichiarati == set(), (file, set(ruoli) - dichiarati)


def test_ogni_ruolo_della_scenografia_esiste_nella_palette():
    from ui import scena_scelta_gioco as mod

    P = tema.palette_illustrazione()
    for ruoli in mod._RUOLI_SCENOGRAFIA.values():
        for ruolo in ruoli.values():
            assert ruolo in P


def test_la_bandiera_ha_sette_strisce_di_sette_colori_diversi():
    """Un arcobaleno con due strisce uguali non e' piu' un arcobaleno: e' l'unico
    disegno del progetto dove il vincolo "un esadecimale per ruolo" morde."""
    from ui import scena_scelta_gioco as mod

    strisce = ["viola", "blu", "azzurro", "verde", "giallo", "arancio", "accento"]
    usati = list(mod._RUOLI_MONTAGNA.values())
    assert all(s in usati for s in strisce)
    P = tema.PALETTE_ILLUSTRAZIONE
    assert len({P[s] for s in strisce}) == len(strisce)


@pytest.mark.parametrize("size", [(1280, 720)])
def test_in_monocromatica_la_scenografia_sta_sulla_scala_del_primario(size):
    """Contorno e campitura sfumano l'uno nell'altra e le vie di mezzo sono
    legittime: si riconosce cosi' una tinta sfuggita, non contandole."""
    tema.applica_palette("giallo_nero")
    try:
        _, scena = _scena(size)
        scena._prepara_asset(size)
        primario, sfondo = tema.COLORE_PRIMARIO, tema.COLORE_SFONDO
        for disegno in scena._disegni.values():
            for x in range(0, disegno.get_width(), 11):
                for y in range(0, disegno.get_height(), 11):
                    r, g, b, alfa = disegno.get_at((x, y))
                    if alfa < 200:
                        continue
                    for canale, (p, s) in enumerate(zip(primario, sfondo)):
                        v = (r, g, b)[canale]
                        assert min(p, s) - 12 <= v <= max(p, s) + 12
    finally:
        tema.applica_palette("bianco_nero")


def test_le_orme_non_seguono_i_colori_delle_illustrazioni():
    """Posano sul fondo NUDO: coi ruoli-illustrazione il contorno sparirebbe nel
    fondo in monocromatica e i grigi scenderebbero sotto il 7:1 sul bianco."""
    from ui import scena_scelta_gioco as mod

    assert set(mod._RUOLI_ORME.values()) == {"linea"}
    assert tema.palette_orme() == {"linea": tema.COLORE_PRIMARIO}


# --- disegno ------------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_si_disegna_in_tutte_le_palette_e_su_tutte_le_pagine(size):
    for pid in tema.PALETTE_IDS:
        tema.applica_palette(pid)
        app, scena = _scena(size)
        for pagina in range(pagine()):
            scena.pagina = pagina
            scena._porta_il_focus(+1)
            scena.disegna(app.schermo)
    tema.applica_palette("bianco_nero")


def test_il_ritaglio_del_disegno_viene_sempre_rimesso_a_posto():
    """Se restasse impostato, la scena dopo si disegnerebbe solo dentro la fascia."""
    app, scena = _scena()
    app.schermo.set_clip(None)
    scena.disegna(app.schermo)
    assert app.schermo.get_clip() == app.schermo.get_rect()
