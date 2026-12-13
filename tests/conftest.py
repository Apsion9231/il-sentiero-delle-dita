"""Protezione della cartella dati vera durante i test.

`core/percorsi_utente.py` prevede da sempre l'override `SENTIERO_DATI` "cosi' i test
non scrivono in %APPDATA% reale" -- ma nessuno lo impostava, e bastava un solo
`crea_profilo(...)` senza `cartella=tmp_path` perche' la suite creasse profili
veri sul computer dell'educatrice. E' successo il 16 agosto 2026 con due test del
quinto gioco: dodici profili "Ada" comparsi in "Profili salvati", che si
ripresentavano a ogni lancio della suite anche dopo averli cancellati a mano.

La convenzione "ogni test passa `cartella=tmp_path`" non basta come difesa: e' una
cosa da ricordarsi, e prima o poi qualcuno se ne dimentica -- il difetto non e'
stato scoperto da un test ma da Riccardo, guardando l'app. Qui l'override si mette
una volta per tutta la sessione, quindi il caso non si puo' piu' presentare
nemmeno per distrazione.

`autouse=True` e `scope="session"`: parte da solo, prima di qualunque test, e vale
per tutti i file.
"""
import os

import pytest


@pytest.fixture(scope="session", autouse=True)
def dati_utente_finti(tmp_path_factory):
    """Manda la cartella dati dell'app in una temporanea, per tutta la sessione."""
    finta = tmp_path_factory.mktemp("dati-app")
    precedente = os.environ.get("SENTIERO_DATI")
    os.environ["SENTIERO_DATI"] = str(finta)
    yield finta
    if precedente is None:
        os.environ.pop("SENTIERO_DATI", None)
    else:
        os.environ["SENTIERO_DATI"] = precedente


@pytest.fixture(scope="session", autouse=True)
def sentinella_chiavi_di_cache():
    """Per tutta la sessione, `grafica.foglio` e `widget_tastiera.corpi_serigrafie`
    passano dalla sentinella delle chiavi.

    Ogni test che disegna un'illustrazione controlla cosi', senza saperlo, che la
    chiave di cache distingua davvero le chiamate diverse: vedi
    `tests/sentinella_cache.py`. Tutti i chiamanti scrivono `grafica.foglio(...)`,
    quindi basta sostituire l'attributo del modulo.
    """
    from tests import sentinella_cache
    from ui import grafica, widget_tastiera

    vera = grafica.foglio
    grafica.foglio = sentinella_cache.sorveglia(
        vera, grafica._CACHE, sentinella_cache.firma_foglio, nome="grafica.foglio")
    # La chiama solo `_serigrafie`, per nome globale: basta sostituire l'attributo.
    veri_corpi = widget_tastiera.corpi_serigrafie
    widget_tastiera.corpi_serigrafie = sentinella_cache.sorveglia(
        veri_corpi, widget_tastiera._CORPI_TASTO, sentinella_cache.firma_corpi_serigrafie,
        nome="widget_tastiera.corpi_serigrafie")
    yield
    grafica.foglio = vera
    widget_tastiera.corpi_serigrafie = veri_corpi
