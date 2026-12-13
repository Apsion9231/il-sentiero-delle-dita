"""Test di core/tastiera.py e dati/tastiera_iso.json (geometria e serigrafie).

Il file dei dati e' la fonte unica di layout, serigrafie e diteggiatura: se una
riga non chiude a 15u la tastiera si disallinea in tutte e tre le scene, e se un
carattere delle lezioni non sta su nessun tasto l'esercizio lo propone senza poter
accendere niente.
"""
from core import tastiera
from core.lezioni import carica_lezioni

TASTIERA = tastiera.carica()


def test_tastiera_completa():
    assert len(TASTIERA.tasti) == 63
    assert TASTIERA.larghezza_u == 15.0
    assert TASTIERA.altezza_u == 5.0
    assert 0 < TASTIERA.frazione_lato < 1


def test_ogni_riga_chiude_a_quindici_unita_senza_buchi():
    for riga in range(5):
        tasti = sorted((t for t in TASTIERA.tasti if t.riga == riga), key=lambda t: t.x)
        assert tasti, f"riga {riga} vuota"
        assert tasti[0].x == 0, f"riga {riga} non parte da 0"
        for prima, dopo in zip(tasti, tasti[1:]):
            assert prima.x + prima.larghezza == dopo.x, \
                f"buco o sovrapposizione fra {prima.codice} e {dopo.codice}"
        ultimo = tasti[-1]
        assert ultimo.x + ultimo.larghezza == TASTIERA.larghezza_u, f"riga {riga} non chiude"


def test_stagger_iso():
    # Il layout precedente allineava tutte le righe a sinistra: la Z cadeva 1.87
    # lati-tasto a destra della A invece di 0.5, e la mappa spaziale che il
    # bambino si costruisce da questo pannello era sbagliata.
    assert TASTIERA.tasto("lett_q").x == 1.5
    assert TASTIERA.tasto("lett_a").x == 1.75
    assert TASTIERA.tasto("lett_z").x == 2.25


def test_ogni_tasto_bersagliabile_ha_un_dito():
    for tasto in TASTIERA.tasti:
        if tasto.bersagliabile:
            assert tasto.dito, f"{tasto.codice} e' un bersaglio senza dito"


def test_i_tasti_senza_dito_non_sono_bersagli():
    # Windows e menu stanno li' solo perche' la geometria torni: si disegnano in
    # COLORE_BLOCCATO e non si premono mai.
    senza = {t.codice for t in TASTIERA.tasti if t.dito is None}
    assert senza == {"win_sx", "win_dx", "menu"}
    assert not any(TASTIERA.tasto(c).bersagliabile for c in senza)


def test_tutti_i_caratteri_delle_lezioni_sono_digitabili():
    lezioni = carica_lezioni()
    mancanti = [c for c in lezioni.mappa_carattere_lezione if TASTIERA.cerca(c)[0] is None]
    assert not mancanti, f"caratteri senza tasto: {mancanti!r}"


def test_serigrafie_dei_tre_livelli():
    assert TASTIERA.cerca("q") == ("lett_q", None)
    assert TASTIERA.cerca("Q") == ("lett_q", tastiera.MOD_MAIUSC)
    assert TASTIERA.cerca("@") == ("o_grave", tastiera.MOD_ALTGR)
    assert TASTIERA.cerca("") == (None, None)
    # I tasti nuovi delle lezioni 53-62, che la vecchia tastiera non aveva.
    for carattere in ("\\", "<", ">", "€", "[", "]", "#"):
        assert TASTIERA.cerca(carattere)[0] is not None, carattere


def test_codici_di_fonde_maiuscola_e_minuscola():
    assert TASTIERA.codici_di("aA") == {"lett_a"}
    assert TASTIERA.codici_di("qwe") == {"lett_q", "lett_w", "lett_e"}


def test_combinazioni_altgr_coerenti_con_la_tastiera():
    combinazioni = tastiera.combinazioni_altgr()
    assert set(combinazioni) == {"@", "#", "[", "]", "€"}
    for carattere, voce in combinazioni.items():
        codice, modificatore = TASTIERA.cerca(carattere)
        assert modificatore == tastiera.MOD_ALTGR
        assert codice == voce["tasto"]
        assert TASTIERA.tasto(codice).dito == voce["dito_carattere"]
        # Alt Gr e' sempre del pollice destro; solo per '€' la lettera e' dell'altra
        # mano, quindi le altre quattro combinazioni impegnano due dita destre.
        assert voce["dito_modificatore"] == "pollice_dx"
        assert voce["stessa_mano"] == voce["dito_carattere"].endswith("_dx")
