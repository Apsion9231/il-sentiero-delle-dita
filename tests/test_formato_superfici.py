"""Ogni superficie che una schermata tiene in memoria e' nel formato dello schermo.

La trappola e' in CLAUDE.md: senza `convert_alpha()` ogni blit riconverte il
formato, e non fa cadere niente -- costa solo tempo, a ogni fotogramma. Qui c'e'
un controllo solo per tutte le schermate illustrate e tutti i giochi, invece di
uno per gioco.

La parte insidiosa, misurata il 15 ottobre 2026 (ipotesi H-0009 della biblioteca):
i pezzi di `grafica.foglio` passati da `ripulisci` o `con_fori` escono gia' nel
formato dello schermo, gli altri no -- portano il formato del rasterizzatore SVG,
con rosso e blu scambiati -- e `smoothscale` se lo porta dietro. Cosi' una
schermata puo' avere meta' dei disegni a posto e meta' no. Il caso trovato: le
marmotte (buca, abete e sole: un fotogramma 6,8 ms invece di 2,3 a 1920x1080),
le orme di "Scegli il gioco" e le tessere delle Impostazioni.

`grafica.foglio` non converte, ed e' giusto: senza uno schermo aperto
`convert_alpha` solleva un errore, e `foglio` si chiama anche senza schermo.
Converte chi tiene il pezzo scalato.
"""
import pygame
import pytest

from core import profili
from giochi import elenco
from main import App
from ui import avatar
from ui.scena_giochi import ScenaGiochi
from ui.scena_impostazioni import ScenaImpostazioni
from ui.scena_percorso import ScenaPercorso
from ui.scena_profili import ScenaProfili
from ui.scena_scelta_gioco import ScenaSceltaGioco

_SCHERMATE = {
    **{cls.__name__: (lambda app, cls=cls: cls(app, 7)) for cls in elenco._GIOCHI},
    "ScenaSceltaGioco": lambda app: ScenaSceltaGioco(app, 7),
    "ScenaImpostazioni": ScenaImpostazioni,
    "ScenaGiochi": ScenaGiochi,
    "ScenaPercorso": lambda app: ScenaPercorso(app, 7),
    "ScenaProfili": ScenaProfili,
}


@pytest.fixture(scope="module")
def app():
    app = App(schermo_intero=False, dimensione=(1280, 720))
    app.profilo_attivo = profili.Profilo(nome="RIC", avatar="marmotta")
    return app


def _superfici(oggetto, percorso, visti, trovate):
    """Tutte le superfici dentro `oggetto`, scendendo in dizionari, liste e tuple."""
    if id(oggetto) in visti:
        return
    visti.add(id(oggetto))
    if isinstance(oggetto, pygame.Surface):
        trovate.append((percorso, oggetto))
    elif isinstance(oggetto, dict):
        for k, v in oggetto.items():
            _superfici(v, f"{percorso}[{k!r}]", visti, trovate)
    elif isinstance(oggetto, (list, tuple)):
        for i, v in enumerate(oggetto):
            _superfici(v, f"{percorso}[{i}]", visti, trovate)


def _fuori_formato(trovate):
    giuste = pygame.Surface((1, 1), pygame.SRCALPHA).convert_alpha().get_masks()
    return [f"{p} {s.get_size()} maschere {s.get_masks()}" for p, s in trovate
            if s.get_flags() & pygame.SRCALPHA and s.get_masks() != giuste]


@pytest.mark.parametrize("nome", sorted(_SCHERMATE))
def test_le_superfici_in_memoria_sono_nel_formato_dello_schermo(app, nome):
    scena = _SCHERMATE[nome](app)
    app.push(scena)
    try:
        for _ in range(5):
            app.gestisci_eventi(pygame.event.get())
            app.aggiorna(1 / 60)
            app.disegna()
        trovate = []
        _superfici(vars(scena), nome, set(), trovate)
    finally:
        app.pop()
    assert trovate, f"{nome}: nessuna superficie trovata, il controllo non guarda niente"
    storte = _fuori_formato(trovate)
    assert not storte, f"{nome}: superfici in memoria senza convert_alpha:\n" + "\n".join(storte)


def test_gli_avatar_in_memoria_sono_nel_formato_dello_schermo(app):
    avatar._disegni(200)
    trovate = []
    _superfici(avatar._disegni_scalati, "avatar._disegni_scalati", set(), trovate)
    assert trovate
    assert not _fuori_formato(trovate)
