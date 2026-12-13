"""Test del font selezionabile e dell'hub Impostazioni (Fase 3).

Nasce da una segnalazione dell'educatrice: Atkinson Hyperlegible non le va bene
su alcune lettere in italiano, e lo standard che usa a scuola e' Arial. Il font
e' diventato una sua scelta, con Liberation Sans (metricamente identico ad Arial,
e OFL, quindi imbarcabile nell'exe) come default.

Le cose che si romperebbero in silenzio, e che quindi si verificano qui:

  - una CACHE che non tiene conto del font: il cambio non si vedrebbe, oppure --
    peggio -- un corpo misurato su un font verrebbe riusato con l'altro e il
    testo sfonderebbe il proprio riquadro;
  - un font senza un GLIFO: pygame disegna un rettangolo vuoto e nessuno se ne
    accorge finche' un bambino non arriva alla lezione che usa quel carattere;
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
from core import impostazioni
from core.lezioni import carica_lezioni
from ui import grafica, tema, widget, widget_tastiera
from ui.scena_font import ScenaFont
from ui.scena_impostazioni import (
    _FOGLIO_COLORI,
    _RITAGLI_COLORI,
    _RUOLI_COLORI,
    _VOCI,
    ScenaImpostazioni,
)

RISOLUZIONI = [(1920, 1080), (1280, 720)]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    tema.applica_palette("bianco_nero")
    yield
    tema.applica_font(impostazioni.FONT_DEFAULT)
    pygame.quit()
    tema.svuota_cache_font()  # vedi la nota in archivio/test_scena_crediti.py


@pytest.fixture(autouse=True)
def _font_di_partenza():
    """Ogni test parte dal default: l'anteprima e' uno stato GLOBALE."""
    tema.applica_font(impostazioni.FONT_DEFAULT)
    yield
    tema.applica_font(impostazioni.FONT_DEFAULT)


class SuoniFinti:
    def __init__(self):
        self.annunci: list[tuple[str, ...]] = []
        self.eventi: list[str] = []

    def annuncia(self, *slugs: str, **kw) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str, **kw) -> None:
        self.eventi.append(evento)


class AppFinta:
    """Solo cio' che le due scene toccano davvero."""

    def __init__(self, size=(1280, 720)):
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(size)
        self.altezza = size[1]
        self.impostazioni = impostazioni.Impostazioni()
        self.salvataggi: list[str] = []
        self.uscite = 0
        self._prepara_font()

    def _prepara_font(self) -> None:
        h = self.altezza
        self.font_titolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_PICCOLO))

    def anteprima_font(self, nome: str) -> None:
        tema.applica_font(nome)
        self._prepara_font()

    def imposta_font(self, nome: str) -> None:
        self.anteprima_font(nome)
        self.impostazioni.font = tema.FONT_CORRENTE
        self.salvataggi.append(self.impostazioni.font)

    def imposta_voce(self, attiva: bool) -> None:
        self.suoni.voce_attiva = attiva
        self.impostazioni.voce_attiva = attiva
        self.salvataggi.append(f"voce={attiva}")

    def push(self, scena) -> None:
        self.spinta = scena

    def pop(self) -> None:
        self.uscite += 1


# --- i tre font ---------------------------------------------------------------
def test_ogni_font_dichiarato_ha_il_suo_file():
    mancanti = [i for i, d in config.FONT_DISPONIBILI.items() if not d["file"].is_file()]
    assert mancanti == [], f"font senza file: {mancanti}"


def test_ogni_font_ha_la_sua_licenza_accanto_e_nei_componenti_di_terzi():
    """Le licenze di tutti e tre chiedono che l'avviso viaggi col carattere
    (OFL, Bitstream Vera) o che l'autore sia citato (CC BY 4.0, Luciole). Un
    carattere aggiunto senza la sua licenza non fa cadere niente: si scopre solo
    quando il programma e' gia' stato distribuito. Si controlla che il file
    stia accanto al carattere, nella stessa cartella che entra nell'exe, e che
    THIRD_PARTY_NOTICES.md citi sia il carattere sia il file."""
    avvisi = (config.RADICE / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    for id_font, dati in config.FONT_DISPONIBILI.items():
        licenza = dati["licenza"]
        assert licenza.is_file(), f"{id_font}: manca {licenza.name}"
        assert licenza.parent == dati["file"].parent, id_font
        nome = dati["nome"].split(" (")[0]          # "Liberation Sans (Arial)"
        assert f"**{nome}**" in avvisi, f"{nome} non e' in THIRD_PARTY_NOTICES.md"
        assert licenza.name in avvisi, f"{licenza.name} non e' in THIRD_PARTY_NOTICES.md"


def test_nella_cartella_dei_font_non_resta_niente_di_scollegato():
    """Togliendo un carattere (Atkinson, 24 ottobre 2026) restano facilmente il
    suo file Regular, che nessuno usava, o la sua licenza: entrano nell'exe e
    non servono a niente. Ogni file della cartella deve appartenere a un
    carattere dell'elenco."""
    usati = {d[k].name for d in config.FONT_DISPONIBILI.values() for k in ("file", "licenza")}
    presenti = {p.name for p in config.CARTELLA_FONT.iterdir() if p.is_file()}
    assert presenti == usati, f"file in piu': {sorted(presenti - usati)}"


def test_ogni_font_ha_nome_scritto_e_voce_distinti():
    """A schermo il nome tecnico, a voce quello semplice: SAPI su "parentesi" e
    su "Hyperlegible" fa un pasticcio."""
    for id_font in config.FONT_IDS:
        assert tema.nome_font(id_font)
        assert tema.voce_font(id_font).startswith("font_")


def test_la_voce_di_ogni_font_esiste_nel_manifesto():
    """E' il test che aveva scoperto la palette muta, applicato ai font."""
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    slug = {riga.split(";")[0] for riga in manifesto.splitlines() if riga}
    mancanti = [tema.voce_font(i) for i in config.FONT_IDS if tema.voce_font(i) not in slug]
    assert mancanti == [], f"slug chiesti e mai generati: {mancanti}"


def test_le_tessere_dell_hub_hanno_la_loro_clip():
    manifesto = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    slug = {riga.split(";")[0] for riga in manifesto.splitlines() if riga}
    assert [v[2] for v in _VOCI if v[2] not in slug] == []


def test_ogni_font_copre_tutti_i_caratteri_delle_lezioni():
    """Un glifo mancante non fa cadere niente: disegna un rettangolo vuoto.

    Il pool viene da dati/lezioni.json e non da una lista scritta qui, cosi' un
    tasto nuovo insegnato domani entra da solo nel controllo. Il simbolo dell'INVIO
    e' un carattere vero a schermo (la legenda "Invio = (R)") e ci va compreso.
    """
    lezioni = carica_lezioni().tutte()
    caratteri = {c for lez in lezioni for frase in lez.frasi for c in frase}
    caratteri |= {c for lez in lezioni for voce in lez.nuovi for c in voce}
    caratteri -= {"\n"}  # e' il segnaposto interno dell'INVIO, non un glifo
    caratteri.add("®")   # il simbolo che l'INVIO ha davvero A SCHERMO
    assert len(caratteri) > 40, "il pool sembra vuoto: controllare carica_lezioni"

    for id_font in config.FONT_IDS:
        font = tema.crea_font_di(id_font, 40)
        testo = "".join(sorted(caratteri))
        mancanti = [c for c, m in zip(testo, font.metrics(testo)) if m is None]
        assert mancanti == [], f"{id_font} non ha i glifi: {mancanti}"


# --- il cambio font si vede davvero -------------------------------------------
def _reso(px: int = 60) -> bytes:
    return pygame.image.tobytes(
        tema.crea_font(px).render("Agg", True, (255, 255, 255)), "RGBA"
    )


def test_applica_font_cambia_quello_che_crea_font_restituisce():
    """Cioe': la cache di crea_font viene invalidata. E' chiavata sui SOLI px,
    quindi senza cache_clear il font vecchio resterebbe a schermo."""
    tema.applica_font("arial")
    arial = _reso()
    tema.applica_font("dejavu")
    assert _reso() != arial


def test_un_id_di_font_ignoto_ripiega_sul_primo():
    tema.applica_font("comic-sans-che-non-c-e")
    assert tema.FONT_CORRENTE == config.FONT_IDS[0]


def _corpi_misurati(testo: str, rect: pygame.Rect) -> dict[str, int]:
    corpi = {}
    for id_font in config.FONT_IDS:
        tema.applica_font(id_font)
        font = widget.font_nel_riquadro(rect, testo)
        # Cio' che conta: col SUO font il testo ci sta davvero.
        assert font.size(testo)[0] <= rect.width, id_font
        assert font.get_height() <= rect.height, id_font
        corpi[id_font] = font.get_height()
    return corpi


def test_i_corpi_misurati_non_si_scambiano_fra_font():
    """Il font sta nella chiave di _CORPI_MISURATI: un corpo misurato su un font
    e riusato con l'altro sarebbe un testo che sfonda il proprio riquadro.

    Si misura nei due ORDINI: se il font non stesse nella chiave, il secondo giro
    riceverebbe il corpo gia' calcolato per l'altro e i due esiti divergerebbero.

    Il testo NON e' scelto a caso: dev'essere uno su cui i due font misurano
    davvero diverso (qui 33 px contro 30), se no il test passerebbe anche con la
    chiave rotta e non proverebbe niente.
    """
    rect = pygame.Rect(0, 0, 300, 120)
    testo = "Atkinson Hyperlegible"
    widget._CORPI_MISURATI.clear()
    avanti = _corpi_misurati(testo, rect)
    assert len(set(avanti.values())) == len(config.FONT_IDS), \
        f"testo non discriminante, il test non proverebbe niente: {avanti}"

    widget._CORPI_MISURATI.clear()
    for id_font in reversed(config.FONT_IDS):   # scalda la cache all'incontrario
        tema.applica_font(id_font)
        widget.font_nel_riquadro(rect, testo)
    assert _corpi_misurati(testo, rect) == avanti


def test_font_nel_riquadro_puo_misurare_un_font_preciso():
    """Serve alla schermata Carattere: ogni riga si scrive nel proprio font
    anche mentre l'anteprima ha gia' cambiato quello corrente.

    Chiedere `id_font=X` mentre il corrente e' Y deve dare esattamente cio' che
    darebbe la misura fatta con X corrente: se no la riga sarebbe tarata sul font
    sbagliato e potrebbe sfondare il proprio pulsante.
    """
    rect = pygame.Rect(0, 0, 300, 120)
    testo = "Atkinson Hyperlegible"
    tema.applica_font("dejavu")
    atteso = widget.font_nel_riquadro(rect, testo).get_height()

    tema.applica_font("arial")
    chiesto = widget.font_nel_riquadro(rect, testo, id_font="dejavu")
    assert chiesto.get_height() == atteso
    # ...e cio' che disegna non e' il font corrente travestito.
    corrente = widget.font_nel_riquadro(rect, testo)
    assert pygame.image.tobytes(chiesto.render(testo, True, (255, 255, 255)), "RGBA") != \
        pygame.image.tobytes(corrente.render(testo, True, (255, 255, 255)), "RGBA")


def test_le_serigrafie_dei_tasti_seguono_il_font():
    """I glifi della tastiera portano il font nella chiave: senza, i tasti
    resterebbero scritti in quello vecchio."""
    widget_tastiera._glifi.clear()
    tema.applica_font("arial")
    a = pygame.image.tobytes(widget_tastiera._glifo("A", 48, (255, 255, 255)), "RGBA")
    tema.applica_font("dejavu")
    b = pygame.image.tobytes(widget_tastiera._glifo("A", 48, (255, 255, 255)), "RGBA")
    assert a != b


# --- la ruota dei colori (assets/grafica/colori.svg) ---------------------------
def _fill_dichiarati() -> set[str]:
    testo = (config.CARTELLA_GRAFICA / "colori.svg").read_text(encoding="utf-8")
    return {m.lower() for m in re.findall(r"fill:(#[0-9a-fA-F]{6})", testo)}


def test_nessuna_campitura_della_ruota_resta_fuori_dai_ruoli():
    """Il difetto che non fa cadere niente: una campitura senza ruolo tiene il
    colore del ricalco, e nella monocromatica diventa una macchia colorata in una
    schermata che di colori non ne ha.

    Si guardano i `fill` DICHIARATI NEL FILE, non i pixel del raster: la
    sostituzione lavora sul testo dell'SVG, e il rasterizzatore inventa altre
    tinte per l'antialiasing che nel file non esistono e non si possono mappare.
    """
    assert _fill_dichiarati() == set(_RUOLI_COLORI), (
        f"nel file: {sorted(_fill_dichiarati())}, mappati: {sorted(_RUOLI_COLORI)}"
    )


def test_ogni_ruolo_della_ruota_esiste_nella_palette_delle_illustrazioni():
    for ruolo in set(_RUOLI_COLORI.values()):
        assert ruolo in tema.PALETTE_ILLUSTRAZIONE


def _ruota_grezza() -> pygame.Surface:
    """Il pezzo ricolorato com'esce dal ricalco, PRIMA di scalarlo.

    I test sui colori si fanno qui e non sulla ruota scalata: la ricolorazione
    avviene nel ricalco, mentre `smoothscale` ci mescola sopra qualche pixel di
    frangia che non c'entra niente con la mappa dei ruoli e farebbe solo rumore.
    """
    P = tema.palette_illustrazione()
    return grafica.foglio(
        "colori.svg", _RUOLI_COLORI, P, _RITAGLI_COLORI, _FOGLIO_COLORI,
        chiave_palette=tema.chiave_illustrazione(),
        con_fori=("ruota",), colore_fori=P["bianco"],
    )["ruota"]


def test_lo_spicchio_bianco_viene_richiuso():
    """Nel ricalco il quinto spicchio e' un BUCO -- il bianco che il "Rimuovi
    sfondo" di Inkscape ha portato via, come occhi e denti negli altri fogli --
    e senza `chiudi_fori` si vedrebbe attraverso il pannello.

    Si cerca la MACCHIA piu' grande del colore di richiusura, non l'assenza di
    pixel trasparenti: fra due campiture adiacenti l'antialiasing lascia sempre
    qualche pixel semitrasparente sulla cucitura, e sono invisibili.

    Si parte dalla SCENA e non da una chiamata propria a `grafica.foglio`: il
    difetto da prendere e' che qualcuno tolga `con_fori` da li'. La chiave
    della cache dei fogli comprende `con_fori`, quindi non serve piu'
    svuotarla per isolare questo test da uno precedente.
    """
    tema.applica_palette("bianco_nero")
    ruota = ScenaImpostazioni(AppFinta())._prepara_disegno("colori", 300, 300)
    zona = grafica.macchia(ruota, tema.palette_illustrazione()["bianco"])
    assert zona is not None, "lo spicchio bianco non e' stato richiuso"
    # Uno spicchio del disco: dev'essere una regione vera, non quattro pixel di
    # frangia.
    assert zona.width > ruota.get_width() // 5, zona
    assert zona.height > ruota.get_height() // 5, zona


def test_in_monocromatica_la_ruota_perde_ogni_colore():
    """La regola vale per ogni illustrazione, guida compresa: nella palette per
    chi il colore non lo distingue, il colore non deve portare informazione.

    Si riconosce una tinta sfuggita cosi', non contandole: ogni pixel dev'essere
    una MISCELA fra primario e sfondo -- le due campiture sfumano l'una
    nell'altra e le vie di mezzo sono legittime, un residuo di ricalco no.
    Il conto e' generale e non tarato sul giallo: regge se un domani la palette
    monocromatica cambia colore.
    """
    tema.applica_palette("giallo_nero")
    try:
        ruota = _ruota_grezza()
        pri, sfo = tema.COLORE_PRIMARIO, tema.COLORE_SFONDO
        # Si ricava la posizione sulla scala dal canale che separa di piu' i due
        # estremi, poi si controlla che gli altri due tornino.
        canale = max(range(3), key=lambda i: abs(pri[i] - sfo[i]))
        campo = pri[canale] - sfo[canale]
        fuori = []
        for x in range(ruota.get_width()):
            for y in range(ruota.get_height()):
                pixel = ruota.get_at((x, y))
                if pixel[3] < 200:
                    continue
                t = (pixel[canale] - sfo[canale]) / campo
                atteso = [sfo[i] + t * (pri[i] - sfo[i]) for i in range(3)]
                if max(abs(pixel[i] - atteso[i]) for i in range(3)) > 12:
                    fuori.append(((x, y), tuple(pixel[:3])))
        assert fuori == [], f"tinte sfuggite alla monocromatica: {fuori[:6]}"
    finally:
        tema.applica_palette("bianco_nero")


# --- hub Impostazioni ---------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_tessere_stanno_nello_schermo_e_non_si_toccano(size):
    scena = ScenaImpostazioni(AppFinta(size))
    zone = [r for r, _ in scena._zone(size)]
    schermo = pygame.Rect(0, 0, *size)
    for rect in zone:
        # La cornice di focus sporge di FOCUS_SPORGENZA_PX per lato.
        assert schermo.contains(rect.inflate(tema.FOCUS_SPORGENZA_PX * 2,
                                             tema.FOCUS_SPORGENZA_PX * 2)), (size, rect)
    for i, a in enumerate(zone):
        for b in zone[i + 1:]:
            assert not a.colliderect(b), (size, a, b)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_tessere_sono_quadrate(size):
    """E' l'unica forma che regge quando ne arriveranno cinque o sei: la
    geometria divide la fila per il numero di colonne e basta.

    Le frecce non sono tessere e non entrano nel conto: sono strisce sottili ai
    bordi dello schermo.
    """
    scena = ScenaImpostazioni(AppFinta(size))
    for rect, i in scena._zone(size):
        if scena.voci[i][0] == "voce":
            assert rect.width == rect.height


def test_ogni_tessera_ha_una_zona_e_un_annuncio():
    """Girando tutte le pagine si devono incontrare tutte le tessere, ognuna con
    la sua clip. E' il test che si accorgerebbe di una voce diventata
    irraggiungibile perche' l'ultima pagina non c'e'."""
    app = AppFinta()
    scena = ScenaImpostazioni(app)
    viste = []
    for _ in range(scena._pagine()):
        zone = scena._zone(app.schermo.get_size())
        assert len(zone) == len(scena.voci)
        for _, i in zone:
            tipo, dato = scena.voci[i]
            if tipo == "voce":
                assert scena._etichetta_vocale(i) == dato[2]
                viste.append(dato)
        scena._gira(+1)
    assert viste == list(_VOCI)


def test_le_tessere_aprono_le_loro_schermate():
    from ui.scena_colori import ScenaColori
    from ui.scena_giochi import ScenaGiochi
    from ui.scena_schermo import ScenaSchermo
    from ui.scena_sonoro import ScenaSonoro
    from ui.scena_tastiere import ScenaTastiere

    app = AppFinta()
    scena = ScenaImpostazioni(app)
    attese = [ScenaColori, ScenaFont, ScenaTastiere, ScenaSonoro, ScenaSchermo, ScenaGiochi]
    # Si scorre l'elenco come farebbe l'educatrice: tessera per tessera, pagina
    # per pagina, nell'ordine in cui le vede.
    trovate = []
    for _ in range(scena._pagine()):
        for i, (tipo, _dato) in enumerate(scena.voci):
            if tipo != "voce":
                continue
            scena.selezione = i
            scena._attiva()
            trovate.append(type(app.spinta))
        scena._gira(+1)
    assert trovate == attese


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_l_hub_si_disegna_in_entrambi_i_font(size):
    """Nessuna eccezione e nessun campioncino fuori dalla tessera."""
    for id_font in config.FONT_IDS:
        tema.applica_font(id_font)
        app = AppFinta(size)
        superficie = pygame.Surface(size)
        ScenaImpostazioni(app).disegna(superficie)


# --- schermata Carattere ------------------------------------------------------
def test_parte_dal_font_salvato():
    app = AppFinta()
    app.impostazioni.font = "dejavu"
    scena = ScenaFont(app)
    assert scena.ids[scena.selezione] == "dejavu"


def test_spostare_il_focus_cambia_il_font_dal_vivo():
    app = AppFinta()
    scena = ScenaFont(app)
    scena.selezione = scena.ids.index("dejavu")
    scena._anteprima()
    assert tema.FONT_CORRENTE == "dejavu"
    # ...ma non e' ancora salvato: e' un'anteprima.
    assert app.impostazioni.font == impostazioni.FONT_DEFAULT
    assert app.salvataggi == []


def test_uscire_senza_confermare_ripristina_il_font_salvato():
    app = AppFinta()
    scena = ScenaFont(app)
    scena.selezione = scena.ids.index("dejavu")
    scena._anteprima()
    scena.esce()
    assert tema.FONT_CORRENTE == app.impostazioni.font == impostazioni.FONT_DEFAULT


def test_invio_salva_e_torna_indietro():
    app = AppFinta()
    scena = ScenaFont(app)
    scena.selezione = scena.ids.index("dejavu")
    scena._attiva()
    assert app.impostazioni.font == "dejavu"
    assert app.salvataggi == ["dejavu"]
    assert app.uscite == 1


def test_ogni_riga_annuncia_il_nome_semplice():
    app = AppFinta()
    scena = ScenaFont(app)
    for i, id_font in enumerate(scena.ids):
        assert scena._etichetta_vocale(i) == config.FONT_DISPONIBILI[id_font]["voce"]


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_righe_stanno_nello_schermo_e_non_si_toccano(size):
    scena = ScenaFont(AppFinta(size))
    zone = [r for r, _ in scena._zone(size)]
    schermo = pygame.Rect(0, 0, *size)
    for rect in zone:
        assert schermo.contains(rect.inflate(tema.FOCUS_SPORGENZA_PX * 2,
                                             tema.FOCUS_SPORGENZA_PX * 2)), (size, rect)
    for i, a in enumerate(zone):
        for b in zone[i + 1:]:
            assert not a.colliderect(b), (size, a, b)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_nome_di_ogni_font_sta_dentro_la_sua_riga(size):
    """"Liberation Sans (Arial)" e' la stringa piu' lunga della schermata, e la
    riga e' bassa: se il corpo non fosse misurato uscirebbe dai bordi a 1280x720."""
    scena = ScenaFont(AppFinta(size))
    for rect, i in scena._zone(size):
        id_font = scena.ids[i]
        etichetta = tema.nome_font(id_font)
        interno = rect.inflate(-int(rect.width * 0.10), -int(rect.height * 0.28))
        font = widget.font_nel_riquadro(interno, etichetta, id_font=id_font)
        larghezza, altezza = font.size(etichetta)
        assert larghezza <= rect.width, (size, id_font, larghezza, rect.width)
        assert altezza <= rect.height, (size, id_font, altezza, rect.height)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_schermata_carattere_si_disegna_in_entrambi_i_font(size):
    for id_font in config.FONT_IDS:
        tema.applica_font(id_font)
        app = AppFinta(size)
        ScenaFont(app).disegna(pygame.Surface(size))


# --- hub a pagine (10 settembre 2026) -----------------------------------------
#
# Con la quarta tessera ("Sonoro") l'hub non sta piu' in una schermata sola e
# sfoglia a tre per pagina, con lo stesso meccanismo di "Sentieri salvati"
# (ui/paginazione.py). La cosa che si romperebbe senza accorgersene e' la MISURA:
# se il conto partisse dalle tessere della pagina invece che dal totale, la
# seconda pagina -- che allora ne aveva una sola -- mostrerebbe un quadrato
# enorme. Dall'11 settembre 2026 le tessere sono cinque e la seconda pagina ne
# ha due, il che rende il difetto meno vistoso ma non meno vero: e' esattamente
# il motivo per cui il controllo guarda il TOTALE e non la pagina.
def test_l_hub_sta_in_due_pagine():
    # Sei tessere dal 24 ottobre 2026 (Giochi, E11): due pagine piene da tre.
    scena = ScenaImpostazioni(AppFinta())
    assert len(_VOCI) == 6
    assert scena._pagine() == 2


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_tessera_non_cambia_misura_da_una_pagina_all_altra(size):
    scena = ScenaImpostazioni(AppFinta(size))
    misure = []
    for _ in range(scena._pagine()):
        for rect, i in scena._zone(size):
            if scena.voci[i][0] == "voce":
                misure.append((rect.width, rect.height))
        scena._gira(+1)
    assert len(set(misure)) == 1, f"tessere di misure diverse fra le pagine: {set(misure)}"


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_frecce_non_si_sovrappongono_alle_tessere(size):
    """Il difetto gia' visto in "Sentieri salvati", su uno screenshot di
    Riccardo: senza banda dedicata la freccia finiva sopra l'ultima tessera. Il
    controllo include la cornice di focus, che sporge."""
    scena = ScenaImpostazioni(AppFinta(size))
    schermo = pygame.Rect(0, 0, *size)
    for _ in range(scena._pagine()):
        zone = scena._zone(size)
        for rect, _i in zone:
            assert schermo.contains(rect.inflate(tema.FOCUS_SPORGENZA_PX * 2,
                                                 tema.FOCUS_SPORGENZA_PX * 2)), (size, rect)
        for a in range(len(zone)):
            for b in range(a + 1, len(zone)):
                assert not zone[a][0].colliderect(zone[b][0]), (size, zone[a], zone[b])
        scena._gira(+1)


def test_le_frecce_ci_sono_solo_dove_servono():
    scena = ScenaImpostazioni(AppFinta())
    tipi = lambda: [t for t, _ in scena.voci]
    assert "sx" not in tipi() and "dx" in tipi(), "prima pagina: solo avanti"
    scena._gira(+1)
    assert "sx" in tipi() and "dx" not in tipi(), "ultima pagina: solo indietro"


def test_oltre_l_ultima_pagina_non_si_gira():
    scena = ScenaImpostazioni(AppFinta())
    scena._gira(+1)
    scena.app.suoni.eventi.clear()
    scena._gira(+1)
    assert scena.pagina == 1
    assert scena.app.suoni.eventi == ["elemento_bloccato"]


# --- schermata Sonoro ---------------------------------------------------------
def test_sonoro_parte_dalla_scelta_salvata():
    from ui.scena_sonoro import ScenaSonoro

    app = AppFinta()
    app.impostazioni.voce_attiva = False
    assert ScenaSonoro(app).selezione == 1
    app.impostazioni.voce_attiva = True
    assert ScenaSonoro(app).selezione == 0


def test_sonoro_salva_la_scelta_e_torna_indietro():
    from ui.scena_sonoro import ScenaSonoro

    app = AppFinta()
    scena = ScenaSonoro(app)
    scena.selezione = 1
    scena._attiva()
    assert app.impostazioni.voce_attiva is False
    assert app.salvataggi == ["voce=False"]
    assert app.uscite == 1


def test_sonoro_conferma_con_un_suono_e_non_con_una_voce():
    """Scegliendo "disattivata" la voce e' gia' spenta quando parte la conferma:
    se fosse una clip parlata, l'Invio non darebbe nessun segnale."""
    from ui.scena_sonoro import ScenaSonoro

    app = AppFinta()
    scena = ScenaSonoro(app)
    scena.selezione = 1
    app.suoni.eventi.clear()
    scena._attiva()
    assert app.suoni.eventi == ["profilo_creato"]


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_le_due_righe_di_sonoro_stanno_nel_loro_pulsante(size):
    """Sono lunghe (36 e 39 caratteri) e il corpo si misura, non si stima."""
    from ui.scena_sonoro import ScenaSonoro
    from ui.scena_sonoro import _VOCI as VOCI_SONORO

    for id_font in config.FONT_IDS:
        tema.applica_font(id_font)
        app = AppFinta(size)
        scena = ScenaSonoro(app)
        for rect, i in scena._zone(size):
            testo = VOCI_SONORO[i][1]
            larghezza = widget.font_nel_riquadro(
                rect.inflate(-int(rect.width * 0.08), -int(rect.height * 0.30)),
                testo).size(testo)[0]
            assert larghezza <= rect.width, (id_font, size, testo, larghezza, rect)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_nota_musicale_sta_dentro_il_suo_campione(size):
    """Il campione della tessera "Sonoro" e' disegnato con le primitive di pygame
    (nessun asset). Un disegno a mano non ha un rettangolo di ritaglio che lo
    tenga: se una delle tre forme sborda, sborda sopra la tessera accanto."""
    scena = ScenaImpostazioni(AppFinta(size))
    superficie = pygame.Surface(size)
    superficie.fill(tema.COLORE_SFONDO)
    campione = pygame.Rect(0, 0, int(size[1] * 0.2), int(size[1] * 0.2))
    campione.center = (size[0] // 2, size[1] // 2)
    scena._campione_sonoro(superficie, campione)

    colore = tuple(tema.palette_illustrazione()["blu"])
    dentro = pygame.Rect(0, 0, campione.height, campione.height)
    dentro.center = campione.center
    trovati = [(x, y)
               for x in range(size[0]) for y in range(size[1])
               if superficie.get_at((x, y))[:3] == colore]
    assert trovati, "la nota non e' stata disegnata"
    fuori = [p for p in trovati if not dentro.collidepoint(p)]
    assert fuori == [], f"la nota esce dal campione: {fuori[:5]}"
    # ...e non e' un puntino: deve occupare almeno un ventesimo del quadrato.
    assert len(trovati) > dentro.width * dentro.height / 20, len(trovati)


def test_in_monocromatica_la_nota_resta_visibile():
    """Il colore della nota e' una CAMPITURA e non il tratto: nella palette
    monocromatica il tratto vale il colore di SFONDO, e una nota disegnata li'
    sarebbe invisibile proprio per chi vede peggio."""
    tema.applica_palette("giallo_nero")
    try:
        P = tema.palette_illustrazione()
        assert P["blu"] == tema.COLORE_PRIMARIO
        assert P["tratto"] == tema.COLORE_SFONDO
    finally:
        tema.applica_palette("bianco_nero")


# --- girare pagina: il focus atterra su una tessera, non sulla freccia --------
def test_girando_pagina_il_focus_va_sulla_prima_tessera_non_sulla_freccia():
    """Chi preme "avanti" non deve ritrovarsi sopra la freccia "indietro".

    `_gira` rimetteva `selezione = 0`, e l'indice 0 di una pagina che non sia la
    prima e' la freccia "sx": la voce diceva "indietro" subito dopo aver detto
    "avanti", la cornice saltava da un capo all'altro dello schermo, e un secondo
    Invio riportava da dove si veniva.
    """
    scena = ScenaImpostazioni(AppFinta())
    scena.selezione = len(scena.voci) - 1          # la freccia "avanti"
    assert scena.voci[scena.selezione][0] == "dx"

    scena._attiva()                                 # Invio sulla freccia

    assert scena.pagina == 1
    tipo, dato = scena.voci[scena.selezione]
    assert tipo == "voce", f"il focus e' finito sulla freccia {tipo!r}"
    assert scena._etichetta_vocale(scena.selezione) == dato[2]


def test_tornando_indietro_il_focus_va_sulla_prima_tessera():
    """Nell'altro verso l'indice 0 e' gia' una tessera, ma la regola dev'essere
    la stessa e non un caso fortunato: si riparte sempre dalla prima tessera
    della pagina, mai da una freccia."""
    scena = ScenaImpostazioni(AppFinta())
    scena._gira(+1)
    scena.selezione = 0                             # la freccia "indietro"
    assert scena.voci[scena.selezione][0] == "sx"

    scena._attiva()

    assert scena.pagina == 0
    assert scena.voci[scena.selezione][0] == "voce"


# --- Sonoro e Schermo non possono divergere -----------------------------------
def test_sonoro_e_schermo_non_riscrivono_la_schermata_a_righe():
    """Le due schermate figlie a righe condividono il codice, non lo ricopiano.

    Erano la stessa scena scritta due volte: `gestisci_evento`,
    `_etichetta_vocale`, `_zone`, `disegna` e `_disegna_riga` identiche riga per
    riga, e diverse solo nelle opzioni, nel titolo e nel metodo di `App`. E' la
    trappola che questo progetto ha gia' pagato col confronto dell'input dei
    giochi: finche' due copie vivono separate, una correzione al focus o al mouse
    va fatta due volte e nessuno se ne accorge se ne resta indietro una.
    """
    from ui.scena_scelta import ScenaScelta
    from ui.scena_schermo import ScenaSchermo
    from ui.scena_sonoro import ScenaSonoro

    condivisi = ("gestisci_evento", "_etichetta_vocale", "_attiva", "_zone",
                 "disegna", "_disegna_riga", "entra", "interno_riga")
    for classe in (ScenaSonoro, ScenaSchermo):
        assert issubclass(classe, ScenaScelta)
        propri = [nome for nome in condivisi if nome in vars(classe)]
        assert propri == [], f"{classe.__name__} si riscrive {propri}"
        # Quello che la figlia DEVE mettere del suo, e nient'altro.
        assert set(vars(classe)) >= {"TITOLO", "VOCI", "_valore_corrente", "_applica"}


def test_le_due_schermate_a_righe_si_aprono_sulla_scelta_in_corso():
    """La riga accesa all'ingresso e' quella che vale adesso, in tutte e due:
    e' il conto che la base fa una volta per entrambe (`_valore_corrente`)."""
    from ui.scena_schermo import ScenaSchermo
    from ui.scena_sonoro import ScenaSonoro

    for classe, campo in ((ScenaSonoro, "voce_attiva"), (ScenaSchermo, "schermo_intero")):
        for atteso, indice in ((True, 0), (False, 1)):
            app = AppFinta()
            setattr(app.impostazioni, campo, atteso)
            scena = classe(app)
            assert scena.selezione == indice, (classe.__name__, atteso)
            assert scena.VOCI[scena.selezione][0] is atteso
