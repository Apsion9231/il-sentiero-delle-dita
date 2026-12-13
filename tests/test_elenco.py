"""Test dell'elenco dei minigiochi (`giochi/elenco.py`).

Ereditati da `tests/test_registro.py`, che e' andato in `archivio/` col ciclo
lezione -> gioco: la parte sul CICLO e' morta con lui, questa sull'ELENCO no --
l'elenco lo leggono la schermata di scelta, la pagina Record giochi e il
generatore del manifesto vocale.

Quello che si collauda qui e' cio' che NON farebbe cadere niente da solo: un
titolo riscritto a mano che diverge da quello del modulo, una chiave di record
ripetuta (due giochi che si sovrascrivono il record a vicenda), un elenco piu'
corto di `config.TOTALE_GIOCHI`, o un avatar che non esiste piu' -- che
`ui/avatar.py` non fa cadere, ripiega sulla marmotta, e allora due card diverse
mostrerebbero lo stesso animale senza che nessuno se ne accorga.
"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from core import profili
from giochi import elenco
from giochi.gioco_base import GiocoBase
from ui import avatar, scena_scelta_gioco, tema


@pytest.fixture(scope="module", autouse=True)
def _pygame_pronto():
    pygame.init()
    pygame.display.set_mode((8, 8))
    yield
    pygame.quit()
    tema.svuota_cache_font()  # vedi la nota in archivio/test_scena_crediti.py


def _esistenti():
    return [p for p in elenco.GIOCHI if p.esiste]


# --- la forma dell'elenco -----------------------------------------------------
def test_l_elenco_ha_tutti_i_posti_previsti():
    """Dieci posti sempre, anche finche' i giochi sono cinque."""
    assert len(elenco.GIOCHI) == config.TOTALE_GIOCHI


def test_i_giochi_che_esistono_stanno_in_testa():
    """Prima i giochi veri, poi i segnaposto: il sentiero non ha buchi in mezzo."""
    esiste = [p.esiste for p in elenco.GIOCHI]
    assert esiste == sorted(esiste, reverse=True)


def test_ogni_gioco_e_una_scena_di_gioco():
    assert _esistenti()
    for posto in _esistenti():
        assert issubclass(posto.classe, GiocoBase)


def test_i_nomi_si_derivano_dal_modulo_e_non_si_riscrivono():
    """Se qualcuno li ricopiasse qui, card e record potrebbero divergere."""
    for posto in _esistenti():
        modulo = sys.modules[posto.classe.__module__]
        assert posto.chiave == modulo.NOME_GIOCO
        assert posto.titolo == modulo.TITOLO_GIOCO
        assert posto.avatar == modulo.AVATAR_GIOCO


def test_i_posti_che_mancano_sono_segnaposto_numerati():
    """Tutto None tranne il titolo: niente record, niente disegno, niente clip."""
    for i, posto in enumerate(elenco.GIOCHI):
        if posto.esiste:
            continue
        assert posto.chiave is None
        assert posto.avatar is None
        assert posto.titolo == f"Gioco {i + 1}"


# --- le invarianti che proteggono i dati gia' sul disco -----------------------
def test_nessuna_chiave_di_record_ripetuta():
    """Due giochi con la stessa chiave si sovrascriverebbero il record a vicenda."""
    chiavi = [p.chiave for p in _esistenti()]
    assert len(set(chiavi)) == len(chiavi)


def test_la_chiave_del_primo_gioco_e_quella_storica():
    """`marmotte` e' la chiave sotto cui si rileggono i record di quando il gioco
    era uno solo (core/profili.py::GIOCO_STORICO): cambiarla azzererebbe i record
    gia' sul disco dell'educatrice."""
    assert elenco.GIOCHI[0].chiave == profili.GIOCO_STORICO


# --- gli avatar delle card ----------------------------------------------------
def test_ogni_gioco_ha_un_avatar_che_esiste():
    """Un id sconosciuto non fa cadere niente: `ui/avatar.py` ripiega sulla
    marmotta, e due card mostrerebbero lo stesso animale in silenzio."""
    for posto in _esistenti():
        assert posto.avatar in avatar.AVATAR_DISEGNI


def test_due_card_non_mostrano_lo_stesso_disegno():
    """Il disegno e' come si riconosce la card senza saper leggere: ripetuto,
    smetterebbe di dire quale gioco e'.

    Fino al quinto gioco bastava che gli AVATAR fossero tutti diversi. Dal sesto
    non basta piu': "Il pranzo dell'orso" e "Il salto del salmone" hanno lo
    stesso protagonista, e il secondo se la cava dichiarando `CARD_GIOCO` --
    un'illustrazione dedicata (il salmone) che la schermata disegna al posto
    dell'avatar. Quello che deve essere unico e' quindi cio' che si VEDE sulla
    card: la card dedicata se c'e', altrimenti l'avatar.
    """
    visti = [p.card or p.avatar for p in _esistenti()]
    assert len(set(visti)) == len(visti)


def test_una_card_dedicata_e_un_disegno_che_la_schermata_conosce():
    """Un nome sconosciuto non fa cadere niente: `_disegna_illustrazione_card`
    non trova il disegno, non disegna nulla e la card resta un pannello vuoto."""
    for posto in _esistenti():
        if posto.card is not None:
            assert posto.card in scena_scelta_gioco._CARD_DEDICATE
