"""Test di core/punteggio.py (formula punti e soglie sblocchi, FASE-2 §5)."""
import config
from core import punteggio
from core.statistiche import Risultato


def test_giro_caratteri_perfetto():
    assert punteggio.punti_giro_caratteri(0) == config.PUNTI_GIRO_PERFETTO


def test_ogni_giro_finito_sblocca_le_frasi():
    """E14: 20 tasti giusti sbloccano, con qualunque numero di errori in mezzo.

    Prima un errore solo lasciava il giro a 47 punti, sotto la soglia.
    """
    tetto = punteggio.tetto_per_tipo("caratteri")
    for errori in (0, 1, 3, 20, 100):
        punti = punteggio.accumula(0, punteggio.punti_giro_caratteri(errori), tetto)
        assert punteggio.frasi_sbloccate(punti), errori


def test_giro_caratteri_mai_sotto_il_minimo():
    # Tanti errori: il punteggio non scende sotto PUNTI_MIN_GIRO.
    assert punteggio.punti_giro_caratteri(100) == config.PUNTI_MIN_GIRO


def test_frase_con_e_senza_errori():
    assert punteggio.punti_frase(2) == config.PUNTI_FRASE
    assert punteggio.punti_frase(0) == config.PUNTI_FRASE + config.BONUS_FRASE_PERFETTA


def test_punti_da_risultato_per_tipo():
    car = Risultato(tipo="caratteri", lezione=1, corretti=20, errori=1)
    fra = Risultato(tipo="frasi", lezione=1, corretti=10, errori=0, bpm=40.0)
    assert punteggio.punti_da_risultato(car) == punteggio.punti_giro_caratteri(1)
    assert punteggio.punti_da_risultato(fra) == punteggio.punti_frase(0)
    assert punteggio.punti_da_risultato(Risultato(tipo="ignoto", lezione=1, corretti=0, errori=0)) == 0


def test_accumula_non_supera_il_tetto():
    assert punteggio.accumula(0, 25) == 25
    assert punteggio.accumula(90, 25) == config.PUNTI_MAX_LEZIONE
    assert punteggio.accumula(config.PUNTI_MAX_LEZIONE, 10) == config.PUNTI_MAX_LEZIONE


def test_tetto_caratteri_si_ferma_alla_soglia_frasi():
    # Le lettere riempiono la barra solo fino a SOGLIA_FRASI...
    assert punteggio.tetto_per_tipo("caratteri") == config.SOGLIA_FRASI
    assert punteggio.accumula(config.SOGLIA_FRASI, 30, punteggio.tetto_per_tipo("caratteri")) == config.SOGLIA_FRASI
    # ...e se i punti sono gia' oltre (per frasi fatte), non li abbassano mai.
    assert punteggio.accumula(70, 30, punteggio.tetto_per_tipo("caratteri")) == 70
    # Le frasi arrivano fino al traguardo GIOCO e li' si fermano (barra piena
    # allo sblocco gioco, come i caratteri si fermano alla soglia frasi).
    assert punteggio.tetto_per_tipo("frasi") == config.SOGLIA_GIOCO
    assert punteggio.accumula(config.SOGLIA_GIOCO, 20, punteggio.tetto_per_tipo("frasi")) == config.SOGLIA_GIOCO


def test_soglie_sblocco():
    assert not punteggio.frasi_sbloccate(config.SOGLIA_FRASI - 1)
    assert punteggio.frasi_sbloccate(config.SOGLIA_FRASI)
    assert not punteggio.gioco_sbloccato(config.SOGLIA_GIOCO - 1)
    assert punteggio.gioco_sbloccato(config.SOGLIA_GIOCO)
    assert punteggio.lezione_completata(config.SOGLIA_GIOCO)
