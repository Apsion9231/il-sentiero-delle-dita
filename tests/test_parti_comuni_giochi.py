"""Le parti comuni ai dieci minigiochi, provate sui dieci giochi VERI.

Il pacchetto 2 del piano di ottobre 2026 ha portato in `giochi/gioco_base.py`
cose che ogni gioco aveva scritto per conto suo. Il difetto da cui si parte e'
sempre lo stesso (vedi CLAUDE.md, "la logica di confronto e' scritta dieci
volte"): dieci copie divergono in silenzio. Qui ogni prova gira su tutti e dieci,
presi dall'elenco autorevole, cosi' un gioco nuovo entra da solo.
"""
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import random

import pygame
import pytest

import config
from core.impostazioni import Impostazioni
from core.lezioni import carica_lezioni
from giochi import elenco
from ui import tema

SCHERMO = (1280, 720)
CLASSI = [posto.classe for posto in elenco.GIOCHI if posto.esiste]


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    yield
    pygame.quit()
    tema.crea_font.cache_clear()


class SuoniFinti:
    """Registra gli annunci; tutto il resto del mixer non fa niente."""

    def __init__(self):
        self.annunci: list[tuple] = []

    def annuncia(self, *slugs, **kwargs):
        self.annunci.append(tuple(s for s in slugs if s))

    def durata_voce(self, *slugs):
        return 0.0

    def durata_evento(self, *slugs):
        return 0.0

    def __getattr__(self, nome):
        return lambda *a, **k: None


class AppFinta:
    def __init__(self):
        self.lezioni = carica_lezioni()
        self.suoni = SuoniFinti()
        self.schermo = pygame.Surface(SCHERMO)
        self.impostazioni = Impostazioni()
        self.impostazioni.velocita_gioco = "lento"
        self.profilo_attivo = None
        altezza = SCHERMO[1]
        self.font_titolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_TITOLO))
        self.font_corpo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_CORPO))
        self.font_piccolo = tema.crea_font(
            tema.px_da_frazione(altezza, config.FRAZIONE_FONT_PICCOLO))

    def salva_profilo_attivo(self) -> None:
        pass

    def pop(self) -> None:
        pass


def _gioco(classe, numero: int = 9):
    return classe(AppFinta(), numero)


def test_ci_sono_tutti_e_dieci():
    assert len(CLASSI) == config.TOTALE_GIOCHI


# --- R7: la velocita' scelta si sente ------------------------------------------
@pytest.mark.parametrize("classe", CLASSI, ids=lambda c: c.__name__)
@pytest.mark.parametrize("nome", ["medio", "veloce"])
def test_la_velocita_scelta_si_dice_a_voce(classe, nome):
    """Premendo Lento/Medio/Veloce la voce dice la velocita', in tutti e dieci.

    Nel lupo e in Silvia la riga era finita dopo un `return`, in Elena mancava:
    premendo i pulsanti non si sentiva niente.
    """
    g = _gioco(classe)
    g.app.suoni.annunci.clear()
    g._imposta_velocita(nome)
    assert (nome,) in g.app.suoni.annunci, (
        f"{classe.__name__}: '{nome}' non detto, annunci = {g.app.suoni.annunci}")
    assert g.app.impostazioni.velocita_gioco == nome


# --- R11: F1 ripete il bersaglio -----------------------------------------------
def _f1():
    return pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F1, mod=0, unicode="")


def _in_partita(g):
    """Il gioco nella sua fase di gioco, senza ancora un bersaglio a schermo."""
    g.fase = "cammino" if g.__class__.__name__ == "ZainoSilvia" else "gioca"


def _fai_comparire(g):
    """Fa comparire il bersaglio con la funzione VERA del gioco."""
    if hasattr(g, "_accendi_lettera"):          # pastore, parete
        g._accendi_lettera()
    elif g.__class__.__name__ == "ZainoSilvia":
        g._genera(g._campo(SCHERMO))
    else:
        g._genera()


@pytest.mark.parametrize("classe", CLASSI, ids=lambda c: c.__name__)
def test_f1_ridice_il_bersaglio_con_le_clip_di_quando_e_comparso(classe):
    """Come F1 nelle Frasi: se la voce si e' persa, il bambino non deve essere
    costretto a leggere. F1 dice esattamente cio' che e' stato detto quando il
    bersaglio e' comparso, maiuscola compresa."""
    g = _gioco(classe)
    _in_partita(g)
    _fai_comparire(g)
    comparso = g.app.suoni.annunci[-1]
    assert comparso, f"{classe.__name__}: il bersaglio e' comparso in silenzio"
    g.app.suoni.annunci.clear()
    g.gestisci_evento(_f1())
    assert g.app.suoni.annunci == [comparso], (
        f"{classe.__name__}: F1 ha detto {g.app.suoni.annunci}, alla comparsa {comparso}")


@pytest.mark.parametrize("classe", CLASSI, ids=lambda c: c.__name__)
def test_f1_senza_bersaglio_non_dice_niente_e_non_costa_niente(classe):
    g = _gioco(classe)
    _in_partita(g)
    vite = getattr(g, "vite", None)
    g.app.suoni.annunci.clear()
    g.gestisci_evento(_f1())
    assert g.app.suoni.annunci == []
    assert getattr(g, "vite", None) == vite


@pytest.mark.parametrize("classe", CLASSI, ids=lambda c: c.__name__)
def test_f1_non_e_un_errore(classe):
    """Col bersaglio a schermo F1 non toglie vite: non e' una battuta."""
    g = _gioco(classe)
    _in_partita(g)
    _fai_comparire(g)
    vite = getattr(g, "vite", None)
    g.gestisci_evento(_f1())
    assert getattr(g, "vite", None) == vite
    assert g.bersaglio() is not None or g.slugs_bersaglio(), "F1 ha tolto il bersaglio"


def test_nell_orso_f1_dice_la_mela_piu_bassa():
    """Con piu' mele in aria F1 dice quella che un tasto giusto prenderebbe."""
    classe = next(c for c in CLASSI if c.__name__ == "PranzoOrso")
    g = _gioco(classe)
    _in_partita(g)
    g._genera()
    g._genera()
    assert len(g.mele) == 2
    alta, bassa = g.mele
    alta.carattere, bassa.carattere = "a", "s"
    alta.t, bassa.t = 0.1, 0.6
    g.app.suoni.annunci.clear()
    g.gestisci_evento(_f1())
    assert g.app.suoni.annunci == [("let_s",)], g.app.suoni.annunci


# --- R10: i tasti nuovi escono piu' spesso --------------------------------------
_A_LETTERA = [c for c in CLASSI if c.__name__ != "ZainoSilvia"]


@pytest.mark.parametrize("classe", _A_LETTERA, ids=lambda c: c.__name__)
def test_alla_lezione_15_la_chiocciola_esce_una_volta_su_quattro(classe):
    """Il gioco vero, col suo pool vero: prima la @ era una lettera su 88, e
    nelle marmotte mancava in circa 6 partite su 10."""
    g = _gioco(classe, numero=15)
    random.seed(15)
    uscite = [g.estrai_carattere() for _ in range(1500)]
    assert 0.20 < uscite.count("@") / len(uscite) < 0.30
    assert set(uscite) <= set(g.pool)



@pytest.mark.parametrize("classe", _A_LETTERA, ids=lambda c: c.__name__)
@pytest.mark.parametrize("numero", [2, 9, 14])
def test_i_tasti_nuovi_sono_meta_delle_lettere(classe, numero):
    """Nel gioco vero: circa 5 lettere su 10 sono tasti nuovi (Riccardo, 22 ottobre)."""
    g = _gioco(classe, numero=numero)
    random.seed(numero)
    nuovi = g.app.lezioni.caratteri_nuovi(numero)
    uscite = [g.estrai_carattere() for _ in range(1500)]
    assert abs(sum(c in nuovi for c in uscite) / len(uscite) - 0.5) < 0.05


def test_nessun_gioco_pesca_piu_a_caso_dal_pool():
    """Ogni gioco a lettera passa da `estrai_carattere`: un `random.choice` sul
    pool tornerebbe a dare alla @ una lettera su 88, senza far cadere niente."""
    from pathlib import Path
    radice = Path(__file__).resolve().parent.parent
    colpevoli = [p.name for p in sorted((radice / "giochi").glob("*.py"))
                 if "random.choice(self.pool)" in p.read_text(encoding="utf-8")]
    assert colpevoli == []
    for classe in _A_LETTERA:
        modulo = radice / (classe.__module__.replace(".", "/") + ".py")
        assert "self.estrai_carattere()" in modulo.read_text(encoding="utf-8"), modulo.name


@pytest.mark.parametrize("classe", _A_LETTERA, ids=lambda c: c.__name__)
def test_la_lettera_che_compare_viene_da_estrai_carattere(classe, monkeypatch):
    """La funzione vera con cui ogni gioco fa comparire la lettera passa dalla
    quota: lo si vede dal bersaglio, che e' quello che `estrai_carattere` ha
    dato."""
    monkeypatch.setattr(classe, "estrai_carattere", lambda self: "@")
    g = _gioco(classe, numero=15)
    _in_partita(g)
    _fai_comparire(g)
    assert g.bersaglio() == "@"
