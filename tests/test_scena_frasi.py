"""Test della schermata dell'esercizio Frasi rifatta in Fase 3.

Headless: SDL su driver fittizi, nessuna finestra. Non si verifica l'aspetto, ma
le tre cose che il rifacimento ha aggiunto e che si possono rompere in silenzio:
quale tasto si accende per il token atteso (spazio e INVIO compresi), che il corpo
del carattere scelto per la frase stia davvero nella sua fascia a ogni
risoluzione, e che la barra del progresso avanzi anche sugli SPAZI -- dove non c'e'
nessun glifo da colorare e la barra e' l'unico segnale.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from audio.suoni import slug_frase
from core import dita, impostazioni
from core.lezioni import Lezione, Lezioni, carica_lezioni
from ui import tema, widget
from ui.scena_frasi import ScenaFrasi

RISOLUZIONI = [(1920, 1080), (1280, 720)]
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
    """Registra cosa sarebbe stato suonato, invece di suonarlo."""

    def __init__(self):
        self.annunci: list[str] = []
        self.eventi: list[str] = []

    def annuncia(self, *slugs: str, fallback: str | None = None,
                 antirimbalzo: float = 0.0, protetta: bool = False,
                 cede: bool = False) -> None:
        self.annunci.extend(slugs)

    def riproduci(self, evento: str) -> None:
        self.eventi.append(evento)


class AppFinta:
    """Il minimo che ScenaFrasi si aspetta dall'App per costruirsi."""

    def __init__(self, lezioni: Lezioni):
        self.lezioni = lezioni
        self.ultima_frase: dict[int, str] = {}
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(SCHERMO)
        self.profilo_attivo = None  # niente punti: qui si collauda la scena


def scena(*frasi: str) -> ScenaFrasi:
    lezioni = Lezioni([Lezione(numero=1, tasti_introdotti="", frasi=tuple(frasi))])
    return ScenaFrasi(AppFinta(lezioni), 1)


# --- tasti da accendere -------------------------------------------------------
def test_bersaglio_di_una_lettera():
    s = scena("fa")
    assert s._bersagli() == ("lett_f", frozenset())


def test_maiuscola_accende_anche_il_maiusc_della_mano_opposta():
    # La F e' dell'indice SINISTRO, quindi il MAIUSC e' quello di destra.
    s = scena("Fa")
    bersaglio, altri = s._bersagli()
    assert bersaglio == "lett_f"
    assert altri == {dita.TASTO_MAIUSC_DX}


def test_lo_spazio_accende_la_barra_spaziatrice():
    s = scena("a b")
    s.motore.premi_carattere("a")
    assert s._bersagli() == (dita.TASTO_SPAZIO, frozenset())


def test_il_token_invio_accende_tutte_e_due_le_meta_dell_invio():
    # Il token INVIO non e' un carattere: si prende per codice di tasto. E l'INVIO
    # ISO e' a L, cioe' due tasti nei dati: accenderne uno illuminerebbe mezzo tasto.
    # I codici si chiedono alla tastiera in uso perche' cambiano con la geometria.
    bersaglio, *altre_meta = dita.tasti_invio()
    assert len(altre_meta) == 1, "la geometria ISO ha l'INVIO a L, cioe' due tasti"
    s = scena("a" + config.SIMBOLO_INVIO + "b")
    s.motore.premi_carattere("a")
    assert s._bersagli() == (bersaglio, set(altre_meta))


def test_a_frase_completata_la_tastiera_e_spenta():
    s = scena("a")
    s.motore.premi_carattere("a")
    assert s._bersagli() == (None, frozenset())


# --- comandi: cambio frase, ripeti, INVIO ------------------------------------
def _tasto(codice) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, key=codice, mod=0, unicode="", scancode=0)


@pytest.mark.parametrize("avanti,indietro", [
    (pygame.K_RIGHT, pygame.K_LEFT),
    (pygame.K_DOWN, pygame.K_UP),
    (pygame.K_PAGEDOWN, pygame.K_PAGEUP),
])
def test_le_frecce_cambiano_frase_e_la_rileggono(avanti, indietro):
    s = scena("as", "df")
    s.app.suoni.annunci.clear()
    s.gestisci_evento(_tasto(avanti))
    assert s.motore.indice_frase == 1
    assert s.app.suoni.annunci == [slug_frase(s.motore.frase_testo)]
    s.gestisci_evento(_tasto(indietro))
    assert s.motore.indice_frase == 0


def test_in_fondo_all_elenco_il_tasto_non_resta_muto():
    # Il silenzio si legge come "il tasto non funziona".
    s = scena("as")
    s.gestisci_evento(_tasto(pygame.K_RIGHT))
    assert s.motore.indice_frase == 0
    assert s.app.suoni.eventi[-1] == "elemento_bloccato"


def test_f1_ripete_la_lettura_della_frase():
    s = scena("as")
    s.app.suoni.annunci.clear()
    s.gestisci_evento(_tasto(pygame.K_F1))
    assert s.app.suoni.annunci == [slug_frase("as")]


def _rect_comando(s, indice):
    return dict((i, r) for r, i in s._zone_comandi(SCHERMO))[indice]


def _clic(pos):
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)


def test_il_clic_sul_pulsante_ripete_la_lettura():
    s = scena("as")
    s.app.suoni.annunci.clear()
    s.gestisci_evento(_clic(_rect_comando(s, 1).center))
    assert s.app.suoni.annunci == [slug_frase("as")]
    # Fuori dai pulsanti il clic non fa niente.
    s.app.suoni.annunci.clear()
    s.gestisci_evento(_clic((1, 1)))
    assert s.app.suoni.annunci == []


# --- i due pulsanti in fondo (23 agosto 2026) --------------------------------
def test_il_clic_sul_pulsante_cambia_frase():
    """Prima si poteva cambiare frase SOLO da tastiera (richiesta 3)."""
    s = scena("as", "df")
    s.gestisci_evento(_clic(_rect_comando(s, 0).center))
    assert s.motore.indice_frase == 1


def test_i_due_pulsanti_non_si_sovrappongono():
    for size in RISOLUZIONI + [SCHERMO]:
        s = scena("as")
        cambia, ripeti = (r for r, _ in s._zone_comandi(size))
        assert not cambia.colliderect(ripeti), size
        assert pygame.Rect(0, 0, *size).contains(cambia), size
        assert pygame.Rect(0, 0, *size).contains(ripeti), size


def test_il_tab_scorre_i_pulsanti_e_poi_esce():
    s = scena("as")
    assert s._focus_comando == -1 and not s.al_confine()
    s.gestisci_evento(_tasto(pygame.K_TAB))
    assert s._focus_comando == 0, "primo TAB: Cambia frase"
    assert not s.al_confine(), "non e' ancora l'ultimo"
    s.gestisci_evento(_tasto(pygame.K_TAB))
    assert s._focus_comando == 1, "secondo TAB: Ripeti frase"
    assert s.al_confine(), "dal terzo TAB si esce verso Indietro"
    # Rientrando da Indietro si riparte dal primo.
    s.assumi_focus()
    assert s._focus_comando == 0


def test_ogni_pulsante_si_annuncia_al_focus():
    s = scena("as")
    for indice, slug in enumerate(("cambia_frase", "ripeti_frase")):
        s.app.suoni.annunci.clear()
        s.gestisci_evento(_tasto(pygame.K_TAB))
        assert s.app.suoni.annunci == [slug], indice


def test_il_mouse_toglie_il_focus_da_tastiera():
    s = scena("as")
    s.gestisci_evento(_tasto(pygame.K_TAB))
    s.gestisci_evento(pygame.event.Event(pygame.MOUSEMOTION, pos=(1, 1), rel=(0, 0), buttons=(0, 0, 0)))
    assert s._focus_comando == -1 and s._hover_comando == -1


def test_l_hover_annuncia_una_volta_sola():
    """Il puntatore fermo genera piu' MOUSEMOTION: la voce non deve ripartire."""
    s = scena("as")
    centro = _rect_comando(s, 0).center
    s.app.suoni.annunci.clear()
    for _ in range(3):
        s.gestisci_evento(pygame.event.Event(
            pygame.MOUSEMOTION, pos=centro, rel=(0, 0), buttons=(0, 0, 0)))
    assert s.app.suoni.annunci == ["cambia_frase"]


def test_col_focus_su_un_pulsante_invio_non_scrive():
    """Invio col focus attivo attiva il pulsante, non il token INVIO."""
    s = scena("a" + config.SIMBOLO_INVIO + "b")
    s.motore.premi_carattere("a")
    s.gestisci_evento(_tasto(pygame.K_TAB))  # focus su Cambia frase
    s.gestisci_evento(_tasto(pygame.K_RETURN))
    assert s.motore.posizione == 1, "il cursore non deve avanzare"


def test_invio_avanza_sulle_frasi_col_simbolo():
    s = scena("a" + config.SIMBOLO_INVIO + "b")
    s.motore.premi_carattere("a")
    s.gestisci_evento(_tasto(pygame.K_RETURN))
    assert s.motore.posizione == 2, "l'INVIO deve valere come token"


def test_la_legenda_dell_invio_compare_solo_quando_serve():
    con = scena("a" + config.SIMBOLO_INVIO + "b")._indicazioni()
    senza = scena("ab")._indicazioni()
    assert any("Invio" in p for p in con)
    assert senza == []


# --- fine frase (23 agosto 2026) ---------------------------------------------
def _completa(s: ScenaFrasi) -> None:
    for carattere in s.motore.frase_testo:
        s.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=carattere))


def test_a_fine_frase_la_frase_non_si_rilegge():
    """Era una ripetizione che non serviva a niente (richiesta 3)."""
    s = scena("as")
    s.app.suoni.annunci.clear()
    _completa(s)
    assert s.fase == "riepilogo"
    assert slug_frase("as") not in s.app.suoni.annunci
    assert s.app.suoni.annunci == ["frase_completata"]


def test_senza_sblocco_il_titolo_resta_frase_completata():
    s = scena("as")
    _completa(s)
    assert s._titolo_riepilogo() == "Frase completata!"


@pytest.mark.parametrize("sblocco,slug", [
    ("gioco", "sbloccato_gioco"),
    ("frasi", "sbloccato_frasi"),
])
def test_lo_sblocco_si_annuncia_in_coda_a_ottimo_lavoro(sblocco, slug):
    """Due clip e basta: il canale voce ne accoda una sola in piu'."""
    s = scena("as")
    s.sblocco = sblocco
    s.app.suoni.annunci.clear()
    s._annuncia_fine()
    assert s.app.suoni.annunci == ["ottimo_lavoro", slug]
    assert s._titolo_riepilogo() == "Ottimo lavoro!"


def test_prosegui_e_indietro_si_leggono_a_voce():
    """Non venivano letti ne' col mouse ne' col TAB (richieste 3 e 6)."""
    s = scena("as", "df")
    _completa(s)
    assert s._voci_riepilogo() == ["Prosegui", "Indietro"]
    s.app.suoni.annunci.clear()
    s.gestisci_evento(_tasto(pygame.K_TAB))
    assert s.app.suoni.annunci == ["indietro"]
    # ... e col mouse, che prima cambiava la selezione in silenzio.
    rect = dict((i, r) for r, i in s._zone_riepilogo(SCHERMO))[0]
    s.app.suoni.annunci.clear()
    s.gestisci_evento(pygame.event.Event(
        pygame.MOUSEMOTION, pos=rect.center, rel=(0, 0), buttons=(0, 0, 0)))
    assert s.app.suoni.annunci == ["prosegui"]


def test_sul_riepilogo_sparisce_l_indietro_globale():
    """Ce n'e' gia' uno grande al centro: due confondono (richiesta 3)."""
    s = scena("as")
    assert s.mostra_indietro()
    _completa(s)
    assert not s.mostra_indietro()


# --- corpo del carattere adattivo --------------------------------------------
# Il corpo massimo fino al 23 ottobre 2026 (E4 del piano di ottobre l'ha alzato):
# la promessa fatta all'educatrice e' che nessuna frase torni piu' piccola di cosi'.
FRAZIONE_FONT_FRASE_PRIMA = 0.115
# Quante frasi del corpus possono scendere sotto il massimo per stare su una riga.
# Oggi e' UNA ("Hai ragione: la salita e' dura."): la soglia lascia un po' di
# margine a un ritocco del corpus, ma intercetta un corpus riscritto lungo.
FRASI_RIDOTTE_MAX = 5
# La promessa qui sopra vale per LIBERATION, il carattere di default (decisione
# di Riccardo, 24 ottobre 2026, quando sono entrati Luciole e DejaVu Sans): i due
# caratteri nuovi sono piu' larghi (+13 % e +18 % su una frase), e chi li sceglie
# accetta che qualche frase lunga scenda un poco. Misurato quel giorno sulle 492
# frasi: Luciole ne rimpicciolisce 7 e una scende al 94 % del corpo di prima,
# DejaVu ne rimpicciolisce 12 e tre scendono, la peggiore all'89 %. I due numeri
# qui sotto lasciano un po' d'aria a quelle misure e intercettano lo stesso un
# corpus riscritto lungo.
FRASI_RIDOTTE_MAX_ALTRI = 15
CORPO_MINIMO_ALTRI = 0.85      # rispetto al corpo massimo di prima


@pytest.fixture(params=sorted(config.FONT_DISPONIBILI))
def font_scelto(request):
    """Ogni carattere che l'educatrice puo' scegliere, poi di nuovo quello di prima."""
    prima = tema.FONT_CORRENTE
    tema.applica_font(request.param)
    yield request.param
    tema.applica_font(prima)


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_ogni_frase_del_corpus_sta_su_una_riga(size, font_scelto):
    """L'invariante che rende permanente la richiesta 1 dell'educatrice.

    Andando avanti con le lezioni le frasi si allungavano: andavano a capo, o il
    corpo adattivo le rimpiccioliva, e il bambino non le leggeva piu'. Dal 23
    agosto 2026 OGNI frase sta su UNA riga; dal 23 ottobre il corpo massimo e'
    piu' grande (E4), e le poche frasi che al massimo non ci stanno scendono
    quanto basta -- mai sotto il massimo di prima. Qui si controlla sul corpus
    vero, non a campione, e con ogni carattere selezionabile: una frase lunga
    aggiunta domani si fa scoprire subito. Il "mai sotto il massimo di prima"
    vale per il carattere di default; per gli altri, piu' larghi, c'e' un
    pavimento misurato (vedi `CORPO_MINIMO_ALTRI`).

    La misura e' la stessa che usa il disegno -- somma per GLIFO, come
    widget.righe_frase -- e non font.size(frase), che senza kerning da' un numero
    piu' piccolo e lascerebbe passare frasi che poi sforano.
    """
    lezioni = carica_lezioni()
    rect = widget.riquadro(config.RIQUADRO_FRASE_FRASI, size)
    massimo = tema.crea_font(
        tema.px_da_frazione(size[1], config.FRAZIONE_FONT_FRASE_MAX)).get_height()
    prima = tema.crea_font(
        tema.px_da_frazione(size[1], FRAZIONE_FONT_FRASE_PRIMA)).get_height()
    ridotte = []
    for numero in lezioni.numeri:
        s = ScenaFrasi(AppFinta(lezioni), numero)
        for _ in range(s.motore.numero_frasi):
            font = s._font_frase(size)
            glifi = s._glifi_frase()
            dove = f"lezione {numero}: {s.motore.frase_testo!r}"
            assert len(widget.righe_frase(glifi, font, rect.width)) == 1, (
                f"{dove} va a capo")
            larghezza = sum(font.size(g)[0] for g, _ in glifi)
            assert larghezza <= rect.width, f"{dove} sfora la fascia"
            if font_scelto == impostazioni.FONT_DEFAULT:
                assert font.get_height() >= prima, f"{dove} e' piu' piccola di prima"
            else:
                assert font.get_height() >= prima * CORPO_MINIMO_ALTRI, (
                    f"{dove} scende sotto il pavimento degli altri caratteri")
            if font.get_height() < massimo:
                ridotte.append(dove)
            if not s.motore.prossima_frase():
                break
    tetto = FRASI_RIDOTTE_MAX if font_scelto == impostazioni.FONT_DEFAULT else FRASI_RIDOTTE_MAX_ALTRI
    assert len(ridotte) <= tetto, ridotte


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_la_fascia_tiene_una_riga_al_massimo_con_ogni_carattere(size, font_scelto):
    """La fascia e' alta UNA riga: se un carattere piu' alto non ci stesse, il
    ciclo di riduzione lo rimpicciolirebbe per l'altezza anche sulle frasi corte."""
    rect = widget.riquadro(config.RIQUADRO_FRASE_FRASI, size)
    font = tema.crea_font(tema.px_da_frazione(size[1], config.FRAZIONE_FONT_FRASE_MAX))
    assert widget.altezza_frase([("a", (0, 0, 0))], font, rect.width) <= rect.height


@pytest.mark.parametrize("size", [(1024, 768), (1440, 1080)])
def test_a_4_3_ogni_frase_sta_nella_fascia(size):
    """A 4:3 la fascia e' stretta e il ciclo di riduzione lavora davvero: nessuna
    frase deve uscire dalla fascia, ne' in largo ne' in alto."""
    lezioni = carica_lezioni()
    rect = widget.riquadro(config.RIQUADRO_FRASE_FRASI, size)
    for numero in lezioni.numeri:
        s = ScenaFrasi(AppFinta(lezioni), numero)
        for _ in range(s.motore.numero_frasi):
            font = s._font_frase(size)
            glifi = s._glifi_frase()
            dove = f"lezione {numero}: {s.motore.frase_testo!r}"
            assert widget.altezza_frase(glifi, font, rect.width) <= rect.height, dove
            for riga in widget.righe_frase(glifi, font, rect.width):
                for parola in riga:
                    assert sum(font.size(g)[0] for g, _ in parola) <= rect.width, dove
            if not s.motore.prossima_frase():
                break


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_frase_e_tastiera_piu_grandi_di_prima(size):
    """E4 + E18: tutte e due crescono, misurate insieme. Prima: corpo 0.115,
    tastiera nella fascia (0.03, 0.425, 0.94, 0.450), tasto da 84 / 56 px."""
    from ui.widget_tastiera import TastieraVirtuale

    assert config.FRAZIONE_FONT_FRASE_MAX >= FRAZIONE_FONT_FRASE_PRIMA * 1.15
    tastiera = TastieraVirtuale()
    prima = tastiera.passo(widget.riquadro((0.03, 0.425, 0.94, 0.450), size))
    ora = tastiera.passo(widget.riquadro(config.RIQUADRO_TASTIERA_FRASI, size))
    assert ora >= prima * 1.15


@pytest.mark.parametrize("size", RISOLUZIONI + [(1024, 768)])
def test_frase_tastiera_e_pulsanti_non_si_toccano(size):
    from ui.widget_tastiera import TastieraVirtuale

    frase = widget.riquadro(config.RIQUADRO_FRASE_FRASI, size)
    tasti = TastieraVirtuale().rettangoli(widget.riquadro(config.RIQUADRO_TASTIERA_FRASI, size))
    alto = min(r.top for r in tasti.values())
    basso = max(r.bottom for r in tasti.values())
    pulsanti = widget.riquadro(config.RIQUADRO_CAMBIA_FRASI, size)
    assert frase.bottom <= alto, "la tastiera sale sulla frase"
    assert basso < pulsanti.top, "la tastiera scende sui pulsanti"
    assert max(r.right for r in tasti.values()) <= size[0]
    assert min(r.left for r in tasti.values()) >= 0


@pytest.mark.parametrize("size", RISOLUZIONI)
def test_una_frase_corta_prende_il_corpo_massimo(size):
    s = scena("la falla")
    px_max = tema.px_da_frazione(size[1], config.FRAZIONE_FONT_FRASE_MAX)
    assert s._font_frase(size).get_height() == tema.crea_font(px_max).get_height()


def test_il_corpo_si_ricalcola_al_cambio_di_frase():
    """Se il memo non si invalidasse, le due frasi avrebbero lo stesso corpo."""
    size = (1920, 1080)
    corta, lunga = "la falla", "la falla di dodi con la sella di dado e la fase della falda"
    s = scena(corta, lunga)  # la scena mescola le frasi: l'ordine non e' noto
    misure = {}
    for _ in range(2):
        misure[s.motore.frase_testo] = s._font_frase(size).get_height()
        s.motore.prossima_frase()
    assert misure[lunga] < misure[corta]


# --- barra del progresso ------------------------------------------------------
def _pixel_barra(glifi, font, digitati: int) -> int:
    """Pixel di COLORE_DIGITATO su una superficie dove i glifi sono primari.

    I glifi sono tutti nel colore primario, quindi il colore "digitato" a schermo
    resta solo quello della barra: contarlo misura la barra e nient'altro.
    """
    superficie = pygame.Surface((1200, 400))
    superficie.fill(tema.COLORE_SFONDO)
    widget.disegna_frase(superficie, glifi, font, 600, 200, 1100,
                         digitati=digitati, colore_barra=tema.COLORE_DIGITATO)
    return pygame.mask.from_threshold(
        superficie, tema.COLORE_DIGITATO, (1, 1, 1, 255),
    ).count()


def test_la_barra_avanza_anche_sugli_spazi():
    font = tema.crea_font(60)
    glifi = [(c, tema.COLORE_PRIMARIO) for c in "as df"]
    niente = _pixel_barra(glifi, font, 0)
    due_lettere = _pixel_barra(glifi, font, 2)
    con_spazio = _pixel_barra(glifi, font, 3)
    tutto = _pixel_barra(glifi, font, len(glifi))
    assert niente == 0, "senza glifi digitati non si disegna nessuna barra"
    # Lo spazio non ha glifo: se la barra non crescesse, il bambino non avrebbe
    # alcun segnale di averlo battuto.
    assert 0 < due_lettere < con_spazio < tutto


def test_senza_colore_barra_non_si_disegna_niente():
    font = tema.crea_font(60)
    glifi = [(c, tema.COLORE_PRIMARIO) for c in "as df"]
    superficie = pygame.Surface((1200, 400))
    superficie.fill(tema.COLORE_SFONDO)
    widget.disegna_frase(superficie, glifi, font, 600, 200, 1100, digitati=len(glifi))
    assert not any(
        superficie.get_at((x, y))[:3] == tema.COLORE_DIGITATO
        for x in range(0, 1200, 3) for y in range(0, 400, 3)
    )


# --- un evento con piu' caratteri (R17 del piano di ottobre 2026) -------------
def test_un_evento_con_piu_caratteri_accredita_la_frase_una_volta():
    """I caratteri dopo la fine della frase rientravano nel ramo di fine."""
    s = scena("as")
    accrediti = []
    s._accredita_punti = lambda: accrediti.append(1)
    s.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    s.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="sxy"))
    assert s.fase == "riepilogo"
    assert accrediti == [1]


# --- la barra spaziatrice sui pulsanti (R2 del piano di ottobre 2026) ---------
def _barra_spaziatrice(s: ScenaFrasi) -> None:
    """Come la manda pygame: prima il tasto, poi lo spazio come testo."""
    s.gestisci_evento(_tasto(pygame.K_SPACE))
    s.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))


def test_prosegui_con_la_barra_non_parte_con_un_errore():
    s = scena("as", "df")
    _completa(s)
    _barra_spaziatrice(s)  # "Prosegui" e' selezionato
    assert s.fase == "gioca" and s.motore.indice_frase == 1
    assert s.motore.errori == 0 and s.motore.posizione == 0


def test_ripeti_con_la_barra_non_scrive_lo_spazio_della_frase():
    """Lo spazio atteso dalla frase non si prende gratis premendo un pulsante."""
    s = scena("a s")
    s.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text="a"))
    s.gestisci_evento(_tasto(pygame.K_TAB))
    s.gestisci_evento(_tasto(pygame.K_TAB))  # focus su Ripeti frase
    _barra_spaziatrice(s)
    assert s.motore.posizione == 1 and s.motore.errori == 0
    # Lo spazio battuto davvero, dopo, conta.
    s.gestisci_evento(pygame.event.Event(pygame.TEXTINPUT, text=" "))
    assert s.motore.posizione == 2
