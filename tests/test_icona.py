"""L'icona del programma (E1, pacchetto 1 del piano di ottobre 2026).

Un'icona sbagliata non fa cadere niente: l'exe si costruisce lo stesso col
serpentello di pygame, o con un file .ico che Windows non sa leggere e salta in
silenzio. Questi test guardano i tre punti in cui puo' succedere: il file .ico,
la finestra, gli spec.
"""
import importlib.util
import io
import re
import struct
from pathlib import Path

import pygame

import config
from main import App

RADICE = Path(__file__).resolve().parent.parent


def _voci_ico(dati: bytes) -> list[tuple[int, bytes]]:
    """Le immagini dentro un .ico, lette dal formato e non dallo script che
    l'ha scritto: se lo leggesse lui, un errore di formato passerebbe."""
    riservato, tipo, quante = struct.unpack_from("<HHH", dati, 0)
    assert (riservato, tipo) == (0, 1), "non e' un file .ico"
    voci = []
    for i in range(quante):
        larg, alt, _, _, piani, bit, lunghezza, posizione = struct.unpack_from(
            "<BBBBHHII", dati, 6 + 16 * i)
        assert (piani, bit) == (1, 32)
        assert larg == alt
        voci.append((larg or 256, dati[posizione:posizione + lunghezza]))
    return voci


def test_l_ico_ha_tutte_le_misure_e_si_legge():
    voci = _voci_ico((config.CARTELLA_ASSET / "icona.ico").read_bytes())
    assert [lato for lato, _ in voci] == [16, 24, 32, 48, 64, 256]
    for lato, contenuto in voci:
        immagine = pygame.image.load(io.BytesIO(contenuto), "icona.png")
        assert immagine.get_size() == (lato, lato)


def test_gli_angoli_sono_trasparenti_e_il_centro_no():
    """Gli angoli arrotondati li ritaglia lo script: senza, l'icona sarebbe un
    quadrato con quattro punte azzurre fuori dal bordo nero."""
    voci = dict(_voci_ico((config.CARTELLA_ASSET / "icona.ico").read_bytes()))
    grande = pygame.image.load(io.BytesIO(voci[256]), "icona.png")
    assert grande.get_at((0, 0)).a == 0
    assert grande.get_at((128, 128)).a == 255


def test_l_icona_e_quella_che_lo_script_fa_oggi():
    """Se cambia l'immagine di Gemini o lo script e nessuno rigenera, l'exe si
    porterebbe dietro l'icona vecchia."""
    percorso = RADICE / "scripts" / "genera_icona.py"
    spec = importlib.util.spec_from_file_location("genera_icona", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    pygame.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((1, 1))
    grande = modulo.icona_grande(pygame)
    attese = [(lato, modulo.png(pygame, pygame.transform.smoothscale(grande, (lato, lato))))
              for lato in modulo.MISURE_EXE]
    assert modulo.scrivi_ico(attese) == (config.CARTELLA_ASSET / "icona.ico").read_bytes(), (
        "assets/icona.ico non e' aggiornata: rilanciare scripts/genera_icona.py"
    )


def test_la_finestra_ha_l_icona_della_marmotta(monkeypatch):
    impostate = []
    vera = pygame.display.set_icon

    def registra(superficie):
        impostate.append(superficie.get_size())
        vera(superficie)

    monkeypatch.setattr(pygame.display, "set_icon", registra)
    App(schermo_intero=False, dimensione=(320, 240))
    assert impostate == [(64, 64)]


def test_i_due_spec_danno_l_icona_all_exe():
    for nome in ("sentiero-onefile.spec", "sentiero.spec"):
        testo = (RADICE / nome).read_text(encoding="utf-8")
        trovate = re.findall(r'^\s*icon="([^"]+)"', testo, re.MULTILINE)
        assert trovate == ["assets/icona.ico"], nome
        assert (RADICE / trovate[0]).is_file()
