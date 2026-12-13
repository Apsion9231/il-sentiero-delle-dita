"""Test di core/dita.py: quale dito preme cosa, e con quale modificatore.

Dalla Fase 3 la diteggiatura non viene piu' da dati/dita.json ma dai tasti di
dati/tastiera_iso.json: qui si verifica che i due strati combacino, cioe' che il
tasto su cui un dito riposa sia proprio un tasto assegnato a quel dito.
"""
import string

import pytest

from core import dita
from core.lezioni import carica_lezioni


def test_ancoraggi_noti_della_dattilografia():
    assert dita.dito_di("f") == "indice_sx"
    assert dita.dito_di("j") == "indice_dx"
    assert dita.dito_di("a") == "mignolo_sx"
    assert dita.dito_di(" ") == "pollice_dx"


def test_tutte_le_lettere_italiane_hanno_un_dito():
    for lettera in string.ascii_lowercase:
        assert dita.dito_di(lettera) is not None, f"manca la lettera {lettera!r}"


def test_dito_di_maiuscola_e_quello_della_minuscola():
    assert dita.dito_di("F") == dita.dito_di("f")


def test_dito_di_sconosciuto():
    assert dita.dito_di("—") is None   # trattino lungo: non sta su nessun tasto
    assert dita.dito_di("") is None


def test_nome_dito_leggibile():
    assert dita.nome_dito("indice_sx") == "indice sinistro"
    assert dita.nome_dito("pollice_dx") == "pollice destro"
    assert dita.nome_dito("ignoto") == "ignoto"  # fallback sull'id


def test_tasto_e_modificatore():
    assert dita.tasto_e_modificatore("f") == ("lett_f", None)
    assert dita.tasto_e_modificatore("A") == ("lett_a", "maiusc")
    assert dita.tasto_e_modificatore("é") == ("e_grave", "maiusc")
    assert dita.tasto_e_modificatore("?") == ("apostrofo", "maiusc")
    assert dita.tasto_e_modificatore("@") == ("o_grave", "altgr")
    assert dita.tasto_e_modificatore("") == (None, None)


# --- posizione di riposo (Fase 3, mani sulla tastiera) ------------------------

def test_ogni_dito_ha_un_tasto_di_riposo_coerente():
    from core import tastiera

    assert set(dita.TASTO_RIPOSO) == set(dita.NOMI_DITA)
    for id_dito, codice in dita.TASTO_RIPOSO.items():
        tasto = tastiera.carica().tasto(codice)
        assert tasto is not None, id_dito
        if id_dito.startswith("pollice"):
            # I due pollici riposano tutti e due sulla barra spaziatrice: nei dati
            # la barra e' assegnata al destro, che e' quello che la batte.
            assert codice == "spazio"
        else:
            # Per le altre dita il tasto di riposo dev'essere assegnato proprio a
            # quel dito, o le mani si ancorerebbero alla colonna sbagliata.
            assert tasto.dito == id_dito, id_dito


def test_i_pollici_riposano_a_un_terzo_e_due_terzi_della_barra():
    # La barra e' larga 6.25u: il suo centro non e' il punto giusto per nessuno
    # dei due pollici, e prendendolo un pollice usciva lungo e l'altro corto.
    assert dita.frazione_riposo("pollice_sx") == pytest.approx(0.30)
    assert dita.frazione_riposo("pollice_dx") == pytest.approx(0.70)
    # Tutte le altre dita stanno al centro del proprio tasto.
    assert dita.frazione_riposo("indice_sx") == 0.5


# --- dita coinvolte -----------------------------------------------------------

def test_dita_per_un_dito_solo():
    assert dita.dita_per("f") == {"indice_sx": "lett_f"}


def test_dita_per_maiuscola_due_dita():
    # 'A' e' un bersaglio vero dalla lezione 26: mignolo sinistro sulla 'a', e
    # mignolo destro sul MAIUSC di destra.
    assert dita.dita_per("A") == {"mignolo_sx": "lett_a", "mignolo_dx": "maiusc_dx"}


def test_dita_per_maiusc_e_sempre_della_mano_opposta():
    # 'é' si prende col mignolo destro: MAIUSC tocca al mignolo SINISTRO.
    assert dita.dita_per("é") == {"mignolo_dx": "e_grave", "mignolo_sx": "maiusc_sx"}
    assert dita.dito_maiusc("indice_sx") == "mignolo_dx"
    assert dita.dito_maiusc("mignolo_dx") == "mignolo_sx"


def test_dita_per_altgr_col_pollice_destro():
    # @ e' della STESSA mano: mignolo destro sul tasto, pollice destro su Alt Gr.
    assert dita.dita_per("@") == {"mignolo_dx": "o_grave", "pollice_dx": "altgr"}
    assert dita.stessa_mano("@") is True
    # Solo l'euro impegna due mani diverse.
    assert dita.dita_per("€") == {"medio_sx": "lett_e", "pollice_dx": "altgr"}
    assert dita.stessa_mano("€") is False


def test_dita_per_carattere_ignoto_vuoto():
    assert dita.dita_per("—") == {}
    assert dita.dita_per("") == {}


def test_ogni_carattere_delle_lezioni_ha_un_dito():
    # Il pool degli esercizi esce da qui: un carattere senza dito significa mani
    # ferme e nessun tasto acceso.
    lezioni = carica_lezioni()
    senza = [c for c in lezioni.mappa_carattere_lezione if not dita.dita_per(c)]
    assert not senza, f"caratteri senza dito: {senza!r}"


def test_tasto_maiusc_vuole_il_mignolo_non_il_dito_della_lettera():
    """`tasto_maiusc` riceve il MIGNOLO che preme MAIUSC, non il dito della lettera.

    E' la meta' meno ovvia della coppia: `dito_maiusc` parte dal dito della
    LETTERA e torna il mignolo opposto, `tasto_maiusc` parte da quel mignolo e
    torna il MAIUSC della sua stessa mano. Due firme identiche e lo stesso test
    interno, col parametro che significa l'opposto: passargli il dito della
    lettera restituisce il MAIUSC sbagliato senza che cada niente -- si accende
    il mignolo della mano sbagliata e il bambino impara la diteggiatura al
    contrario.

    La catena giusta, dalla lettera al tasto, e' quella verificata qui sotto.
    """
    for carattere, mignolo, atteso in (
        ("a", "mignolo_dx", dita.TASTO_MAIUSC_DX),   # lettera di sinistra
        ("j", "mignolo_sx", dita.TASTO_MAIUSC_SX),   # lettera di destra
    ):
        id_dito = dita.dito_di(carattere)
        assert dita.dito_maiusc(id_dito) == mignolo
        assert dita.tasto_maiusc(mignolo) == atteso
        # Il passo falso che la coppia invita a fare: saltare `dito_maiusc` e
        # dare a `tasto_maiusc` il dito della lettera da' l'altro MAIUSC.
        assert dita.tasto_maiusc(id_dito) != atteso
