"""La quota dei tasti nuovi (`core/estrazione.py`, R10 del piano di ottobre 2026).

La stessa regola per giochi ed esercizio Tasti: meta' delle lettere, un quarto alla 15
(22 ottobre 2026).

Logica pura: niente pygame. La regola si prova sui numeri veri delle quindici
lezioni, perche' e' li' che il revisore aveva trovato il difetto (la @ alla
lezione 15, una su 88).
"""
import random

import pytest

import config
from core.estrazione import pesi_con_quota, quota_della_lezione
from core.lezioni import carica_lezioni

LEZIONI = carica_lezioni()


def _parte_dei_nuovi(popolazione, nuovi, pesi) -> float:
    return sum(p for c, p in zip(popolazione, pesi) if c in nuovi) / sum(pesi)


@pytest.mark.parametrize("numero", range(1, len(LEZIONI) + 1))
def test_i_tasti_nuovi_escono_almeno_la_quota(numero):
    popolazione = sorted(LEZIONI.caratteri_fino_a(numero))
    nuovi = LEZIONI.caratteri_nuovi(numero)
    quota = quota_della_lezione(numero)
    pesi = pesi_con_quota(popolazione, nuovi, quota)
    parte = _parte_dei_nuovi(popolazione, nuovi, pesi)
    assert parte >= quota - 1e-9, f"lezione {numero}: {parte:.3f}"


@pytest.mark.parametrize("numero", range(2, len(LEZIONI) + 1))
def test_la_parte_dei_nuovi_e_esattamente_la_quota(numero):
    """Su tutte le lezioni vere, dalla 2 alla 15."""
    popolazione = sorted(LEZIONI.caratteri_fino_a(numero))
    nuovi = LEZIONI.caratteri_nuovi(numero)
    quota = quota_della_lezione(numero)
    pesi = pesi_con_quota(popolazione, nuovi, quota)
    assert _parte_dei_nuovi(popolazione, nuovi, pesi) == pytest.approx(quota)



def test_la_quota_vale_anche_quando_i_nuovi_sono_gia_tanti():
    """Una quota e non un minimo: con 3 tasti nuovi su 4 la parte scende a meta'.
    Nessuna lezione di oggi oltre la 1 ha piu' di meta' dei tasti nuovi (la 7,
    la piu' ricca, ne ha 15 su 40), quindi il caso si costruisce a mano: se un
    giorno le lezioni cambiano, giochi e Tasti restano comunque alla quota."""
    pesi = pesi_con_quota(list("asdf"), set("sdf"), 0.5)
    assert _parte_dei_nuovi(list("asdf"), set("sdf"), pesi) == pytest.approx(0.5)


def test_i_nuovi_pesano_tutti_uguale_e_i_vecchi_tutti_uno():
    popolazione = sorted(LEZIONI.caratteri_fino_a(14))
    nuovi = LEZIONI.caratteri_nuovi(14)
    pesi = pesi_con_quota(popolazione, nuovi, config.QUOTA_TASTI_NUOVI)
    assert len({p for c, p in zip(popolazione, pesi) if c in nuovi}) == 1
    assert {p for c, p in zip(popolazione, pesi) if c not in nuovi} == {1.0}


def test_senza_nuovi_o_senza_vecchi_resta_uniforme():
    assert pesi_con_quota(list("asdf"), set(), 1 / 3) == [1.0] * 4
    assert pesi_con_quota(list("asdf"), set("asdf"), 1 / 3) == [1.0] * 4


def test_alla_lezione_15_la_chiocciola_esce_davvero_una_volta_su_quattro():
    """Il caso del revisore, contato estraendo: prima era 1 su 88."""
    popolazione = sorted(LEZIONI.caratteri_fino_a(15))
    assert LEZIONI.caratteri_nuovi(15) == {"@"}
    pesi = pesi_con_quota(popolazione, {"@"}, quota_della_lezione(15))
    rng = random.Random(15)
    uscite = rng.choices(popolazione, weights=pesi, k=3000)
    assert 0.22 < uscite.count("@") / 3000 < 0.28


def test_le_quote_decise_da_riccardo():
    """Fissate a mano, non ricavate da config: se qualcuno cambia la tabella
    senza volerlo, questo cade (22 ottobre 2026, dopo la prova a mano)."""
    for numero in range(2, 15):
        assert quota_della_lezione(numero) == 0.5, numero
    assert quota_della_lezione(15) == 0.25
