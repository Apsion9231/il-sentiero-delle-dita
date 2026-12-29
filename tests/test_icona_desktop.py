"""L'icona sul desktop della versione dello Store (core/collegamento.py, ui/scena_icona.py).

Cio' che si romperebbe in silenzio: un'icona messa senza un si', una domanda che
torna a ogni apertura, un secondo collegamento accanto al primo, un collegamento
che punta alla cartella di una versione sola, un "Fatto!" detto quando non e' vero.

`SENTIERO_DATI` (tests/conftest.py) fa da desktop finto: nessun test puo' mettere
qualcosa sul desktop di chi lo lancia.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import collegamento, impostazioni, percorsi_utente
from main import App
from ui import tema
from ui.scena_icona import ScenaIcona
from ui.scena_impostazioni import _VOCE_ICONA, _VOCI, ScenaImpostazioni
from ui.scena_profili import ScenaProfili

APP_STORE = collegamento.NOME_PACCHETTO + "_kyqze24g5h2j4!IlSentieroDelleDita"
CALCOLATRICE = "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"
RISOLUZIONI = [(1920, 1080), (1280, 720), (1024, 768), (800, 600)]


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    monkeypatch.setenv("SENTIERO_DATI", str(tmp_path))
    return tmp_path


@pytest.fixture
def store(desktop, monkeypatch):
    """Come se il programma fosse quello dello Store, con una scrittura finta che
    lascia nel file cio' che ci lascia Windows: l'identificativo in UTF-16."""
    monkeypatch.setattr(collegamento, "identificativo", lambda: APP_STORE)
    monkeypatch.setattr(collegamento, "_scrivi_collegamento",
                        lambda p, i: p.write_bytes(b"L\0\0\0" + i.encode("utf-16-le")))
    yield desktop
    tema.applica_palette(impostazioni.PALETTE_DEFAULT)
    tema.applica_font(impostazioni.FONT_DEFAULT)


def _app(size=(1280, 720)):
    return App(schermo_intero=False, dimensione=size)


def _premi(app, *tasti):
    for t in tasti:
        app.gestisci_eventi([pygame.event.Event(pygame.KEYDOWN, key=t, mod=0, unicode="")])


def _icone(cartella):
    return sorted(p.name for p in cartella.glob("*.lnk"))


# --- core/collegamento.py -----------------------------------------------------
def test_fuori_dallo_store_non_si_offre_niente(desktop):
    """I test girano da sorgente: la domanda a Windows e' quella vera."""
    assert collegamento.identificativo() is None
    assert not collegamento.disponibile()
    assert collegamento.crea() == collegamento.NON_RIUSCITO
    assert _icone(desktop) == []


def test_l_identita_di_un_altro_programma_non_vale(monkeypatch):
    """Avviato da un altro programma impacchettato, si puo' ereditarne l'identita'."""
    import ctypes

    def finta(risposta):
        class Kernel:
            @staticmethod
            def GetCurrentApplicationUserModelId(_lunghezza, testo):
                testo.value = risposta
                return 0
        return lambda _nome: Kernel

    monkeypatch.setattr(ctypes, "WinDLL", finta(CALCOLATRICE), raising=False)
    assert collegamento.identificativo() is None
    monkeypatch.setattr(ctypes, "WinDLL", finta(APP_STORE), raising=False)
    assert collegamento.identificativo() == APP_STORE


def test_crea_una_volta_sola(store):
    assert not collegamento.presente()
    assert collegamento.crea() == collegamento.CREATO
    assert collegamento.presente()
    assert collegamento.crea() == collegamento.GIA_PRESENTE
    assert _icone(store) == ["Il sentiero delle dita.lnk"]


def test_riconosce_l_icona_messa_a_mano_con_un_altro_nome(store):
    (store / "Dattilografia.lnk").write_bytes(b"x" + APP_STORE.encode("utf-16-le") + b"y")
    assert collegamento.crea() == collegamento.GIA_PRESENTE
    assert _icone(store) == ["Dattilografia.lnk"]


def test_un_file_enorme_non_si_legge(store):
    """Sul desktop di chiunque: un .lnk da centinaia di MB non deve fermare l'avvio."""
    grosso = store / "Enorme.lnk"
    grosso.write_bytes(APP_STORE.encode("utf-16-le") + bytes(collegamento._BYTE_MASSIMI))
    assert not collegamento.presente()


def test_non_sovrascrive_un_file_di_altri(store):
    """Stesso nome, ma porta altrove (per esempio all'exe portatile)."""
    altro = store / "Il sentiero delle dita.lnk"
    altro.write_bytes(b"un altro programma")
    assert collegamento.crea() == collegamento.CREATO
    assert altro.read_bytes() == b"un altro programma"
    assert _icone(store) == ["Il sentiero delle dita (2).lnk", "Il sentiero delle dita.lnk"]


def test_se_windows_rifiuta_lo_dice_e_non_cade(store, monkeypatch):
    def rifiuta(_percorso, _id):
        raise PermissionError("cartella protetta")
    monkeypatch.setattr(collegamento, "_scrivi_collegamento", rifiuta)
    assert collegamento.crea() == collegamento.NON_RIUSCITO
    # Nemmeno una scrittura che "riesce" senza lasciare niente vale come fatta.
    monkeypatch.setattr(collegamento, "_scrivi_collegamento", lambda p, i: None)
    assert collegamento.crea() == collegamento.NON_RIUSCITO


def test_senza_desktop_non_riesce(store, monkeypatch):
    monkeypatch.setattr(percorsi_utente, "desktop_vero", lambda: None)
    assert not collegamento.presente()
    assert collegamento.crea() == collegamento.NON_RIUSCITO


@pytest.mark.skipif(os.name != "nt", reason="i collegamenti esistono solo su Windows")
def test_il_collegamento_vero_contiene_l_identificativo_dell_app(desktop):
    """Con le funzioni vere di Windows, su un'app che c'e' quasi sempre.

    Si salta SOLO se la Calcolatrice non c'e', e lo si chiede a Windows per
    un'altra strada: saltando a ogni errore, il codice rotto restava verde.
    """
    import ctypes

    ole32, lista = ctypes.WinDLL("ole32"), ctypes.c_void_p()
    acceso = ole32.CoInitializeEx(None, 2) in (0, 1)
    esito = ctypes.WinDLL("shell32").SHParseDisplayName(
        ctypes.c_wchar_p("shell:AppsFolder\\" + CALCOLATRICE), None,
        ctypes.byref(lista), 0, None)
    ole32.CoTaskMemFree(lista)
    if acceso:
        ole32.CoUninitialize()
    if esito != 0:
        pytest.skip("la Calcolatrice non e' installata")
    percorso = desktop / "prova.lnk"
    collegamento._scrivi_collegamento(percorso, CALCOLATRICE)
    assert collegamento._porta_all_app(percorso, CALCOLATRICE)
    assert not collegamento._porta_all_app(percorso, APP_STORE)


@pytest.mark.skipif(os.name != "nt", reason="i collegamenti esistono solo su Windows")
def test_un_app_che_non_esiste_non_lascia_file(desktop):
    percorso = desktop / "prova.lnk"
    with pytest.raises(OSError):
        collegamento._scrivi_collegamento(percorso, "Nessuno.Niente_0000000000000!App")
    assert not percorso.exists()


@pytest.mark.skipif(os.name != "nt", reason="solo su Windows")
def test_il_desktop_si_chiede_a_windows(tmp_path, monkeypatch):
    """Con OneDrive il desktop che si vede non e' %USERPROFILE%\\Desktop."""
    assert percorsi_utente._desktop_secondo_windows().is_dir()
    monkeypatch.delenv("SENTIERO_DATI")
    vero, falso = tmp_path / "OneDrive" / "Desktop", tmp_path / "Desktop"
    vero.mkdir(parents=True)
    falso.mkdir()
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(percorsi_utente, "_desktop_secondo_windows", lambda: vero)
    assert percorsi_utente.desktop_vero() == vero
    monkeypatch.setattr(percorsi_utente, "_desktop_secondo_windows", lambda: None)
    assert percorsi_utente.desktop_vero() == falso


# --- la domanda alla prima apertura -------------------------------------------
def test_da_sorgente_si_apre_la_home(desktop):
    assert isinstance(_app().scena_attiva, ScenaProfili)


def test_alla_prima_apertura_chiede_e_non_mette_niente(store):
    app = _app()
    assert isinstance(app.scena_attiva, ScenaIcona) and app.scena_attiva.pagina == "domanda"
    app.disegna()
    app.aggiorna(60.0)
    assert _icone(store) == []
    # Chiuso senza rispondere: la domanda non ha avuto risposta e torna.
    assert isinstance(_app().scena_attiva, ScenaIcona)


@pytest.mark.parametrize("tasto", [pygame.K_RETURN, pygame.K_SPACE, pygame.K_a])
def test_un_tasto_premuto_a_caso_non_e_un_si(store, tasto):
    app = _app()
    _premi(app, tasto, tasto)
    assert app.scena_attiva.pagina == "domanda" and _icone(store) == []


@pytest.mark.parametrize("tasto", [pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE])
def test_il_mouse_fermo_sul_si_non_basta(store, tasto):
    """All'apertura SDL manda da solo un MOUSEMOTION: se il puntatore sta sul Si',
    un Invio a caso non deve valere come scelta. Ne' dopo le frecce, se poi il
    mouse ha spostato il fuoco. Una freccia o un clic, invece, scelgono."""
    app = _app()
    (si, _), (no, _) = app.scena_attiva._zone(app.schermo.get_size())

    def passa(rect):
        app.gestisci_eventi([pygame.event.Event(pygame.MOUSEMOTION, pos=rect.center,
                                                rel=(1, 0), buttons=(0, 0, 0))])
    passa(si)
    assert app.scena_attiva.selezione == 0             # si illumina e si sente
    _premi(app, tasto)
    assert app.scena_attiva.pagina == "domanda" and _icone(store) == []
    _premi(app, pygame.K_RIGHT)
    passa(si)
    _premi(app, tasto)
    assert app.scena_attiva.pagina == "domanda" and _icone(store) == []
    passa(no)
    _premi(app, pygame.K_LEFT, tasto)
    assert app.scena_attiva.pagina == "creato"


def test_ogni_pagina_si_sente_oltre_che_vedersi(store, monkeypatch):
    """Domanda, esito, F1 e il tasto premuto senza scegliere: tutti con la loro clip."""
    dette = []
    app = _app()
    monkeypatch.setattr(app.suoni, "annuncia", lambda *slugs, **_: dette.extend(slugs))
    app.scena_attiva.entra()
    _premi(app, pygame.K_F1, pygame.K_RETURN)
    assert dette == [config.ICONA_PAGINE["domanda"][0]] * 3
    dette.clear()
    _premi(app, pygame.K_TAB, pygame.K_RETURN)
    assert dette == ["si", config.ICONA_PAGINE["creato"][0]]


def test_col_si_mette_l_icona_e_torna_alla_home(store):
    app = _app()
    _premi(app, pygame.K_TAB, pygame.K_RETURN)
    assert app.scena_attiva.pagina == "creato"
    assert _icone(store) == ["Il sentiero delle dita.lnk"]
    app.disegna()
    _premi(app, pygame.K_RETURN)
    assert isinstance(app.scena_attiva, ScenaProfili)
    assert isinstance(_app().scena_attiva, ScenaProfili)


@pytest.mark.parametrize("tasti", [(pygame.K_LEFT, pygame.K_RETURN),
                                   (pygame.K_TAB, pygame.K_TAB, pygame.K_SPACE),
                                   (pygame.K_ESCAPE,)])
def test_col_no_non_mette_niente_e_non_chiede_piu(store, tasti):
    app = _app()
    _premi(app, *tasti)
    assert isinstance(app.scena_attiva, ScenaProfili) and app.in_esecuzione
    assert _icone(store) == []
    assert impostazioni.carica().icona_chiesta is True
    assert isinstance(_app().scena_attiva, ScenaProfili)


def test_tolta_l_icona_dopo_un_si_non_si_richiede(store):
    app = _app()
    _premi(app, pygame.K_TAB, pygame.K_RETURN, pygame.K_RETURN)
    (store / "Il sentiero delle dita.lnk").unlink()
    assert isinstance(_app().scena_attiva, ScenaProfili)


def test_se_l_icona_c_e_gia_non_chiede(store):
    collegamento.crea()
    assert isinstance(_app().scena_attiva, ScenaProfili)


def test_se_non_riesce_il_programma_continua(store, monkeypatch):
    monkeypatch.setattr(collegamento, "_scrivi_collegamento", lambda p, i: None)
    app = _app()
    _premi(app, pygame.K_TAB, pygame.K_RETURN)
    assert app.scena_attiva.pagina == "non_riuscito"
    app.disegna()
    _premi(app, pygame.K_RETURN)
    assert isinstance(app.scena_attiva, ScenaProfili) and app.in_esecuzione


@pytest.mark.parametrize("pulsante,icone", [(0, 1), (1, 0)])
def test_col_mouse(store, pulsante, icone):
    app = _app()
    centro = app.scena_attiva._zone(app.schermo.get_size())[pulsante][0].center
    app.gestisci_eventi([pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=centro)])
    assert len(_icone(store)) == icone


# --- Impostazioni -> Icona sul desktop ----------------------------------------
def test_la_tessera_c_e_solo_nello_store(store, monkeypatch):
    app = _app()
    assert ScenaImpostazioni(app)._tessere == _VOCI + (_VOCE_ICONA,)
    monkeypatch.setattr(collegamento, "identificativo", lambda: None)
    assert ScenaImpostazioni(app)._tessere == _VOCI


def test_dalle_impostazioni_si_cambia_idea(store):
    app = _app()
    _premi(app, pygame.K_ESCAPE)                       # no, la prima volta
    hub = ScenaImpostazioni(app)
    app.push(hub)
    hub.pagina = hub._pagine() - 1
    hub._costruisci_voci()
    hub.selezione = hub.voci.index(("voce", _VOCE_ICONA))
    app.disegna()
    hub._attiva()
    assert app.scena_attiva.pagina == "domanda"
    _premi(app, pygame.K_TAB, pygame.K_RETURN, pygame.K_RETURN)
    assert app.scena_attiva is hub and len(_icone(store)) == 1
    hub._attiva()
    assert app.scena_attiva.pagina == "gia_presente"


# --- misure e clip ------------------------------------------------------------
@pytest.mark.parametrize("size", RISOLUZIONI)
@pytest.mark.parametrize("id_font", config.FONT_IDS)
def test_tutto_sta_nello_schermo_senza_toccarsi(store, size, id_font):
    app = _app(size)
    app.anteprima_font(id_font)
    scena = app.scena_attiva
    larghezza, altezza = size
    for pagina in config.ICONA_PAGINE:
        scena._mostra(pagina)
        titolo = scena.font_titolo(size)
        assert titolo.size(scena.titolo)[0] <= larghezza * 0.92
        corpo = app.font_corpo
        passo = int(corpo.get_height() * tema.INTERLINEA)
        prima = int(altezza * config.CENTRO_Y_RIGHE_ICONA)
        fine = prima + passo * (len(scena.righe) - 1) + corpo.get_height() // 2
        assert int(altezza * config.CENTRO_Y_TITOLO_ICONA) + titolo.get_height() // 2 \
            <= prima - corpo.get_height() // 2
        for riga in scena.righe:
            assert corpo.size(riga)[0] <= larghezza * 0.92
        for i, (rect, _) in enumerate(scena._zone(size)):
            assert fine <= rect.top and rect.bottom < altezza
            assert corpo.size(scena.pulsanti[i][1])[0] < rect.width
    hub = ScenaImpostazioni(app)
    tessera = hub._zone(size)[0][0]
    righe, font = hub.etichetta(tessera, _VOCE_ICONA[1])
    assert " ".join(righe) == _VOCE_ICONA[1]
    # Mai sotto il testo piu' piccolo dell'app: a 4:3, su una riga, ci finiva.
    assert font.get_height() >= app.font_piccolo.get_height()
    assert all(font.size(r)[0] < tessera.width for r in righe)
    if len(righe) > 1:
        blocco = font.get_height() * (1 + tema.INTERLINEA * (len(righe) - 1))
        centro = 1 - config.CENTRO_ETICHETTA_DUE_RIGHE_IMPOSTAZIONI
        disegno = config.CENTRO_CAMPIONE_DUE_RIGHE_IMPOSTAZIONI \
            + config.FRAZIONE_CAMPIONE_DUE_RIGHE_IMPOSTAZIONI / 2
        assert tessera.height * centro - blocco / 2 >= tessera.height * disegno
        assert tessera.height * centro + blocco / 2 < tessera.height - 3
    assert hub.etichetta(tessera, "Colori") == (["Colori"], app.font_corpo)


def test_ogni_clip_e_nel_manifesto_col_testo_a_schermo():
    righe = (config.RADICE / "scripts" / "voci_manifest.csv").read_text(
        encoding="utf-8").splitlines()
    testi = dict(r.split(";", 1) for r in righe if r)
    for slug, titolo, testo in config.ICONA_PAGINE.values():
        assert testi[slug] == " ".join((titolo,) + testo)
    assert testi[_VOCE_ICONA[2]] == _VOCE_ICONA[1]


def test_ogni_clip_e_registrata():
    """Una clip che manca non fa cadere niente: la schermata resta muta."""
    slugs = [p[0] for p in config.ICONA_PAGINE.values()] + [_VOCE_ICONA[2]]
    mancanti = [s for s in slugs if not (config.CARTELLA_AUDIO / "voce" / f"{s}.wav").is_file()]
    assert mancanti == []
