"""Test di E11 (24 ottobre 2026): l'educatrice toglie giochi dalla scelta.

Tre pezzi, e le cose che si collaudano sono quelle che non farebbero cadere
niente da sole:

  - `core/impostazioni.py`: la chiave nuova, letta con la stessa prudenza delle
    altre (un file scritto a mano non deve spegnere i giochi a caso);
  - `ui/scena_scelta_gioco.py::impagina`: i giochi spenti spariscono SENZA
    lasciare buchi, e la vetta non resta mai da sola su una pagina;
  - `ui/scena_giochi.py`: accendere e spegnere, l'ultimo gioco che non si spegne,
    lo stato che non e' affidato al solo colore.

Si parte sempre dalla scena (regola di `tests/test_scena_scelta_gioco.py`).
"""
import json
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import impostazioni, profili
from core.lezioni import carica_lezioni
from ui import tema
from ui.scena_giochi import ScenaGiochi, giochi
from ui.scena_impostazioni import ScenaImpostazioni
from ui.scena_scelta_gioco import ScenaSceltaGioco, impagina, posti

RISOLUZIONI = [(1920, 1080), (1280, 720), (1024, 768)]
CHIAVI = [p.chiave for p in giochi()]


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
        self.annunci: list[tuple] = []
        self.eventi: list[str] = []

    def annuncia(self, *slugs, **kw) -> None:
        self.annunci.append(slugs)

    def riproduci(self, evento: str, **kw) -> None:
        self.eventi.append(evento)


class AppFinta:
    def __init__(self, size=(1920, 1080), spenti=()):
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(size)
        self.impostazioni = impostazioni.Impostazioni(giochi_spenti=list(spenti))
        self.lezioni = carica_lezioni()
        self.profilo_attivo = profili.Profilo(nome="RIC", avatar="marmotta")
        self.salvati: list[list[str]] = []
        self.spinta = None
        h = size[1]
        self.font_titolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(tema.px_da_frazione(h, config.FRAZIONE_FONT_PICCOLO))

    def imposta_giochi_spenti(self, spenti) -> None:
        self.impostazioni.giochi_spenti = list(spenti)
        self.salvati.append(list(spenti))

    def push(self, scena) -> None:
        self.spinta = scena


def _manifesto() -> set[str]:
    testo = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(encoding="utf-8")
    return {riga.split(";")[0] for riga in testo.splitlines() if riga}


# --- l'impostazione ----------------------------------------------------------------
def test_i_giochi_spenti_si_salvano_e_si_rileggono(tmp_path):
    impostazioni.salva(impostazioni.Impostazioni(giochi_spenti=CHIAVI[:3]), tmp_path)
    assert impostazioni.carica(tmp_path).giochi_spenti == CHIAVI[:3]


def test_un_file_senza_la_chiave_ha_tutti_i_giochi_accesi(tmp_path):
    (tmp_path / "impostazioni.json").write_text(
        json.dumps({"versione_schema": impostazioni.VERSIONE_SCHEMA, "palette": "nero_bianco"}),
        encoding="utf-8")
    imp = impostazioni.carica(tmp_path)
    assert imp.giochi_spenti == []
    assert imp.palette == "nero_bianco"


@pytest.mark.parametrize("valore, atteso", [
    (None, []), ("marmotte", []), ({"a": 1}, []), (7, []),
    (["marmotte", 3, None, "marmotte", "orso"], ["marmotte", "orso"]),
])
def test_un_valore_scritto_a_mano_non_spegne_i_giochi_a_caso(tmp_path, valore, atteso):
    """Una stringa sola non e' "spegni quel gioco": e' un file rotto, e il
    default piu' innocuo e' tenerli tutti. Da un elenco si tengono i soli
    testi, senza doppioni."""
    (tmp_path / "impostazioni.json").write_text(
        json.dumps({"versione_schema": impostazioni.VERSIONE_SCHEMA, "giochi_spenti": valore}),
        encoding="utf-8")
    assert impostazioni.carica(tmp_path).giochi_spenti == atteso


# --- il sentiero si ricompatta ----------------------------------------------------
@pytest.mark.parametrize("accesi", range(1, len(CHIAVI) + 1))
def test_le_pagine_non_hanno_buchi_e_la_vetta_non_resta_sola(accesi):
    spenti = CHIAVI[accesi:]
    fogli = impagina(spenti)
    assert [p for f in fogli for p in f] == posti(spenti), "un posto perso o in piu'"
    assert all(2 <= len(f) <= config.POSTI_PER_PAGINA_SCELTA for f in fogli) or len(fogli) == 1
    assert fogli[0][0][0] == "rifugio" and fogli[-1][-1][0] == "vetta"
    assert fogli[-1] != [("vetta", None)], "una pagina con la sola vetta"
    giochi_nel_sentiero = [p.chiave for f in fogli for tipo, p in f if tipo == "gioco"]
    assert giochi_nel_sentiero == CHIAVI[:accesi]


def test_tutti_spenti_vuol_dire_tutti_accesi():
    """Dall'app non si puo', ma il file si', e una scelta senza giochi non e' una
    scelta."""
    assert [p.chiave for t, p in posti(CHIAVI) if t == "gioco"] == CHIAVI


def test_con_tutti_accesi_restano_le_quattro_pagine_di_sempre():
    assert [len(f) for f in impagina()] == [3, 3, 3, 3]


def _scelta(size, spenti, pagina=0):
    app = AppFinta(size, spenti)
    scena = ScenaSceltaGioco(app, 1)
    scena.pagina = pagina
    return app, scena


@pytest.mark.parametrize("size", RISOLUZIONI)
@pytest.mark.parametrize("accesi", [1, 2, 5, 8])
def test_un_gioco_spento_non_si_vede_e_non_si_sceglie(size, accesi):
    spenti = set(CHIAVI[accesi:])
    app, scena = _scelta(size, spenti)
    for pagina in range(len(scena._fogli)):
        scena.pagina = pagina
        for _, tipo, posto in scena._slot(size, pagina):
            assert tipo != "gioco" or (posto.esiste and posto.chiave not in spenti)
        for _, tipo, posto in scena._voci(size):
            assert tipo != "card" or posto.chiave not in spenti


@pytest.mark.parametrize("size", RISOLUZIONI)
@pytest.mark.parametrize("accesi", [1, 2, 5, 8])
def test_una_pagina_da_due_sta_al_centro(size, accesi):
    """Una pagina con meno di tre posti non lascia la terza cella vuota in
    fondo: la fila si centra. Il rifugio e la vetta crescono verso fuori, quindi
    il centro si sposta un poco; senza la centratura si sposterebbe di mezza
    cella."""
    app, scena = _scelta(size, CHIAVI[accesi:])
    cella = int(size[0] * config.FASCIA_POSTI_SCELTA) // config.POSTI_PER_PAGINA_SCELTA
    for pagina in range(len(scena._fogli)):
        fila = scena._slot(size, pagina)
        insieme = fila[0][0].unionall([r for r, _, _ in fila[1:]])
        assert abs(insieme.centerx - size[0] // 2) < cella * 0.25, (
            f"pagina {pagina}: la fila e' fuori centro di {insieme.centerx - size[0] // 2} px")


@pytest.mark.parametrize("accesi", [2, 5])
def test_le_frecce_seguono_le_pagine_vere(accesi):
    size = (1920, 1080)
    app, scena = _scelta(size, CHIAVI[accesi:])
    ultima = len(scena._fogli) - 1
    scena.pagina = ultima
    assert "dx" not in [t for _, t, _ in scena._voci(size)]
    scena._gira(+1)
    assert scena.pagina == ultima and app.suoni.eventi[-1] == "elemento_bloccato"


# --- la schermata dell'educatrice ---------------------------------------------------
def _giochi(size=(1920, 1080), spenti=()):
    app = AppFinta(size, spenti)
    return app, ScenaGiochi(app)


def _seleziona(scena, chiave):
    for pagina in range(scena._pagine()):
        scena.pagina = pagina
        scena._costruisci_voci()
        for i, (tipo, posto) in enumerate(scena.voci):
            if tipo == "gioco" and posto.chiave == chiave:
                scena.selezione = i
                return
    raise AssertionError(chiave)


def test_due_pagine_da_cinque():
    app, scena = _giochi()
    assert scena._pagine() == 2
    assert [len([v for v in scena.voci if v[0] == "gioco"])] == [5]


def test_invio_spegne_e_riaccende_e_salva_subito():
    app, scena = _giochi()
    _seleziona(scena, CHIAVI[3])
    scena._attiva()
    assert app.salvati[-1] == [CHIAVI[3]]
    assert app.suoni.annunci[-1] == ("gioco_spento",)
    scena._attiva()
    assert app.salvati[-1] == []
    assert app.suoni.annunci[-1] == ("gioco_acceso",)


@pytest.mark.parametrize("dove", ["card", "titolo", "stato"])
def test_il_clic_su_tutta_la_colonna_accende_e_spegne(dove):
    """Il clic sul quadratino "Acceso" e' il gesto che viene naturale, e fino al
    24 ottobre 2026 non faceva niente: la zona del mouse era il solo disegno
    (Riccardo). Si clicca dove si clicca davvero, il centro di ogni pezzo."""
    size = (1280, 720)
    app, scena = _giochi(size)
    card, i = scena.carte(size)[1]
    punto = {"card": card, "titolo": scena.rect_titolo(card, size),
             "stato": scena.rect_stato(card, size)}[dove].center
    scena.gestisci_evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=punto, button=1))
    assert app.salvati[-1] == [scena.voci[i][1].chiave]
    scena.gestisci_evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=punto, button=1))
    assert app.salvati[-1] == []


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_il_blocco_delle_card_sta_al_centro(size):
    """Card, titolo e stato insieme stanno centrati in altezza su
    CENTRO_Y_BLOCCO_GIOCHI: prima il bordo alto era fisso e il blocco restava
    in alto, con un vuoto grande sotto (Riccardo, 24 ottobre 2026)."""
    app, scena = _giochi(size)
    card, _ = scena.carte(size)[0]
    stato = scena.rect_stato(card, size)
    centro = (card.top + stato.bottom) / 2
    assert abs(centro - size[1] * config.CENTRO_Y_BLOCCO_GIOCHI) <= 2


def test_l_ordine_salvato_e_quello_dei_giochi_non_dei_clic():
    app, scena = _giochi()
    for chiave in (CHIAVI[5], CHIAVI[1]):
        _seleziona(scena, chiave)
        scena._attiva()
    assert app.salvati[-1] == [CHIAVI[1], CHIAVI[5]]


def test_l_ultimo_gioco_acceso_non_si_spegne():
    app, scena = _giochi(spenti=CHIAVI[1:])
    _seleziona(scena, CHIAVI[0])
    scena._attiva()
    assert app.salvati == [], "ha salvato una scelta senza giochi"
    assert app.suoni.eventi[-1] == "elemento_bloccato"
    assert app.suoni.annunci[-1] == ("resta_un_gioco",)
    assert scena.avviso
    # Un gesto qualunque spegne l'avviso.
    scena.gestisci_evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT, mod=0))
    assert not scena.avviso


def _pixel_di(superficie, rect, colore) -> int:
    return sum(1 for x in range(rect.left, rect.right, 2) for y in range(rect.top, rect.bottom, 2)
               if tuple(superficie.get_at((x, y)))[:3] == tuple(colore)[:3])


def test_l_avviso_si_legge_a_schermo():
    """Il suono di blocco da solo non basta: la regola vuole anche la scritta."""
    size = (1920, 1080)
    app, scena = _giochi(size, spenti=CHIAVI[1:])
    fascia = pygame.Rect(0, int(size[1] * (config.CENTRO_Y_AVVISO_GIOCHI - 0.04)),
                         size[0], int(size[1] * 0.08))
    sup = pygame.Surface(size)
    scena.disegna(sup)
    assert _pixel_di(sup, fascia, tema.COLORE_ERRORE) == 0
    scena.avviso = True
    scena.disegna(sup)
    assert _pixel_di(sup, fascia, tema.COLORE_ERRORE) > 50


@pytest.mark.parametrize("palette", ["bianco_nero", "nero_bianco", "giallo_nero"])
def test_acceso_e_spento_si_distinguono_senza_il_colore(palette):
    """Si guarda la FORMA, nel solo primario: quadratino pieno con la spunta
    contro quadratino vuoto, e due parole diverse. In monocromatica e' l'unica
    cosa che resta."""
    tema.applica_palette(palette)
    try:
        size = (1920, 1080)
        forme = []
        for spenti in ((), (CHIAVI[0],)):
            app, scena = _giochi(size, spenti)
            sup = pygame.Surface(size)
            scena.disegna(sup)
            card = next(r for r, i in scena.carte(size) if scena.voci[i][1].chiave == CHIAVI[0])
            stato = scena.rect_stato(card, size)
            primario = pygame.mask.from_threshold(
                sup.subsurface(stato), pygame.Color(*tema.COLORE_PRIMARIO), (8, 8, 8, 255))
            forme.append(primario)
        acceso, spento = forme
        assert acceso.count() > 0 and spento.count() > 0
        assert acceso.count() != spento.count()
        assert acceso.overlap_area(spento, (0, 0)) < min(acceso.count(), spento.count())
    finally:
        tema.applica_palette("bianco_nero")


@pytest.mark.parametrize("id_font", config.FONT_IDS)
@pytest.mark.parametrize("size", RISOLUZIONI)
def test_card_titoli_e_stato_stanno_al_loro_posto(size, id_font):
    """Ogni titolo sta nella sua fascia (al massimo due righe), lo stato sta
    sotto e sopra l'avviso, niente esce dallo schermo e le frecce non toccano
    le card."""
    from ui import widget

    tema.applica_font(id_font)
    try:
        app, scena = _giochi(size)
        schermo = pygame.Rect(0, 0, *size)
        font = scena.font_titoli(size)
        for pagina in range(scena._pagine()):
            scena.pagina = pagina
            scena._costruisci_voci()
            zone = scena._zone(size)
            carte = [(r, scena.voci[i][1]) for r, i in scena.carte(size)]
            frecce = [r for r, i in zone if scena.voci[i][0] in ("sx", "dx")]
            colonne = [r for r, i in zone if scena.voci[i][0] == "gioco"]
            assert not any(f.colliderect(c) for f in frecce for c in colonne)
            for card, posto in carte:
                titolo = scena.rect_titolo(card, size)
                stato = scena.rect_stato(card, size)
                righe = widget.avvolgi(posto.titolo, font, int(titolo.width * 0.92))
                assert len(righe) <= 2, posto.titolo
                assert all(font.size(r)[0] <= titolo.width for r in righe), posto.titolo
                assert schermo.contains(card) and schermo.contains(stato)
                assert stato.bottom < size[1] * config.CENTRO_Y_AVVISO_GIOCHI - font.get_height()
                assert not any(f.colliderect(card) for f in frecce)
    finally:
        tema.applica_font(config.FONT_IDS[0])


def test_ogni_card_dice_il_titolo_del_suo_gioco():
    app, scena = _giochi()
    for i, (tipo, posto) in enumerate(scena.voci):
        if tipo == "gioco":
            assert scena._etichetta_vocale(i) == f"gioco_{posto.chiave}"


def test_le_clip_nuove_sono_nel_manifesto():
    mancanti = {"giochi", "gioco_acceso", "gioco_spento", "resta_un_gioco"} - _manifesto()
    assert not mancanti, mancanti


# --- la tessera dell'hub ----------------------------------------------------------
def test_la_tessera_giochi_apre_la_schermata():
    app = AppFinta()
    hub = ScenaImpostazioni(app)
    for pagina in range(hub._pagine()):
        hub.pagina = pagina
        hub._costruisci_voci()
        for i, (tipo, dato) in enumerate(hub.voci):
            if tipo == "voce" and dato[0] == "giochi":
                hub.selezione = i
                hub._attiva()
                assert isinstance(app.spinta, ScenaGiochi)
                return
    raise AssertionError("nessuna tessera Giochi nell'hub")
