"""Test delle tre geometrie di tastiera e della schermata che le sceglie.

Nasce da una segnalazione dell'educatrice: la tastiera del suo portatile non e'
quella che l'app disegnava. Fotografandone nove vere (25 agosto 2026) sono venute
fuori TRE geometrie, che differiscono in due punti soli -- la forma dell'Invio e
la posizione del tasto `<>` -- e adesso si scelgono in Impostazioni.

Le cose che si romperebbero IN SILENZIO, e che quindi si verificano qui:

  - una geometria che PERDE un carattere: la lezione che lo insegna resterebbe
    senza tasto da accendere, e il difetto salterebbe fuori solo quando un
    bambino ci arriva;
  - una fila che non torna: un tasto largo mezza unita' di troppo non fa cadere
    niente, disegna solo una tastiera storta;
  - le LETTERE che si spostano fra una geometria e l'altra: e' l'invariante da
    cui dipende il fatto che ui/mani.py non abbia avuto bisogno di una riga,
    perche' le nocche si ancorano alla fila di riposo;
  - una CACHE che non tiene conto della geometria: si continuerebbe a disegnare
    la tastiera vecchia dentro un rettangolo identico. E' la trappola gia'
    sanata due volte su `grafica.foglio`;
  - uno SLUG chiesto e mai generato, il difetto che aveva gia' lasciato muta la
    palette monocromatica.
"""
import os
import re

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import dita, impostazioni, lezioni as _lezioni
from core import tastiera as _tastiera
from ui import grafica, tema, widget_tastiera
from ui.scena_impostazioni import (
    _FOGLIO_TASTIERA,
    _RITAGLI_TASTIERA,
    _RUOLI_TASTIERA,
)
from ui.scena_tastiere import ScenaTastiere

RISOLUZIONI = [(1920, 1080), (1280, 720)]
IDS = list(config.TASTIERE_IDS)


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    tema.applica_palette("bianco_nero")
    pygame.quit()
    tema.svuota_cache_font()  # vedi la nota in archivio/test_scena_crediti.py


@pytest.fixture(autouse=True)
def _geometria_di_partenza():
    """Ogni test parte dall'ISO: la geometria e' uno stato GLOBALE."""
    _tastiera.applica_tastiera(impostazioni.TASTIERA_DEFAULT)
    yield
    _tastiera.applica_tastiera(impostazioni.TASTIERA_DEFAULT)


class SuoniFinti:
    def __init__(self):
        self.annunci: list[tuple[str, ...]] = []
        self.eventi: list[str] = []

    def riproduci(self, evento, **kw):
        self.eventi.append(evento)

    def annuncia(self, *slug, **kw):
        self.annunci.append(tuple(slug))


class AppFinta:
    def __init__(self, tastiera=impostazioni.TASTIERA_DEFAULT, altezza=1080):
        self.suoni = SuoniFinti()
        self.impostazioni = impostazioni.Impostazioni(tastiera=tastiera)
        # I corpi si ricavano dall'altezza con le frazioni VERE di config: un
        # corpo fisso a tutte e due le risoluzioni farebbe misurare al test un
        # font che l'app non usa mai, ed e' il modo di collaudare il nulla.
        self.font_titolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_PICCOLO))
        self.scelte: list[str] = []
        self.pop_fatti = 0

    def imposta_tastiera(self, nome):
        self.scelte.append(nome)
        _tastiera.applica_tastiera(nome)
        self.impostazioni.tastiera = _tastiera.TASTIERA_CORRENTE

    def pop(self):
        self.pop_fatti += 1


def _tasti(id_tastiera: str):
    return _tastiera.carica(config.TASTIERE_DISPONIBILI[id_tastiera]["file"])


# --- i dati: le tre geometrie -------------------------------------------------
def test_esistono_tutte_e_tre_le_geometrie():
    for id_tastiera in IDS:
        percorso = config.TASTIERE_DISPONIBILI[id_tastiera]["file"]
        assert percorso.exists(), f"manca {percorso.name}: rilanciare genera_tastiere.py"
        assert _tasti(id_tastiera).tasti


@pytest.mark.parametrize("id_tastiera", IDS)
def test_ogni_fila_riempie_esattamente_il_blocco(id_tastiera):
    """Nessun buco, nessuna sovrapposizione, e la fila finisce dove deve.

    E' il collaudo che una tastiera storta non lo e': un mezzo tasto di troppo
    non fa cadere niente, si vedrebbe solo guardando una resa.
    """
    t = _tasti(id_tastiera)
    righe: dict[int, list] = {}
    for tasto in t.tasti:
        righe.setdefault(tasto.riga, []).append(tasto)
    assert len(righe) == 5, f"{id_tastiera}: {len(righe)} file invece di 5"
    for riga, fila in sorted(righe.items()):
        cursore = 0.0
        for tasto in sorted(fila, key=lambda k: k.x):
            assert tasto.x == pytest.approx(cursore), (
                f"{id_tastiera} riga {riga}: '{tasto.codice}' a {tasto.x}u "
                f"invece che a {cursore}u"
            )
            cursore += tasto.larghezza
        assert cursore == pytest.approx(t.larghezza_u), (
            f"{id_tastiera} riga {riga}: lunga {cursore}u invece di {t.larghezza_u}u"
        )


@pytest.mark.parametrize("id_tastiera", IDS[1:])
def test_nessuna_geometria_perde_un_carattere(id_tastiera):
    """Se una geometria perdesse un carattere, la lezione che lo insegna
    resterebbe senza tasto da accendere e senza dito da muovere.

    E' l'invariante che permette a dati/lezioni.json, alle 756 frasi e alle clip
    vocali di non sapere niente delle tastiere.
    """
    iso = set(_tasti("iso").per_carattere)
    altra = set(_tasti(id_tastiera).per_carattere)
    assert altra == iso, f"differenze: {sorted(iso ^ altra)}"


def test_ogni_carattere_delle_lezioni_ha_un_tasto_su_tutte_e_tre():
    """Il pool viene da dati/lezioni.json e non da una lista scritta qui, cosi'
    un tasto insegnato domani entra da solo nel controllo."""
    pool = {
        c
        for lez in _lezioni.carica_lezioni().tutte()
        for voce in lez.nuovi
        for c in voce
        if voce not in _lezioni.VOCI_SPECIALI
    }
    assert len(pool) > 30, "il pool sembra vuoto: controllare carica_lezioni"
    for id_tastiera in IDS:
        t = _tasti(id_tastiera)
        mancanti = sorted(c for c in pool if t.cerca(c) == (None, None))
        assert mancanti == [], f"{id_tastiera} non sa scrivere {mancanti}"


@pytest.mark.parametrize("id_tastiera", IDS[1:])
def test_le_lettere_stanno_allo_stesso_posto_su_tutte_e_tre(id_tastiera):
    """L'invariante da cui dipende il fatto che le MANI non siano state toccate.

    Sull'ISO il Maiusc sinistro corto piu' il tasto `<>` misurano esattamente
    quanto il Maiusc lungo dell'ANSI, quindi la Z non si sposta; e la fila dei
    numeri e quella del QWERTY non cambiano affatto. ui/mani.py ancora le nocche
    ai tasti di riposo, che sono tutti qui dentro.
    """
    iso = {t.codice: (t.riga, t.x, t.larghezza) for t in _tasti("iso").tasti}
    altra = {t.codice: (t.riga, t.x, t.larghezza) for t in _tasti(id_tastiera).tasti}
    lettere = [c for c in iso if c.startswith("lett_")]
    assert len(lettere) == 26
    for codice in lettere:
        assert altra[codice] == iso[codice], f"{codice} si e' spostato in {id_tastiera}"


@pytest.mark.parametrize("id_tastiera", IDS)
def test_la_fila_di_riposo_esiste_su_tutte_e_tre(id_tastiera):
    """Se un tasto di riposo sparisse, ui/mani.py alzerebbe un KeyError davanti
    al bambino: le nocche si ancorano proprio a quelli."""
    t = _tasti(id_tastiera)
    for id_dito, codice in dita.TASTO_RIPOSO.items():
        assert t.tasto(codice) is not None, f"{id_tastiera}: manca {codice} ({id_dito})"


# --- l'INVIO, che e' l'unico tasto a cambiare forma ---------------------------
def test_l_invio_iso_e_a_L_e_gli_altri_no():
    assert len(_tasti("iso").codici_invio) == 2, "l'ISO ha l'INVIO a L: due tasti"
    for id_tastiera in IDS[1:]:
        assert len(_tasti(id_tastiera).codici_invio) == 1


@pytest.mark.parametrize("id_tastiera", IDS)
def test_ogni_pezzo_dell_invio_e_un_tasto_vero(id_tastiera):
    """Un codice sbagliato nel blocco "invio" non fa cadere niente: semplicemente
    quel pezzo non si accende, e l'INVIO resta mezzo spento."""
    t = _tasti(id_tastiera)
    assert t.codice_invio == t.codici_invio[0]
    for codice in t.codici_invio:
        assert t.tasto(codice) is not None, f"{id_tastiera}: '{codice}' non esiste"


@pytest.mark.parametrize("id_tastiera", IDS)
def test_l_invio_lo_sa_anche_il_percorso(id_tastiera):
    """core/lezioni.py traduce la voce "invio" di `nuovi` nel codice del tasto da
    accendere. Prima era congelato in un dizionario letto all'import, che con tre
    geometrie sarebbe rimasto quello della tastiera caricata per prima.
    """
    _tastiera.applica_tastiera(id_tastiera)
    assert _lezioni.tasto_di("invio") == _tasti(id_tastiera).codice_invio


# --- il tasto `<>`, l'altro punto in cui le tre divergono ---------------------
def test_il_minore_cambia_posto_e_dito_solo_sull_ansi():
    """Sull'ANSI il `<>` e' traslocato in fondo alla riga bassa, e li' non esiste
    nessuna diteggiatura convenzionale: si assegna al pollice destro, che e' il
    dito che gli sta accanto (decisione di Riccardo, 25 agosto 2026).
    """
    for id_tastiera in ("iso", "mista"):
        minore = _tasti(id_tastiera).tasto("minore")
        assert minore.riga == 3 and minore.dito == "mignolo_sx", id_tastiera
    minore = _tasti("ansi_it").tasto("minore")
    assert minore.riga == 4, "sull'ANSI il < > sta nella riga bassa"
    assert minore.dito == "pollice_dx"


def test_il_pollice_non_arriva_al_minore_dell_ansi_e_va_bene():
    """Il pollice e' corto e tozzo e ANGOLO_MAX_POLLICE lo ferma prima: resta a
    riposo e si accende il solo tasto, esattamente come fa gia' oggi con ALT GR.
    Il collegamento resta doppio (tasto acceso + il tasto e' l'unico bersaglio).
    """
    _tastiera.applica_tastiera("ansi_it")
    assert dita.dita_per("<") == {"pollice_dx": "minore"}


@pytest.mark.parametrize("id_tastiera", IDS)
def test_i_pollici_riposano_su_un_terzo_e_due_terzi_della_barra(id_tastiera):
    """Erano due ascisse assolute (5.625 e 8.125), valide solo finche' la barra
    stava a x=3.75 larga 6.25. Espresse in frazione seguono qualunque barra.
    """
    t = _tasti(id_tastiera)
    assert t.tasto("spazio") is not None
    assert dita.frazione_riposo("pollice_sx") == pytest.approx(0.30)
    assert dita.frazione_riposo("pollice_dx") == pytest.approx(0.70)
    assert dita.frazione_riposo("indice_sx") == 0.5


# --- selezione e persistenza --------------------------------------------------
def test_una_geometria_ignota_ripiega_sull_iso():
    _tastiera.applica_tastiera("tastiera-che-non-esiste")
    assert _tastiera.TASTIERA_CORRENTE == "iso"
    assert impostazioni._tastiera_valida("boh") == impostazioni.TASTIERA_DEFAULT
    assert impostazioni._tastiera_valida(None) == impostazioni.TASTIERA_DEFAULT


def test_un_file_vecchio_senza_la_chiave_resta_sull_iso():
    """Nessun bump di VERSIONE_SCHEMA: nel file gia' sul disco dell'educatrice la
    chiave manca e prende il default, come fece record_giochi. Nessun progresso
    azzerato, e quell'installazione resta sulla geometria che vedeva prima.
    """
    vecchio = {"versione_schema": 1, "palette": "bianco_nero", "font": "arial"}
    assert impostazioni.Impostazioni.da_dict(vecchio).tastiera == "iso"


def test_la_scelta_si_salva_e_si_rilegge(tmp_path):
    i = impostazioni.Impostazioni(tastiera="ansi_it")
    impostazioni.salva(i, cartella=tmp_path)
    assert impostazioni.carica(cartella=tmp_path).tastiera == "ansi_it"


def test_invio_salva_ed_esce():
    app = AppFinta()
    scena = ScenaTastiere(app)
    scena.selezione = IDS.index("ansi_it")
    scena.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    assert app.scelte == ["ansi_it"]
    assert app.pop_fatti == 1


def test_spostare_il_focus_non_cambia_la_geometria():
    """La schermata e' di solo testo, quindi non c'e' anteprima dal vivo: e'
    l'unica differenza voluta rispetto a Colori e Carattere. Applicare al
    passaggio del focus e poi annullare con Esc lascerebbe l'app diversa da
    quello che c'e' scritto sul disco.
    """
    app = AppFinta()
    scena = ScenaTastiere(app)
    for _ in range(3):
        scena.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
    assert app.scelte == []
    assert _tastiera.TASTIERA_CORRENTE == "iso"


def test_la_scena_parte_dalla_geometria_salvata():
    assert ScenaTastiere(AppFinta("mista")).selezione == IDS.index("mista")


def test_ogni_riga_annuncia_la_propria_clip():
    app = AppFinta()
    scena = ScenaTastiere(app)
    for i in range(len(IDS)):
        scena.selezione = i
        assert scena._etichetta_vocale(i) == config.TASTIERE_DISPONIBILI[IDS[i]]["voce"]


def test_ogni_geometria_ha_la_sua_clip_nel_manifesto():
    """Uno slug chiesto e mai generato lascia la riga muta, ed e' il difetto che
    aveva gia' colpito la palette monocromatica."""
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    slug = {riga.split(";")[0] for riga in manifesto.splitlines() if riga}
    mancanti = [d["voce"] for d in config.TASTIERE_DISPONIBILI.values() if d["voce"] not in slug]
    assert mancanti == []


# --- le cache -----------------------------------------------------------------
def test_la_disposizione_non_riusa_la_geometria_vecchia():
    """La trappola gia' sanata due volte su `grafica.foglio`: stessa chiave,
    pezzo diverso. Qui il rettangolo e' identico e cambia solo la geometria,
    quindi senza la geometria nella chiave si continuerebbe a disegnare l'ISO.
    """
    virtuale = widget_tastiera.TastieraVirtuale()
    rect = pygame.Rect(0, 0, 1200, 400)
    _tastiera.applica_tastiera("iso")
    prima = dict(virtuale.disposizione(rect))
    _tastiera.applica_tastiera("ansi_it")
    dopo = dict(virtuale.disposizione(rect))
    assert "invio_alto" in prima and "invio_alto" not in dopo
    assert prima["maiusc_sx"].width < dopo["maiusc_sx"].width


def test_il_widget_rilegge_la_geometria_e_non_se_la_tiene():
    """Un'istanza creata prima del cambio deve seguirlo: le scene con la
    tastiera si raggiungono solo dalla home, ma non e' una cosa su cui valga la
    pena appoggiarsi.
    """
    virtuale = widget_tastiera.TastieraVirtuale()
    assert len(virtuale.tastiera.tasti) == 63
    _tastiera.applica_tastiera("ansi_it")
    assert len(virtuale.tastiera.tasti) == 61


# --- la tastiera disegnata (assets/grafica/tastiera.svg) ----------------------
def _fill_dichiarati() -> set[str]:
    testo = (config.CARTELLA_GRAFICA / "tastiera.svg").read_text(encoding="utf-8")
    return {m.lower() for m in re.findall(r"fill:(#[0-9a-fA-F]{6})", testo)}


def test_nessuna_campitura_della_tastiera_resta_fuori_dai_ruoli():
    """Una campitura senza ruolo tiene il colore del ricalco, e nella
    monocromatica diventa una macchia colorata in una schermata che di colori non
    ne ha. Si guardano i `fill` DICHIARATI NEL FILE, non i pixel del raster.
    """
    assert _fill_dichiarati() == set(_RUOLI_TASTIERA), (
        f"nel file: {sorted(_fill_dichiarati())}, mappati: {sorted(_RUOLI_TASTIERA)}"
    )


def test_ogni_ruolo_della_tastiera_esiste_nella_palette_delle_illustrazioni():
    for ruolo in set(_RUOLI_TASTIERA.values()):
        assert ruolo in tema.PALETTE_ILLUSTRAZIONE


def _tastiera_grezza() -> pygame.Surface:
    """Il pezzo ricolorato com'esce dal ricalco, PRIMA di scalarlo: `smoothscale`
    ci mescola sopra pixel di frangia che non c'entrano con la mappa dei ruoli."""
    return grafica.foglio(
        "tastiera.svg", _RUOLI_TASTIERA, tema.palette_illustrazione(),
        _RITAGLI_TASTIERA, _FOGLIO_TASTIERA,
        chiave_palette=tema.chiave_illustrazione(),
    )["tastiera"]


def test_i_tre_grigi_restano_distinti_nelle_palette_a_colori():
    """Il disegno e' in prospettiva: senza lo scarto fra il piano del corpo, la
    faccia del tasto e il suo fianco la tastiera diventa una macchia sola."""
    P = tema.PALETTE_ILLUSTRAZIONE
    grigi = [P["tastiera_corpo"], P["tastiera_tasto"], P["tastiera_tasto_scuro"]]
    for a, b in zip(grigi, grigi[1:]):
        assert sum(abs(a[i] - b[i]) for i in range(3)) > 60, (a, b)


def test_in_monocromatica_la_tastiera_perde_ogni_colore():
    """Come per la ruota: nella palette per chi il colore non lo distingue, il
    colore non deve portare informazione. Ogni pixel dev'essere una MISCELA fra
    primario e sfondo -- le campiture sfumano l'una nell'altra e le vie di mezzo
    sono legittime, un residuo di ricalco no.
    """
    tema.applica_palette("giallo_nero")
    try:
        img = _tastiera_grezza()
        pri, sfo = tema.COLORE_PRIMARIO, tema.COLORE_SFONDO
        canale = max(range(3), key=lambda i: abs(pri[i] - sfo[i]))
        campo = pri[canale] - sfo[canale]
        fuori = []
        for x in range(0, img.get_width(), 3):
            for y in range(0, img.get_height(), 3):
                pixel = img.get_at((x, y))
                if pixel[3] < 200:
                    continue
                t = (pixel[canale] - sfo[canale]) / campo
                atteso = [sfo[i] + t * (pri[i] - sfo[i]) for i in range(3)]
                if max(abs(pixel[i] - atteso[i]) for i in range(3)) > 12:
                    fuori.append(((x, y), tuple(pixel[:3])))
        assert fuori == [], f"tinte sfuggite alla monocromatica: {fuori[:6]}"
    finally:
        tema.applica_palette("bianco_nero")


def test_in_monocromatica_i_tasti_restano_separati():
    """Il rischio vero della monocromatica su questo soggetto: `tratto` va sul
    colore di SFONDO, quindi se il contorno non tracciasse ogni tasto la tastiera
    diventerebbe un rettangolo pieno -- com'e' successo alla ruota, che senza
    linee divisorie diventa un disco col morso.

    Si contano le macchie di sfondo dentro il disegno: sono i solchi fra un tasto
    e l'altro, e devono essere tante quanti i tasti, non zero.
    """
    tema.applica_palette("giallo_nero")
    try:
        img = _tastiera_grezza()
        solchi = pygame.mask.from_threshold(img, tema.COLORE_SFONDO, (24, 24, 24, 255))
        assert len(solchi.get_bounding_rects()) > 20, "i tasti si sono fusi in una macchia"
    finally:
        tema.applica_palette("bianco_nero")


# --- il layout della schermata ------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_righe_non_si_toccano_e_stanno_nello_schermo(size):
    zone = ScenaTastiere(AppFinta(altezza=size[1]))._zone(size)
    assert len(zone) == len(IDS)
    for rect, _ in zone:
        assert rect.top > 0 and rect.bottom < size[1]
        assert rect.left > 0 and rect.right < size[0]
    for (a, _), (b, _) in zip(zone, zone[1:]):
        assert a.bottom < b.top, "due righe si sovrappongono"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_recapito_sta_sotto_le_righe_e_dentro_lo_schermo(size):
    """E' l'unica cosa sotto le righe, e non deve ne' finirci sopra ne' uscire
    dal fondo. Il tetto resta 0.94 anche ora che la riga di aiuto e' stata tolta:
    e' il margine di sicurezza in fondo allo schermo, lo stesso che rispettano
    tutte le altre schermate.

    L'impaginazione la chiede alla SCENA invece di rifarla: un test che
    rifa' il conto per conto suo collauda `widget.avvolgi`, non la schermata.
    """
    app = AppFinta(altezza=size[1])
    scena = ScenaTastiere(app)
    ultima = scena._zone(size)[-1][0]
    righe, y, passo = scena._impagina_recapito(size)
    mezza = app.font_piccolo.get_height() // 2
    assert y - mezza > ultima.bottom, "il recapito finisce sopra l'ultima riga"
    # +1 riga: sotto il paragrafo c'e' ancora l'indirizzo, su una riga sua.
    fondo = y + (len(righe) + 1) * passo + mezza
    assert fondo < int(size[1] * 0.94) - mezza, "il recapito esce dal fondo"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_nome_piu_lungo_sta_dentro_la_sua_riga(size):
    """Il nome dell'ANSI e' lungo il doppio di quello di un font: con un corpo
    fisso uscirebbe dai bordi del pulsante a 1280x720.

    Si chiede alla SCENA il font che userebbe davvero: misurarlo qui con una
    propria chiamata a `font_nel_riquadro` collauderebbe quella funzione, non il
    fatto che la schermata la usi.
    """
    scena = ScenaTastiere(AppFinta(altezza=size[1]))
    for rect, i in scena._zone(size):
        nome = config.TASTIERE_DISPONIBILI[IDS[i]]["nome"]
        interno = scena._riquadro_nome(rect)
        larghezza, altezza = scena._font_riga(rect, nome).size(nome)
        assert larghezza <= interno.width, f"{nome} sfora di {larghezza - interno.width}px"
        assert altezza <= interno.height


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_schermata_si_disegna(size):
    superficie = pygame.Surface(size)
    ScenaTastiere(AppFinta(altezza=size[1])).disegna(superficie)


def test_il_recapito_non_e_una_voce_selezionabile():
    """E' SOLO UNA SCRITTA (decisione di Riccardo): non prende il focus e non
    viene mai letta a voce, come il sottotitolo della home."""
    scena = ScenaTastiere(AppFinta())
    assert len(scena.ids) == len(IDS)
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    testi = {riga.split(";", 1)[1] for riga in manifesto.splitlines() if ";" in riga}
    assert config.TESTO_ALTRE_TASTIERE not in testi
    assert not any(config.INDIRIZZO_SITO in t and "tastiere" in t.lower() for t in testi)


# --- l'INVIO a L disegnato come UN tasto solo --------------------------------
def _disegna_tastiera(id_tastiera: str, size=(1920, 1080)) -> pygame.Surface:
    _tastiera.applica_tastiera(id_tastiera)
    superficie = pygame.Surface(size)
    superficie.fill(tema.COLORE_SFONDO)
    rect = pygame.Rect(int(size[0] * 0.04), int(size[1] * 0.42),
                       int(size[0] * 0.92), int(size[1] * 0.50))
    widget_tastiera.TastieraVirtuale().disegna(
        superficie, rect, tema.crea_font(int(size[1] * 0.05)))
    return superficie


def test_l_invio_iso_si_disegna_come_un_tasto_solo():
    """Nei dati l'INVIO ISO e' a L, cioe' DUE tasti -- e ci deve restare, servono
    a sapere dove il mignolo arriva e quale meta' accendere. Ma a schermo e' UN
    tasto: disegnandone i due rettangoli si vedeva in mezzo il gap che separa
    ogni tasto dal vicino, e la tastiera mostrava due INVIO uno sopra l'altro.

    Si contano i tratti di CONTORNO lungo una colonna che attraversa tutte e due
    le meta'. Un tasto solo ne ha due, sopra e sotto; due tasti staccati quattro,
    perche' in mezzo si vedono il fondo dell'uno e il cielo dell'altro. Non si
    puo' invece cercare l'assenza di sfondo: dentro un tasto NON acceso lo sfondo
    ci deve essere, il tasto e' solo contornato.
    """
    superficie = _disegna_tastiera("iso")
    posti = widget_tastiera.TastieraVirtuale().rettangoli(
        pygame.Rect(int(1920 * 0.04), int(1080 * 0.42), int(1920 * 0.92), int(1080 * 0.50)))
    alto, basso = sorted((posti["invio_alto"], posti["invio_basso"]), key=lambda r: r.top)
    # Una colonna dentro la gamba BASSA, che e' la piu' stretta, e lontana dalla
    # scritta INVIO che altrimenti verrebbe contata come contorno.
    x = basso.left + basso.width // 6
    fondo = tuple(tema.COLORE_SFONDO)
    tratti, dentro = 0, False
    for y in range(alto.top - 4, basso.bottom + 4):
        e_linea = tuple(superficie.get_at((x, y)))[:3] != fondo
        if e_linea and not dentro:
            tratti += 1
        dentro = e_linea
    assert tratti == 2, f"l'INVIO e' tagliato in due: {tratti} tratti di contorno"


def test_l_invio_iso_ha_il_rientro_che_fa_la_L():
    """La gamba bassa e' rientrata a sinistra (1.25u contro 1.5u): e' quel
    rientro a fare la L, e se sparisse verrebbe un rettangolo alto due file --
    che e' una tastiera che non esiste."""
    _tastiera.applica_tastiera("iso")
    posti = widget_tastiera.TastieraVirtuale().rettangoli(pygame.Rect(0, 0, 1500, 500))
    alto, basso = sorted((posti["invio_alto"], posti["invio_basso"]), key=lambda r: r.top)
    assert basso.left > alto.left, "senza rientro non e' una L"
    assert basso.right == alto.right, "le due meta' finiscono sullo stesso bordo"


def test_l_invio_si_scrive_una_volta_sola():
    """Scriverlo in tutte e due le meta' era l'altra meta' del difetto."""
    _tastiera.applica_tastiera("iso")
    tastiera = _tastiera.carica()
    etichette = [tastiera.tasto(c).etichetta for c in tastiera.codici_invio]
    assert etichette == ["INVIO", "INVIO"], "i dati portano l'etichetta su tutte e due"
    # ...ma il disegno la stampa una volta: sta nella gamba bassa, e la gamba
    # alta resta vuota. Si misura l'inchiostro dentro le due meta'.
    superficie = _disegna_tastiera("iso")
    posti = widget_tastiera.TastieraVirtuale().rettangoli(
        pygame.Rect(int(1920 * 0.04), int(1080 * 0.42), int(1920 * 0.92), int(1080 * 0.50)))
    alto, basso = sorted((posti["invio_alto"], posti["invio_basso"]), key=lambda r: r.top)

    def inchiostro(r):
        dentro = r.inflate(-int(r.width * 0.30), -int(r.height * 0.40))
        return sum(tuple(superficie.get_at((x, y)))[:3] != tuple(tema.COLORE_SFONDO)
                   for x in range(dentro.left, dentro.right)
                   for y in range(dentro.top, dentro.bottom))

    assert inchiostro(basso) > 0, "la gamba bassa non porta la scritta"
    assert inchiostro(alto) == 0, "la scritta INVIO compare due volte"


def test_le_altre_due_geometrie_hanno_un_invio_rettangolare():
    """Un tasto solo nei dati, quindi niente poligono: se il codice provasse a
    comporlo lo stesso si romperebbe qui."""
    for id_tastiera in ("mista", "ansi_it"):
        _disegna_tastiera(id_tastiera)
        assert len(_tasti(id_tastiera).codici_invio) == 1
