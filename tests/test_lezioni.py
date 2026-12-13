"""Test di core/lezioni.py."""
import config
import pytest
from core.lezioni import (
    MAX_TASTI_NUOVI,
    TOKEN_INVIO,
    Lezione,
    Lezioni,
    carica_lezioni,
    tokenizza_frase,
)

ULTIMA = 15


@pytest.fixture(scope="module")
def lezioni() -> Lezioni:
    return carica_lezioni()


def test_carica_15_lezioni(lezioni):
    assert len(lezioni) == ULTIMA
    assert lezioni.numeri == list(range(1, ULTIMA + 1))


def test_lezione_1_metadati(lezioni):
    lez = lezioni.lezione(1)
    assert lez.numero == 1
    assert lez.nuovi == ("a", "s", "d", "f", "l", "spazio")
    assert len(lez.frasi) >= 1


def test_lezione_inesistente(lezioni):
    with pytest.raises(KeyError):
        lezioni.lezione(999)


# --- tokenizzazione ----------------------------------------------------------
def test_tokenizza_frase_semplice():
    assert tokenizza_frase("abc") == ["a", "b", "c"]


def test_tokenizza_gestisce_invio():
    frase = "ab" + config.SIMBOLO_INVIO + "c"
    token = tokenizza_frase(frase)
    assert token == ["a", "b", TOKEN_INVIO, "c"]
    assert token.count(TOKEN_INVIO) == 1


def test_tokenizza_frase_vuota():
    assert tokenizza_frase("") == []


# --- derivazione caratteri ---------------------------------------------------
def test_mappa_carattere_lezione_base(lezioni):
    mappa = lezioni.mappa_carattere_lezione
    for c in "asdfl":
        assert mappa[c] == 1
    assert mappa["e"] == 2  # lezione 2 introduce 'e i m o'
    assert mappa["g"] == 3  # lezione 3 introduce 'g h u r'
    assert mappa[" "] == 1  # la barra spaziatrice e' un tasto della lezione 1


def test_lezione_di(lezioni):
    assert lezioni.lezione_di("g") == 3
    assert lezioni.lezione_di("¬_carattere_inesistente") is None


def test_caratteri_fino_a_esclude_spazi(lezioni):
    pool1 = lezioni.caratteri_fino_a(1)
    assert pool1 == set("asdfl")
    # Lo spazio e' un tasto della lezione 1 e si vede nel Tutorial, ma non e' mai
    # un bersaglio dell'esercizio Tasti: battere il vuoto non insegna niente.
    assert " " not in pool1
    assert " " in lezioni.caratteri_fino_a(1, escludi_spazi=False)


def test_caratteri_nuovi(lezioni):
    assert lezioni.caratteri_nuovi(1) == set("asdfl")
    assert lezioni.caratteri_nuovi(2) == set("eimo")


def test_pool_cumulativo_cresce(lezioni):
    pool2 = lezioni.caratteri_fino_a(2)
    pool3 = lezioni.caratteri_fino_a(3)
    assert pool2 < pool3
    assert "g" in pool3 and "g" not in pool2


def test_maiusc_apre_le_maiuscole_della_mano_opposta(lezioni):
    # Il MAIUSC destro (lezione 8) apre le maiuscole delle lettere di sinistra,
    # il sinistro (lezione 9) quelle di destra.
    nuovi8 = lezioni.caratteri_nuovi(8)
    assert {"A", "S", "D", "F", "Q", "Z"} <= nuovi8
    assert "L" not in nuovi8 and "O" not in nuovi8
    assert {"L", "O", "H", "U"} <= lezioni.caratteri_nuovi(9)


def test_tutte_le_lettere_prima_dei_maiusc(lezioni):
    """w x j k y alla 7, prima dei due MAIUSC (E12, 24 ottobre 2026).

    Richiesta dell'educatrice: le lettere tutte in lezioni vicine. Arrivano
    minuscole, e la maiuscola di ognuna la apre poi il MAIUSC della mano
    opposta: W e X (sinistra) alla 8, J K Y (destra) alla 9.

    Lo stesso giorno la ì e' passata dalla 9 alla 6, con le altre accentate:
    ha un tasto suo e si preme da sola. La é no: e' MAIUSC + è, quindi non puo'
    venire prima del MAIUSC sinistro.
    """
    assert lezioni.caratteri_nuovi(7) == set("wxjky")
    assert set("WX") <= lezioni.caratteri_nuovi(8)
    assert set("JKY") <= lezioni.caratteri_nuovi(9)
    lettere = set("abcdefghijklmnopqrstuvwxyz") | set("àèìòù")
    assert lettere <= lezioni.caratteri_fino_a(7)
    assert lezioni.lezione_di("ì") == 6
    assert lezioni.lezione_di("é") == 9


def test_lettere_tardive_nascono_gia_maiuscolabili(tmp_path):
    """Una lettera insegnata DOPO i due MAIUSC entra con la sua maiuscola.

    Fino al 24 ottobre 2026 era il caso di w x j k y alla lezione 9; da quando
    sono passate alla 7 i dati veri non lo contengono piu', ma core/lezioni.py lo
    gestisce ancora e un ordine diverso deciso domani lo rimetterebbe in gioco.
    """
    import json

    f = tmp_path / "lezioni.json"
    f.write_text(json.dumps({"lezioni": [
        {"numero": 1, "nuovi": ["a", "l", "spazio"], "frasi": ["la"]},
        {"numero": 2, "nuovi": ["maiusc_dx", "maiusc_sx"], "frasi": ["La", "Al"]},
        {"numero": 3, "nuovi": ["w", "k"], "frasi": ["Wak", "kWa"]},
    ]}), encoding="utf-8")
    assert set("wkWK") <= carica_lezioni(f).caratteri_nuovi(3)


def test_chiocciola_presente_in_pool_finale(lezioni):
    pool = lezioni.caratteri_fino_a(ULTIMA)
    assert "@" in pool, "'@' manca dal pool finale"


def test_caratteri_esclusi_mai_nel_pool(lezioni):
    # Fuori dall'elenco dell'educatrice: si scartano anche le frasi che li usano.
    # ° § ^ ç sono i MAIUSC di à ù ì ò e non vanno generati per automatismo.
    # £ & # [ ] restano sui tasti fisici ma non si insegnano piu' (22 agosto 2026).
    pool = lezioni.caratteri_fino_a(ULTIMA)
    for c in "\\_\u20ac\u00b0\u00a7^\u00e7£&#[]":
        assert c not in pool, f"{c!r} non doveva entrare nel pool"


def test_simbolo_invio_mai_nel_pool(lezioni):
    assert config.SIMBOLO_INVIO not in lezioni.caratteri_fino_a(ULTIMA)


# --- invarianti dei dati -----------------------------------------------------
def test_ogni_frase_usa_solo_caratteri_disponibili(lezioni):
    for lez in lezioni.tutte():
        disponibili = lezioni.caratteri_fino_a(lez.numero, escludi_spazi=False)
        for frase in lez.frasi:
            for c in frase:
                if c == config.SIMBOLO_INVIO:
                    continue
                assert c in disponibili, (
                    f"Lezione {lez.numero}: {frase!r} usa {c!r} non ancora introdotto"
                )


def test_ogni_tasto_nuovo_viene_esercitato(lezioni):
    """Un tasto annunciato e mai incontrato in una frase e' una promessa mancata.

    L'INVIO e' l'unica eccezione, ed e' voluta: dal 23 agosto 2026 nessuna frase
    contiene piu' il simbolo ® (richiesta dell'educatrice). Resta un tasto
    insegnato -- si vede nel Percorso e nel Tutorial, si accende sulla tastiera --
    ma non si esercita nelle frasi.
    """
    for lez in lezioni.tutte():
        testo = "".join(lez.frasi)
        for carattere in lezioni.caratteri_nuovi(lez.numero):
            assert carattere in testo, (
                f"Lezione {lez.numero}: {carattere!r} non compare in nessuna frase"
            )


def test_nessuna_frase_contiene_il_simbolo_invio(lezioni):
    """Le frasi col ® sono state tolte tutte: e' la richiesta 8 dell'educatrice.

    Il simbolo restava un carattere strano in mezzo a una frase, che un bambino
    non sa leggere. Il codice che lo gestisce (core/lezioni.py::tokenizza_frase,
    la legenda e il bersaglio dell'INVIO in ui/scena_frasi.py) resta al suo posto:
    e' la guardia giusta se una frase col ® tornasse.
    """
    for lez in lezioni.tutte():
        for frase in lez.frasi:
            assert config.SIMBOLO_INVIO not in frase, (
                f"Lezione {lez.numero}: {frase!r} contiene ancora il ®"
            )


def test_tasti_da_mostrare_entrano_nel_tutorial(lezioni):
    for lez in lezioni.tutte():
        mostrati = lezioni.tasti_da_mostrare(lez.numero)
        assert mostrati == list(lez.nuovi)
        assert 1 <= len(mostrati) <= MAX_TASTI_NUOVI


def test_ogni_lezione_ha_abbastanza_frasi(lezioni):
    """Minimo 30 (Riccardo, 23 agosto 2026), tranne la prima.

    Alla lezione 1 i tasti sono cinque -- `a s d f l` piu' lo spazio -- e le
    combinazioni che danno parole italiane vere sono quelle che sono: spingere
    oltre le 26 vorrebbe dire inventare accozzaglie di lettere.
    """
    for lez in lezioni.tutte():
        minimo = 26 if lez.numero == 1 else 30
        assert len(lez.frasi) >= minimo, (
            f"Lezione {lez.numero}: solo {len(lez.frasi)} frasi (minimo {minimo})"
        )


def test_nessuna_frase_nomina_il_simbolo_che_mostra(lezioni):
    """A voce "il segno > e' maggiore" diventa "il segno maggiore e' maggiore".

    Segnalazione di Riccardo (23 agosto 2026): un bambino ipovedente si appoggia
    molto all'audio, e una frase che mostra un simbolo e ne dice anche il nome
    per lui non dice niente. Ne sono state riscritte sette.
    """
    nomi = {
        "@": ("chiocciola",), "$": ("dollaro",), "%": ("percento", "per cento"),
        "/": ("barra", "diviso", "fratto"), "=": ("uguale",), "<": ("minore",),
        ">": ("maggiore",), "*": ("asterisco", "moltiplic"), "-": ("trattino",),
        "!": ("esclamativ",), "?": ("interrogativ",), ";": ("punto e virgola",),
        ",": ("virgola",), '"': ("virgolette",),
    }
    for lez in lezioni.tutte():
        for frase in lez.frasi:
            basso = frase.lower()
            for simbolo, parole in nomi.items():
                if simbolo in frase:
                    detti = [p for p in parole if p in basso]
                    assert not detti, (
                        f"Lezione {lez.numero}: {frase!r} mostra {simbolo!r} "
                        f"e lo nomina ({detti})"
                    )


def test_il_punto_finale_e_moderato(lezioni):
    """Il punto si insegna alla lezione 8: li' ce l'hanno tutte, poi cala.

    Richiesta dell'educatrice: nelle lezioni 9 e 11 (numerate come ad agosto
    2026) lo aveva praticamente ogni frase, e un punto ripetuto trenta volte di
    fila non insegna piu' niente. La fascia e' larga (15-45%) perche' il
    bersaglio e' "circa il 30%", non un numero: serve a intercettare il ritorno
    del 100%, non a inchiodare il conto.

    La lezione del punto si legge dai dati: era la 7 fino al 24 ottobre 2026,
    quando w x j k y le sono passate davanti (E12).
    """
    insegna = lezioni.lezione_di(".")
    assert insegna == 8
    for lez in lezioni.tutte():
        col_punto = sum(1 for f in lez.frasi if f.endswith("."))
        quota = col_punto / len(lez.frasi)
        if lez.numero < insegna:
            assert col_punto == 0, (
                f"Lezione {lez.numero}: il punto si insegna solo alla {insegna}"
            )
        elif lez.numero == insegna:
            assert col_punto == len(lez.frasi), (
                f"Lezione {insegna}: {len(lez.frasi) - col_punto} frasi senza "
                "punto, ma e' la lezione che lo insegna"
            )
        else:
            assert 0.15 <= quota <= 0.45, (
                f"Lezione {lez.numero}: {round(quota * 100)}% di frasi col punto"
            )


def test_nessuna_frase_ripetuta_dentro_la_lezione(lezioni):
    """Una frase doppia si presenterebbe due volte nello stesso giro."""
    for lez in lezioni.tutte():
        assert len(set(lez.frasi)) == len(lez.frasi), f"Lezione {lez.numero}"


# --- validazione -------------------------------------------------------------
def test_lezioni_vuoto_solleva():
    with pytest.raises(ValueError):
        Lezioni([])


def test_lezione_senza_frasi_solleva(tmp_path):
    import json

    f = tmp_path / "bad.json"
    f.write_text(
        json.dumps({"lezioni": [{"numero": 1, "nuovi": ["a"], "frasi": []}]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        carica_lezioni(f)


def test_lezione_senza_tasti_nuovi_solleva(tmp_path):
    import json

    f = tmp_path / "bad.json"
    f.write_text(
        json.dumps({"lezioni": [{"numero": 1, "nuovi": [], "frasi": ["aa"]}]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        carica_lezioni(f)


def test_troppi_tasti_nuovi_solleva(tmp_path):
    import json

    troppi = list("abcdefg")  # 7 > MAX_TASTI_NUOVI
    f = tmp_path / "bad.json"
    f.write_text(
        json.dumps({"lezioni": [{"numero": 1, "nuovi": troppi, "frasi": ["abc"]}]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        carica_lezioni(f)


def test_frase_con_carattere_non_introdotto_solleva(tmp_path):
    import json

    f = tmp_path / "bad.json"
    f.write_text(
        json.dumps({"lezioni": [{"numero": 1, "nuovi": ["a"], "frasi": ["az"]}]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="non ancora introdotti"):
        carica_lezioni(f)
