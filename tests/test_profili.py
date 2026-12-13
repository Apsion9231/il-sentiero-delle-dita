"""Test di core/profili.py (persistenza atomica, recupero, progressi)."""
import config
from core import profili
from core.statistiche import Risultato


def test_crea_e_ricarica(tmp_path):
    p = profili.crea_profilo("Riccardo", "stambecco", cartella=tmp_path)
    assert p.slug == "riccardo"
    assert (tmp_path / "profilo_riccardo.json").exists()

    ricaricati = profili.carica_profili(tmp_path)
    assert len(ricaricati) == 1
    assert ricaricati[0].nome == "Riccardo"
    assert ricaricati[0].avatar == "stambecco"
    assert ricaricati[0].slug == "riccardo"


def test_elimina_profilo(tmp_path):
    a = profili.crea_profilo("Uno", "lupo", cartella=tmp_path)
    profili.crea_profilo("Due", "orso", cartella=tmp_path)
    assert len(profili.carica_profili(tmp_path)) == 2

    assert profili.elimina_profilo(a, cartella=tmp_path) is True
    assert not (tmp_path / "profilo_uno.json").exists()
    rimasti = profili.carica_profili(tmp_path)
    assert [p.nome for p in rimasti] == ["Due"]

    # Eliminare qualcosa che non c'e' non e' un errore.
    assert profili.elimina_profilo("inesistente", cartella=tmp_path) is False


def test_slug_da_nome_accentato_e_univocita(tmp_path):
    a = profili.crea_profilo("Niccolò", "sole_giallo", cartella=tmp_path)
    b = profili.crea_profilo("Niccolò", "sole_giallo", cartella=tmp_path)
    assert a.slug == "niccolo"
    assert b.slug == "niccolo-2"  # collisione risolta, file distinti
    assert len(profili.carica_profili(tmp_path)) == 2


def test_salvataggio_atomico_non_lascia_temporanei(tmp_path):
    p = profili.crea_profilo("Ada", "montagna_azzurra", cartella=tmp_path)
    profili.salva_profilo(p, tmp_path)
    assert not list(tmp_path.glob("*.tmp"))  # nessun file temporaneo residuo


def test_roundtrip_progressi(tmp_path):
    p = profili.crea_profilo("Ada", "montagna_azzurra", cartella=tmp_path)
    stato = p.stato_lezione(3)
    stato.punti = 45
    stato.frasi_sbloccate = True
    stato.record_giochi["marmotte"] = 24
    p.ultima_lezione = 3
    profili.salva_profilo(p, tmp_path)

    ric = profili.carica_profili(tmp_path)[0]
    assert ric.ultima_lezione == 3
    assert ric.stato_lezione(3).punti == 45
    assert ric.stato_lezione(3).frasi_sbloccate is True
    assert ric.stato_lezione(3).record_gioco == 24


def test_json_corrotto_recuperato_senza_crash(tmp_path):
    buono = profili.crea_profilo("Buono", "sole_giallo", cartella=tmp_path)
    # File malformato che imita un salvataggio interrotto.
    (tmp_path / "profilo_rotto.json").write_text("{ questo non e' json", encoding="utf-8")

    corrotti: list = []
    profili_ok = profili.carica_profili(tmp_path, corrotti=corrotti)

    assert [p.nome for p in profili_ok] == ["Buono"]      # il valido si carica
    assert len(corrotti) == 1                              # il rotto e' segnalato
    assert corrotti[0].name.endswith(".bak")              # rinominato, non perso
    assert not (tmp_path / "profilo_rotto.json").exists()  # tolto dalla scansione


def test_un_giro_con_errori_sblocca_le_frasi(tmp_path):
    """E14 del piano di ottobre 2026, dal profilo: il primo giro, anche sbagliato."""
    p = profili.crea_profilo("Ada", "lupo", cartella=tmp_path)
    eventi = profili.registra_risultato(
        p, Risultato(tipo="caratteri", lezione=1, corretti=20, errori=5))
    assert eventi["sblocco_frasi"] is True
    assert p.stato_lezione(1).frasi_sbloccate is True


def test_registra_risultato_sblocca_frasi_poi_gioco(tmp_path):
    p = profili.crea_profilo("Leo", "lupo", cartella=tmp_path)
    car_perfetto = Risultato(tipo="caratteri", lezione=1, corretti=20, errori=0)
    frase_perfetta = Risultato(tipo="frasi", lezione=1, corretti=20, errori=0, bpm=40.0)

    ev1 = profili.registra_risultato(p, car_perfetto)
    stato = p.stato_lezione(1)
    assert stato.punti == config.PUNTI_GIRO_PERFETTO
    assert stato.frasi_sbloccate is True
    assert stato.gioco_sbloccato is False
    assert ev1 == {"sblocco_frasi": True, "sblocco_gioco": False}

    # Rifare le lettere NON fa avanzare oltre la soglia frasi.
    profili.registra_risultato(p, car_perfetto)
    assert p.stato_lezione(1).punti == config.SOGLIA_FRASI
    assert p.stato_lezione(1).gioco_sbloccato is False

    # Solo le frasi riempiono il secondo tratto, fino allo sblocco del gioco.
    eventi = {}
    while not p.stato_lezione(1).gioco_sbloccato:
        eventi = profili.registra_risultato(p, frase_perfetta)
    assert p.stato_lezione(1).punti >= config.SOGLIA_GIOCO
    assert p.stato_lezione(1).completata is True
    assert eventi["sblocco_gioco"] is True


def test_registra_record_gioco_tiene_il_migliore(tmp_path):
    p = profili.crea_profilo("Gio", "aquila", cartella=tmp_path)
    stato = p.stato_lezione(1)
    stato.punti = config.SOGLIA_GIOCO  # gioco sbloccato (barra piena)

    # Primo punteggio: diventa il record. Non tocca i punti ne' lo storico.
    assert profili.registra_record_gioco(p, 1, 12) is True
    assert stato.record_gioco == 12
    assert stato.punti == config.SOGLIA_GIOCO
    assert p.sessioni == []

    # Un punteggio piu' alto aggiorna il record; uno piu' basso o pari no.
    assert profili.registra_record_gioco(p, 1, 20) is True
    assert stato.record_gioco == 20
    assert profili.registra_record_gioco(p, 1, 20) is False
    assert profili.registra_record_gioco(p, 1, 5) is False
    assert stato.record_gioco == 20


def test_record_massimo_prende_il_migliore_su_tutte_le_lezioni(tmp_path):
    """Lo stesso gioco ricade su piu' lezioni (marmotte: 1, 6, 11) e ognuna tiene
    il proprio record. Quello "del gioco" e' il massimo fra loro: e' il numero che
    la pagina Record giochi mostra accanto al nome."""
    p = profili.crea_profilo("Emi", "lupo", cartella=tmp_path)
    profili.registra_record_gioco(p, 1, 40, "marmotte")
    profili.registra_record_gioco(p, 6, 120, "marmotte")
    profili.registra_record_gioco(p, 11, 90, "marmotte")
    profili.registra_record_gioco(p, 2, 77, "orso")

    assert p.record_massimo("marmotte") == 120
    assert p.record_massimo("orso") == 77


def test_nuovo_record_solo_se_batte_il_migliore_di_tutte_le_lezioni(tmp_path):
    """Il caso trovato da Riccardo il 30 ottobre 2026 nel suo profilo: 77 all'orso
    alla lezione 2, poi 12 alla lezione 10, e la fine partita diceva "Nuovo record!"
    perche' alla 10 il record era zero. Il record della lezione si salva lo stesso
    (12), ma "Nuovo record!" vuole il migliore di sempre."""
    p = profili.crea_profilo("Ric", "orso", cartella=tmp_path)
    assert profili.registra_record_gioco(p, 2, 77, "orso") is True   # la prima partita
    assert profili.registra_record_gioco(p, 10, 12, "orso") is False
    assert p.stato_lezione(10).record("orso") == 12
    assert profili.registra_record_gioco(p, 10, 77, "orso") is False  # pari non basta
    assert profili.registra_record_gioco(p, 10, 78, "orso") is True
    # Un altro gioco ha il suo record, non quello dell'orso.
    assert profili.registra_record_gioco(p, 10, 5, "lupo") is True


def test_record_massimo_e_zero_se_il_gioco_non_e_mai_stato_giocato(tmp_path):
    """Zero anche a profilo appena creato: chi lo mostra scrive un trattino."""
    p = profili.crea_profilo("Emi", "lupo", cartella=tmp_path)
    assert p.record_massimo("lupo") == 0
    profili.registra_record_gioco(p, 1, 40, "marmotte")
    assert p.record_massimo("lupo") == 0


def test_registra_risultato_storicizza_sessione(tmp_path):
    p = profili.crea_profilo("Leo", "fiocco_rosa", cartella=tmp_path)
    car = Risultato(tipo="caratteri", lezione=2, corretti=20, errori=1)
    fra = Risultato(tipo="frasi", lezione=2, corretti=12, errori=0, bpm=55.0)

    profili.registra_risultato(p, car, data="2026-07-07")
    profili.registra_risultato(p, fra, data="2026-07-07")

    assert len(p.sessioni) == 2
    assert p.sessioni[0].bpm is None            # caratteri: nessun bpm
    assert p.sessioni[1].bpm == 55.0            # frasi: bpm registrato
    assert p.sessioni[1].tipo == "frasi"


# --- migrazione dallo schema 1 (62 lezioni) allo schema 2 (15 lezioni) --------
def test_profilo_vecchio_azzera_il_progresso(tmp_path):
    """Il progresso della versione 1 non e' convertibile: i numeri di lezione
    indicavano contenuti diversi. Si azzera; il bambino no."""
    import json

    vecchio = {
        "versione_schema": 1,
        "nome": "Ric",
        "avatar": "marmotta",
        "creato": "2026-01-15",
        "ultima_lezione": 49,
        "lezioni": {
            "1": {"punti": 100, "frasi_sbloccate": True, "gioco_sbloccato": True,
                  "completata": True, "record_gioco": 30},
            "47": {"punti": 60, "frasi_sbloccate": True, "gioco_sbloccato": False,
                   "completata": False, "record_gioco": 0},
        },
        "sessioni": [{"data": "2026-01-16", "lezione": 47, "tipo": "frasi",
                      "corretti": 10, "errori": 2, "bpm": 40.0}],
    }
    percorso = tmp_path / "profilo_ric.json"
    percorso.write_text(json.dumps(vecchio), encoding="utf-8")

    (p,) = profili.carica_profili(tmp_path)
    assert p.nome == "Ric" and p.avatar == "marmotta" and p.creato == "2026-01-15"
    assert p.ultima_lezione == 1
    assert p.lezioni == {}
    assert len(p.sessioni) == 1  # lo storico resta

    # La conversione e' stata riscritta su disco: al secondo giro non riparte.
    salvato = json.loads(percorso.read_text(encoding="utf-8"))
    assert salvato["versione_schema"] == profili.VERSIONE_SCHEMA
    assert salvato["ultima_lezione"] == 1


def test_profilo_aggiornato_non_viene_toccato(tmp_path):
    p = profili.crea_profilo("Nuovo", "aquila", cartella=tmp_path)
    p.ultima_lezione = 9
    p.stato_lezione(9).punti = 40
    profili.salva_profilo(p, tmp_path)

    (ricaricato,) = profili.carica_profili(tmp_path)
    assert ricaricato.ultima_lezione == 9
    assert ricaricato.stato_lezione(9).punti == 40


# --- gli avatar che non si scelgono piu' (E8, D5: 24 ottobre 2026) -----------
def test_un_profilo_con_la_guida_o_il_rifugista_si_legge_come_marmotta(tmp_path):
    """La guida e il rifugista non sono piu' avatar da scegliere: un profilo
    salvato prima con uno dei due si legge come marmotta, senza traslocare
    niente. Vale anche per un avatar mai esistito o mancante."""
    for vecchio in ("guida", "programmatore", "abete_verde", ""):
        assert profili.Profilo.da_dict({"nome": "A", "avatar": vecchio}).avatar == "marmotta"


def test_un_avatar_che_si_sceglie_resta_quello(tmp_path):
    for scelto in config.AVATAR_PROFILI:
        assert profili.Profilo.da_dict({"nome": "A", "avatar": scelto}).avatar == scelto


def test_il_profilo_si_riscrive_da_solo_con_la_marmotta(tmp_path):
    """Niente trasloco: il file vecchio si corregge al primo salvataggio."""
    import json
    (tmp_path / "profilo_ada.json").write_text(
        json.dumps({"versione_schema": profili.VERSIONE_SCHEMA, "nome": "Ada",
                    "avatar": "guida"}), encoding="utf-8")
    (ada,) = profili.carica_profili(tmp_path)
    profili.salva_profilo(ada, tmp_path)
    salvato = json.loads((tmp_path / "profilo_ada.json").read_text(encoding="utf-8"))
    assert salvato["avatar"] == "marmotta"


# --- la cartella dati vera non si tocca ---------------------------------------
def test_la_suite_non_scrive_nella_cartella_dati_vera(tmp_path, monkeypatch):
    """`tests/conftest.py` manda SENTIERO_DATI in una temporanea per tutta la sessione.

    Il difetto che questo test chiude: il 16 agosto 2026 due test del quinto gioco
    chiamavano `crea_profilo` senza `cartella=tmp_path` e la suite ha creato dodici
    profili "Ada" veri sul computer dell'educatrice, che ricomparivano a ogni
    lancio anche dopo averli cancellati. La convenzione "passa sempre tmp_path" non
    e' una difesa: e' una cosa da ricordarsi.
    """
    import os

    from core import percorsi_utente

    # Con l'override in piedi (lo mette conftest) la cartella e' sotto la temp di
    # pytest, non sotto %APPDATA%.
    cartella = percorsi_utente.cartella_profili()
    assert os.environ.get("SENTIERO_DATI")
    assert str(cartella).startswith(os.environ["SENTIERO_DATI"])

    # E un crea_profilo *senza* cartella esplicita -- la distrazione di allora --
    # finisce li' dentro e non fra i profili veri.
    p = profili.crea_profilo("SoloPerTest", "marmotta")
    try:
        assert (cartella / f"profilo_{p.slug}.json").exists()
    finally:
        profili.elimina_profilo(p)


def test_l_override_dei_dati_e_quello_documentato(tmp_path, monkeypatch):
    """Se il nome della variabile cambia, conftest smette di proteggere in silenzio."""
    from core import percorsi_utente

    monkeypatch.setenv("SENTIERO_DATI", str(tmp_path))
    assert percorsi_utente.cartella_dati_app() == tmp_path
    assert percorsi_utente.cartella_profili() == tmp_path / "profili"


def test_un_profilo_con_un_campo_del_tipo_sbagliato_non_ferma_gli_altri(tmp_path):
    """Un JSON leggibile ma con un campo del tipo sbagliato va in .bak come gli altri.

    L'except di `carica_profili` copriva gli errori del PARSING, non quelli delle
    conversioni che vengono dopo: `int(None)` alza TypeError e iterare una stringa
    al posto della lista delle sessioni alza AttributeError. Nessuno dei due era
    catturato, quindi un solo file rovinato non finiva in .bak e si portava dietro
    TUTTI i profili: la schermata "Profili salvati" non si apriva piu' per nessun
    bambino.
    """
    import json

    sano = profili.crea_profilo("Sana", "marmotta", cartella=tmp_path)

    # `versione_schema` allo schema CORRENTE, se no `Profilo.da_dict` butta via le
    # lezioni come progresso obsoleto e i campi rotti non li legge nessuno: il
    # test passerebbe senza aver toccato il codice che dice di collaudare.
    rotti = {
        "profilo_nullo.json": {"versione_schema": profili.VERSIONE_SCHEMA,
                               "nome": "Nullo", "avatar": "orso",
                               "lezioni": {"1": {"punti": None}}},
        "profilo_sessioni.json": {"versione_schema": profili.VERSIONE_SCHEMA,
                                  "nome": "Sessioni", "avatar": "lupo",
                                  "sessioni": "non una lista"},
        "profilo_record.json": {"versione_schema": profili.VERSIONE_SCHEMA,
                                "nome": "Record", "avatar": "aquila",
                                "lezioni": {"1": {"record_giochi": {"marmotte": None}}}},
    }
    for nome_file, contenuto in rotti.items():
        (tmp_path / nome_file).write_text(json.dumps(contenuto), encoding="utf-8")

    corrotti: list = []
    caricati = profili.carica_profili(tmp_path, corrotti=corrotti)

    assert [p.nome for p in caricati] == [sano.nome]   # il sano sopravvive
    assert len(corrotti) == len(rotti)                 # i rotti sono segnalati
    for percorso in corrotti:
        assert percorso.name.endswith(".bak")          # messi da parte, non persi
