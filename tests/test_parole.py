"""Test di core/parole.py e del corpus dati/parole.json.

Il collaudo vero non e' sul codice ma sul DATO: il file e' scritto a mano e le
invarianti sono l'unica cosa che impedisce a un ritocco distratto di far comparire
sullo schermo una parola con una lettera che il bambino non ha ancora visto.

Le lettere ammesse si ricavano da dati/lezioni.json, non da un elenco scritto qui:
un test che si porta dietro la propria copia del dato non verifica niente.
"""
import json
import random

import config
import pytest
from core.lezioni import carica_lezioni
from core.parole import Parole, carica_parole, slug_parola

# Fin dove arrivano le lezioni. Fino al 29 agosto 2026 qui c'era un 5, ereditato
# dal ciclo che assegnava Silvia alle lezioni 5-10-15 e rimosso il 27 agosto: il
# corpus era tutto di lezione 1-5 perche' il gioco non filtrava niente. Ora
# filtra, quindi il corpus arriva dove arrivano le lezioni.
ULTIMA_LEZIONE = max(carica_lezioni().numeri)

# La prima lezione da cui un viaggio si riempie senza ripetere. Sotto, ripetere
# e' inevitabile: con "a d f l s" non esistono venti parole italiane, e ripetere
# e' comunque meglio che chiedere una lettera non ancora insegnata.
PRIMA_LEZIONE_SENZA_RIPETIZIONI = 3


@pytest.fixture(scope="module")
def parole() -> Parole:
    return carica_parole()


@pytest.fixture(scope="module")
def lettere_ammesse() -> set[str]:
    lezioni = carica_lezioni()
    return lezioni.caratteri_fino_a(ULTIMA_LEZIONE)


def test_il_corpus_si_carica(parole):
    assert len(parole) > 0
    assert all(isinstance(p, str) for p in parole.tutte)


def test_nessuna_parola_usa_un_tasto_che_nessuna_lezione_insegna(parole, lettere_ammesse):
    for parola in parole.tutte:
        fuori = {c for c in parola if c not in lettere_ammesse}
        assert not fuori, f"{parola!r} usa {sorted(fuori)}, non ancora insegnate"


def test_una_maiuscola_non_esce_prima_della_lezione_che_la_insegna(parole):
    """Sostituisce il vecchio "tutte minuscole" (29 agosto 2026).

    Il corpus ora contiene nomi propri, e va bene: a tenerli fuori finche' il
    bambino non sa premere il MAIUSC non e' piu' una regola sul dato ma il filtro
    per lezione. Questo test controlla il filtro, che e' la cosa che protegge
    davvero -- la vecchia regola proteggeva vietando, e vietava anche cio' che la
    lezione insegna.
    """
    lezioni = carica_lezioni()
    for numero in lezioni.numeri:
        ammessi = lezioni.caratteri_fino_a(numero)
        for parola in parole.fino_a(config.SILVIA_LUNGHEZZA_MAX, ammessi):
            fuori = {c for c in parola if c not in ammessi}
            assert not fuori, (
                f"lezione {numero}: {parola!r} usa {sorted(fuori)}, non insegnate"
            )


def test_il_filtro_per_lezione_e_quello_che_tiene_fuori_le_maiuscole(parole):
    """Il test sopra passerebbe anche con un corpus tutto minuscolo: questo
    verifica che ci sia davvero qualcosa da filtrare, se no non prova niente."""
    lezioni = carica_lezioni()
    maiuscole = [p for p in parole.tutte if p != p.lower()]
    assert maiuscole, "nessuna parola con la maiuscola: il filtro non e' collaudato"
    prima_del_maiusc = parole.fino_a(
        config.SILVIA_LUNGHEZZA_MAX, lezioni.caratteri_fino_a(6)
    )
    assert all(p == p.lower() for p in prima_del_maiusc)


def test_gli_slug_delle_clip_sono_tutti_distinti(parole):
    """Windows e' case-insensitive: "alpi" e "Alpi" sarebbero lo stesso WAV e una
    delle due parole resterebbe muta senza che niente cada."""
    visti: dict[str, str] = {}
    for parola in parole.tutte:
        slug = slug_parola(parola)
        assert slug not in visti, f"{visti.get(slug)!r} e {parola!r} -> {slug!r}"
        visti[slug] = parola


def test_ogni_lezione_fino_alla_nona_porta_almeno_una_parola_nuova(parole):
    """IL test di questo giro.

    Fino al 29 agosto 2026 il corpus era fermo alle lettere delle lezioni 1-5:
    dalla 5 in su il gioco serviva sempre le stesse 95 parole e le lezioni 6-15
    introducevano 67 tasti che in Silvia non comparivano mai. Niente cadeva.
    """
    lezioni = carica_lezioni()
    for numero in range(2, 10):
        prima = set(parole.fino_a(config.SILVIA_LUNGHEZZA_MAX,
                                  lezioni.caratteri_fino_a(numero - 1)))
        dopo = set(parole.fino_a(config.SILVIA_LUNGHEZZA_MAX,
                                 lezioni.caratteri_fino_a(numero)))
        assert dopo - prima, (
            f"la lezione {numero} non porta nessuna parola nuova nel gioco"
        )


def test_nessuna_supera_la_lunghezza_massima(parole):
    for parola in parole.tutte:
        assert len(parola) <= config.SILVIA_LUNGHEZZA_MAX, parola


def test_nessun_doppione(parole):
    assert len(set(parole.tutte)) == len(parole.tutte)


def test_quasi_ogni_parola_viene_dalle_frasi_delle_lezioni(parole):
    """Le parole non si inventano: si pescano dalle frasi gia' validate.

    Era una corrispondenza esatta finche' il corpus delle frasi era quello grande.
    Il 23 agosto 2026 le frasi troppo lunghe sono state tolte, e con loro l'unica
    occorrenza di venticinque parole (mucca, tigre, prato...): restano parole
    legittime -- l'invariante VERA, cioe' le lettere, la controlla il test qui
    sopra -- ma non hanno piu' una frase da cui provengono.

    Quello che si controlla adesso e' che la stragrande maggioranza continui a
    venire da li': un file riscritto a mano di sana pianta, che e' il caso da
    intercettare, farebbe crollare questa percentuale di colpo.
    """
    lezioni = carica_lezioni()
    corpus = set()
    for numero in lezioni.numeri:
        for frase in lezioni.lezione(numero).frasi:
            for pezzo in frase.replace(config.SIMBOLO_INVIO, " ").split():
                corpus.add(pezzo.strip(".,;:!?\"()-"))
    dentro = [p for p in parole.tutte if p in corpus]
    assert len(dentro) >= 0.6 * len(parole.tutte), (
        f"solo {len(dentro)} parole su {len(parole.tutte)} vengono dalle frasi"
    )


def test_ogni_fascia_di_velocita_riempie_un_viaggio_senza_ripetizioni(parole):
    """Un viaggio sono 20 parole e devono essere tutte diverse.

    Se una fascia ne avesse meno, dentro lo stesso viaggio la stessa parola
    ricapiterebbe e il bambino la riconoscerebbe a memoria invece di leggerla.
    """
    for velocita, lunghezza in config.SILVIA_LUNGHEZZA_PER_VELOCITA.items():
        quante = len(parole.fino_a(lunghezza))
        assert quante >= config.SILVIA_PAROLE_PER_VIAGGIO, (
            f"velocita' {velocita}: solo {quante} parole fino a {lunghezza} lettere"
        )


def test_dalla_terza_lezione_un_viaggio_si_riempie_senza_ripetere(parole):
    """La stessa garanzia della fascia, ma DENTRO la lezione: dal 29 agosto 2026
    il gioco serve solo le parole della lezione da cui e' partito, quindi la
    fascia grande non basta piu' a dire che un viaggio non si ripete."""
    lezioni = carica_lezioni()
    for numero in range(PRIMA_LEZIONE_SENZA_RIPETIZIONI, ULTIMA_LEZIONE + 1):
        ammessi = lezioni.caratteri_fino_a(numero)
        for velocita, lunghezza in config.SILVIA_LUNGHEZZA_PER_VELOCITA.items():
            quante = len(parole.fino_a(lunghezza, ammessi))
            assert quante >= config.SILVIA_PAROLE_PER_VIAGGIO, (
                f"lezione {numero}, velocita' {velocita}: solo {quante} parole"
            )


def test_alle_prime_due_lezioni_la_ripetizione_e_inevitabile(parole):
    """Messa a contratto invece che nascosta: con "a d f l s" non esistono venti
    parole italiane di quattro lettere. Se un giorno il corpus crescesse abbastanza
    da smentirlo, questo test cade e PRIMA_LEZIONE_SENZA_RIPETIZIONI va abbassata."""
    lezioni = carica_lezioni()
    corte = config.SILVIA_LUNGHEZZA_PER_VELOCITA["lento"]
    quante = len(parole.fino_a(corte, lezioni.caratteri_fino_a(1)))
    assert quante < config.SILVIA_PAROLE_PER_VIAGGIO


def test_il_fallback_allenta_la_lunghezza_ma_mai_la_lezione():
    """Il ramo che le lezioni vere non raggiungono mai.

    Col corpus vero la fascia non e' mai vuota (anche alla lezione 1 ci sono due
    parole), quindi il test qui sotto non entra in questo ramo e passerebbe anche
    se il fallback tornasse a `self.tutte` -- che e' proprio come il difetto era
    scritto prima. Qui la fascia si svuota apposta.
    """
    piccolo = Parole(["ala", "bosco"])
    ammessi = set("al")
    assert not piccolo.fino_a(2, ammessi)   # la fascia e' davvero vuota
    scelte = piccolo.sorteggia(5, 2, random.Random(1), ammessi=ammessi)
    assert len(scelte) == 5
    assert set(scelte) == {"ala"}, "il fallback ha allentato i caratteri, non solo la lunghezza"


def test_sorteggia_non_esce_mai_dalla_lezione(parole):
    """Il fallback della fascia vuota allenta la LUNGHEZZA, mai i caratteri: se
    allentasse anche quelli rimetterebbe in circolo le parole fuori lezione, cioe'
    esattamente il difetto che il filtro toglie."""
    lezioni = carica_lezioni()
    for numero in lezioni.numeri:
        ammessi = lezioni.caratteri_fino_a(numero)
        scelte = parole.sorteggia(
            config.SILVIA_PAROLE_PER_VIAGGIO, 4, random.Random(numero), ammessi=ammessi
        )
        assert len(scelte) == config.SILVIA_PAROLE_PER_VIAGGIO
        for parola in scelte:
            assert set(parola) <= ammessi, f"lezione {numero}: {parola!r}"


def test_la_fascia_lenta_e_piu_stretta_di_quella_veloce(parole):
    corte = config.SILVIA_LUNGHEZZA_PER_VELOCITA["lento"]
    lunghe = config.SILVIA_LUNGHEZZA_PER_VELOCITA["veloce"]
    assert corte < lunghe
    assert len(parole.fino_a(corte)) < len(parole.fino_a(lunghe))


def test_fino_a_rispetta_la_lunghezza(parole):
    for lunghezza in (3, 4, 5):
        assert all(len(p) <= lunghezza for p in parole.fino_a(lunghezza))


def test_sorteggia_da_parole_distinte_della_fascia(parole):
    rng = random.Random(7)
    scelte = parole.sorteggia(config.SILVIA_PAROLE_PER_VIAGGIO, 4, rng)
    assert len(scelte) == config.SILVIA_PAROLE_PER_VIAGGIO
    assert len(set(scelte)) == len(scelte)
    assert all(len(p) <= 4 for p in scelte)


def test_sorteggia_non_si_pianta_se_la_fascia_e_corta(parole):
    """Il gioco non deve dipendere dal test per non incepparsi."""
    piccolo = Parole(["ala", "amo", "via"])
    scelte = piccolo.sorteggia(8, 5, random.Random(1))
    assert len(scelte) == 8


def test_il_file_accetta_una_parola_con_la_maiuscola(tmp_path):
    """Non si rifiuta piu' (29 agosto 2026): a tenerla fuori dalle lezioni che
    non insegnano il MAIUSC ci pensa il filtro, non la validazione del dato."""
    percorso = tmp_path / "parole.json"
    percorso.write_text(json.dumps({"parole": ["casa", "Mela"]}), encoding="utf-8")
    assert len(carica_parole(percorso)) == 2


def test_il_file_rifiuta_due_parole_con_lo_stesso_slug(tmp_path):
    percorso = tmp_path / "parole.json"
    percorso.write_text(json.dumps({"parole": ["mela", "Mela"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="slug"):
        carica_parole(percorso)


def test_lo_slug_ripiega_accenti_e_apostrofo():
    assert slug_parola("Alpi") == slug_parola("alpi")
    assert slug_parola("papà") == "par_papa"
    assert slug_parola("l'ago") == "par_l_ago"
    assert "'" not in slug_parola("d'oro")


def test_il_file_rifiuta_una_parola_troppo_lunga(tmp_path):
    percorso = tmp_path / "parole.json"
    lunga = "a" * (config.SILVIA_LUNGHEZZA_MAX + 1)
    percorso.write_text(json.dumps({"parole": ["casa", lunga]}), encoding="utf-8")
    with pytest.raises(ValueError, match="lunga"):
        carica_parole(percorso)


def test_il_file_rifiuta_un_doppione(tmp_path):
    percorso = tmp_path / "parole.json"
    percorso.write_text(json.dumps({"parole": ["casa", "casa"]}), encoding="utf-8")
    with pytest.raises(ValueError, match="due volte"):
        carica_parole(percorso)


def test_il_file_rifiuta_un_json_senza_parole(tmp_path):
    percorso = tmp_path / "parole.json"
    percorso.write_text(json.dumps({"altro": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="parole"):
        carica_parole(percorso)


def test_sorteggia_su_un_corpus_vuoto_non_si_pianta():
    """Un corpus vuoto deve tornare una lista vuota, non bloccare l'app.

    Il ciclo di `sorteggia` estende `scelte` con fette di `disponibili`: a lista
    vuota non aggiungeva mai niente e la condizione d'uscita restava vera per
    sempre. Non un'eccezione ma un blocco totale, con l'unica uscita di ammazzare
    il processo -- il modo peggiore di fallire davanti a un bambino. A impedirlo
    c'era solo la validazione di `carica_parole`, tre livelli piu' su.

    Il test gira in un thread con scadenza, se no un difetto qui bloccherebbe la
    suite invece di farla fallire.
    """
    import threading

    esito = {}

    def prova():
        esito["scelte"] = Parole([]).sorteggia(3, 8)

    filo = threading.Thread(target=prova, daemon=True)
    filo.start()
    filo.join(timeout=5.0)

    assert not filo.is_alive(), "sorteggia() non termina su un corpus vuoto"
    assert esito["scelte"] == []


def test_senza_parole_della_lezione_non_ne_esce_nessuna_fuori_lezione():
    """R18 del piano di ottobre: l'ultima riserva lasciava cadere il filtro della
    lezione e tornava "bosco" a un bambino che conosce solo "a" e "l". Col corpus
    vero non succede (ogni lezione ha le sue parole), quindi il caso si costruisce:
    nessuna parola fatta solo di lettere ammesse, a nessuna lunghezza."""
    piccolo = Parole(["bosco", "neve"])
    scelte = piccolo.sorteggia(5, 4, random.Random(1), ammessi=set("al"))
    assert scelte == [], f"parole fuori lezione: {scelte}"
