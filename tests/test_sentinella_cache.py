"""Collaudo della sentinella delle chiavi di cache (`tests/sentinella_cache.py`)."""
import pytest

from tests.sentinella_cache import ChiaveDiCacheIncompleta, sorveglia
from ui import grafica


def _cache_giocattolo(chiave_completa: bool):
    """Una funzione con cache come `foglio`: il risultato dipende da `nome` e `lato`."""
    cache: dict = {}

    def disegna(nome, lato):
        chiave = (nome, lato) if chiave_completa else (nome,)
        if chiave not in cache:
            cache[chiave] = [nome, lato]
        return cache[chiave]

    return sorveglia(disegna, cache, lambda nome, lato: {"nome": nome, "lato": lato})


def test_la_sentinella_e_accesa_per_tutta_la_suite():
    """Se la fixture di conftest sparisse o cambiasse nome, la sentinella smetterebbe
    di proteggere in silenzio: e' lo stesso rischio della cartella dati finta."""
    assert hasattr(grafica.foglio, "sentinella_firme"), "grafica.foglio non passa dalla sentinella"
    from ui import widget_tastiera
    assert hasattr(widget_tastiera.corpi_serigrafie, "sentinella_firme"),         "widget_tastiera.corpi_serigrafie non passa dalla sentinella"


def test_la_sentinella_scopre_una_chiave_incompleta():
    disegna = _cache_giocattolo(chiave_completa=False)
    disegna("albero", 10)
    with pytest.raises(ChiaveDiCacheIncompleta, match=r"differiscono in: lato: 10 -> 20"):
        disegna("albero", 20)


def test_la_sentinella_tace_sulle_chiavi_complete():
    disegna = _cache_giocattolo(chiave_completa=True)
    assert disegna("albero", 10) is disegna("albero", 10)
    assert disegna("albero", 20) == ["albero", 20]
