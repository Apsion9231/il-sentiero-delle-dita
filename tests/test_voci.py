"""Test delle clip vocali e del registry dei suoni.

Nasce da due difetti veri, entrambi passati inosservati fino a una segnalazione
dell'educatrice, ed entrambi dello stesso tipo: qualcuno chiedeva una clip che
nessuno aveva mai messo nel manifesto, e il gestore suoni degrada in silenzio.

  * venti caratteri delle lezioni 8, 10 e 13-15 (`! " # $ ... @ [ ] £`) non
    avevano nessuna clip: l'esercizio Tasti e il gioco restavano muti;
  * la palette "monocromatica giallo su nero" chiedeva uno slug che il manifesto
    non conteneva, e dopo un clone pulito quella riga di Opzioni non parlava.

Qui si verifica che le tre tabelle -- i caratteri delle lezioni, la tabella dei
nomi, il manifesto -- dicano tutte la stessa cosa, e che ogni evento sonoro abbia
il suo file su disco.
"""
import array
import csv
import importlib.util
import json
import math
import os
import re
import string
import wave
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

import config
from audio.suoni import slug_frase, slug_lettera, slugs_lettera
from core import lezioni as mod_lezioni
from core import nomi_caratteri
from core.lezioni import carica_lezioni
from core.parole import slug_parola
from core import testo_parlato

RADICE = Path(__file__).resolve().parent.parent
MANIFESTO = RADICE / "scripts" / "voci_manifest.csv"
SORGENTI = sorted(
    [RADICE / "main.py"]
    + list((RADICE / "ui").glob("*.py"))
    + list((RADICE / "giochi").glob("*.py"))
)


@pytest.fixture(scope="module")
def slug_nel_manifesto() -> set[str]:
    righe = MANIFESTO.read_text(encoding="utf-8").splitlines()
    return {r.split(";", 1)[0].strip() for r in righe if r.strip()}


@pytest.fixture(scope="module")
def testo_nel_manifesto() -> dict[str, str]:
    """Slug -> testo che finira' in bocca al sintetizzatore.

    Letta con il modulo csv e non con uno split: i campi che contengono un ";"
    o una virgoletta vengono quotati, e lo split ingenuo restituirebbe le
    virgolette come parte del testo.
    """
    with MANIFESTO.open(encoding="utf-8", newline="") as f:
        return {slug: testo for slug, testo in csv.reader(f, delimiter=";")}


@pytest.fixture(scope="module")
def pool() -> set[str]:
    """Tutti i caratteri che le 15 lezioni possono chiedere di digitare."""
    lez = carica_lezioni()
    return lez.caratteri_fino_a(max(lez.numeri), escludi_spazi=False)


# --- nessun carattere muto ----------------------------------------------------
def test_ogni_carattere_delle_lezioni_ha_una_voce(pool):
    muti = sorted(c for c in pool if slug_lettera(c) is None)
    assert muti == [], f"caratteri senza clip vocale: {' '.join(muti)}"


def test_ogni_slug_dei_caratteri_esiste_nel_manifesto(pool, slug_nel_manifesto):
    mancanti = sorted(
        {s for c in pool for s in slugs_lettera(c)} - slug_nel_manifesto
    )
    assert mancanti == [], f"slug richiesti ma non generati: {mancanti}"


def test_i_tasti_che_non_sono_caratteri_hanno_una_voce(slug_nel_manifesto):
    # spazio, invio, i due MAIUSC e Alt Gr: il Tutorial e il Percorso li nominano.
    for token in mod_lezioni.VOCI_SPECIALI:
        slug = mod_lezioni.voce_di(token)
        assert slug is not None, token
        assert slug in slug_nel_manifesto, (token, slug)


def test_la_tabella_dei_nomi_e_il_manifesto_concordano(slug_nel_manifesto):
    for slug, _testo in nomi_caratteri.clip_da_generare():
        assert slug in slug_nel_manifesto, slug


# --- maiuscole ----------------------------------------------------------------
def test_la_minuscola_e_una_clip_sola():
    assert slugs_lettera("a") == ("let_a",)


def test_la_maiuscola_aggiunge_la_parola_maiuscola():
    assert slugs_lettera("A") == ("let_a", nomi_caratteri.SLUG_MAIUSCOLA)


def test_i_segni_non_sono_ne_maiuscoli_ne_minuscoli():
    assert slugs_lettera("@") == ("let_chiocciola",)
    assert slugs_lettera("7") == ("let_7",)


def test_due_clip_e_il_massimo_riproducibile(pool):
    # Il canale voce accoda esattamente una clip extra (audio/suoni.py::annuncia):
    # se un carattere ne chiedesse tre, la terza si perderebbe senza dirlo.
    assert max(len(slugs_lettera(c)) for c in pool) <= 2


# --- slug chiesti dalle scene -------------------------------------------------
_CHIAMATA = re.compile(r"annuncia\((.*?)\)", re.DOTALL)
_LETTERALE = re.compile(r"(?<![\w])\"([a-z0-9_]+)\"")
_FALLBACK = re.compile(r"fallback\s*=\s*\"([a-z0-9_]+)\"")


def test_ogni_slug_scritto_nelle_scene_esiste(slug_nel_manifesto):
    """Il test che avrebbe scoperto la palette muta.

    Legge i sorgenti e raccoglie gli slug scritti a mano dentro `annuncia(...)`.
    Restano fuori quelli calcolati (f-string, variabili): quelli li coprono i
    test sui caratteri e sulle frasi.
    """
    mancanti: list[tuple[str, str]] = []
    for sorgente in SORGENTI:
        testo = sorgente.read_text(encoding="utf-8")
        for argomenti in _CHIAMATA.findall(testo):
            fallback = _FALLBACK.search(argomenti)
            if fallback:
                assert fallback.group(1) in config.SUONI, (sorgente.name, fallback.group(1))
                argomenti = _FALLBACK.sub("", argomenti)
            for slug in _LETTERALE.findall(argomenti):
                if slug not in slug_nel_manifesto:
                    mancanti.append((sorgente.name, slug))
    assert mancanti == [], f"slug chiesti e mai generati: {mancanti}"


# --- suoni (non voce) ---------------------------------------------------------
def test_ogni_evento_sonoro_ha_il_suo_file():
    mancanti = [
        (evento, nome)
        for evento, nome in config.SUONI.items()
        if not (config.CARTELLA_AUDIO / nome).is_file()
    ]
    assert mancanti == [], f"eventi senza clip: {mancanti}"


def test_i_sorgenti_dei_suoni_registrati_sono_nel_repo():
    """Tre clip vengono da registrazioni, non dalla sintesi.

    Se i sorgenti spariscono, `genera_suoni.py` non le sa piu' rifare e il
    difetto salta fuori solo al prossimo rebuild.
    """
    sorgenti = RADICE / "sorgenti" / "suoni"
    for nome in ("campanacci_avvio.wav", "digitazione_corretta.wav",
                 "digitazione_scorretta.wav"):
        assert (sorgenti / nome).is_file(), nome


def test_le_clip_corte_sono_rifilate():
    """Niente silenzio in coda: fra le due clip di un annuncio passerebbe un secondo.

    Vale per ogni coppia annunciata in fila -- "a"+"maiuscola" nell'esercizio
    Tasti, "frasi"+"bloccato" nel Percorso -- perche' la seconda parte quando la
    prima e' finita davvero, coda di SAPI compresa (scripts/rifila_clip.py).

    Si misura il silenzio in coda, non la durata: fino al 30 ottobre 2026 il test
    pretendeva clip sotto il secondo, e "Parole e frasi" (1,13 s, tutta voce) lo
    faceva cadere senza nessun silenzio da rifilare.
    """
    import array
    import wave

    voce = config.CARTELLA_AUDIO / "voce"
    for nome in ("let_a.wav", "maiuscola.wav", "frasi.wav", "bloccato.wav",
                 "indietro.wav"):
        percorso = voce / nome
        if not percorso.is_file():
            pytest.skip("clip vocali non generate su questa macchina")
        with wave.open(str(percorso), "rb") as f:
            assert f.getsampwidth() == 2 and f.getnchannels() == 1
            frequenza = f.getframerate()
            campioni = array.array("h", f.readframes(f.getnframes()))
        soglia = max(abs(c) for c in campioni) * 0.05
        ultimo = max(i for i, c in enumerate(campioni) if abs(c) > soglia)
        coda = (len(campioni) - 1 - ultimo) / frequenza
        assert coda < 0.2, f"{nome}: {coda:.2f} s di silenzio in coda, non rifilato"


# --- antirimbalzo del focus ---------------------------------------------------
class CanaleFinto:
    """Conta le riproduzioni invece di suonarle."""

    def __init__(self):
        self.riproduzioni = 0
        self.in_attesa = None       # la clip accodata, come `Channel.get_queue`
        self.accodate: list = []

    def play(self, suono):
        self.riproduzioni += 1
        self.in_attesa = None

    def queue(self, suono):
        self.in_attesa = suono
        self.accodate.append(suono)

    def get_queue(self):
        return self.in_attesa

    def stop(self):
        self.in_attesa = None

    def set_volume(self, volume):
        pass

    def get_busy(self):
        return False


@pytest.fixture(scope="module")
def _gestore_pronto():
    # Costruirlo carica oltre mille clip: si fa una volta sola per il modulo.
    from audio.suoni import GestoreSuoni

    pygame.init()
    pygame.mixer.init()
    yield GestoreSuoni()
    pygame.mixer.quit()
    pygame.quit()


@pytest.fixture
def gestore(_gestore_pronto):
    """Lo stesso gestore, ma con i contatori e la memoria dell'antirimbalzo puliti."""
    _gestore_pronto._canale_voce = CanaleFinto()
    _gestore_pronto._canale_effetti = CanaleFinto()
    _gestore_pronto._ultimo_annuncio.clear()
    _gestore_pronto.interrompi_protezione()
    return _gestore_pronto


def _dette(g) -> int:
    return g._canale_voce.riproduzioni + g._canale_effetti.riproduzioni


def test_lo_stesso_annuncio_non_si_ripete_subito(gestore):
    """Il mouse sul bordo di un pulsante entra e esce: la voce non deve balbettare."""
    for _ in range(5):
        gestore.annuncia("indietro", fallback="cambio_schermata", antirimbalzo=5.0)
    assert _dette(gestore) == 1


def test_senza_antirimbalzo_si_ripete_sempre(gestore):
    """Il "Ripeti frase" deve poter rileggere la stessa frase all'infinito."""
    for _ in range(3):
        gestore.annuncia("indietro", fallback="cambio_schermata")
    assert _dette(gestore) == 3


def test_l_antirimbalzo_non_blocca_un_annuncio_diverso(gestore):
    gestore.annuncia("indietro", fallback="cambio_schermata", antirimbalzo=5.0)
    gestore.annuncia("frasi", fallback="cambio_schermata", antirimbalzo=5.0)
    assert _dette(gestore) == 2


# --- clip d'ingresso protetta -------------------------------------------------
# All'apertura SDL consegna subito un MOUSEMOTION con la posizione in cui il
# puntatore gia' si trovava: il focus finiva su una tessera a caso e la sua
# etichetta copriva il nome del software e i campanacci (segnalazione di
# Riccardo). Il focus ora aspetta, e non perde l'annuncio: lo dice dopo.
def test_il_focus_tace_mentre_suona_l_ingresso(gestore):
    gestore._proteggi(5.0)
    gestore.annuncia("nuovo_profilo", fallback="cambio_schermata", cede=True)
    assert _dette(gestore) == 0


def test_l_annuncio_rimandato_parte_a_ingresso_finito(gestore):
    gestore._proteggi(5.0)
    gestore.annuncia("nuovo_profilo", fallback="cambio_schermata", cede=True)
    gestore.aggiorna()               # ingresso ancora in corso: niente
    assert _dette(gestore) == 0
    gestore._protetta_fino = 0.0     # come se la clip fosse finita
    gestore.aggiorna()
    assert _dette(gestore) == 1
    gestore.aggiorna()               # e una volta sola
    assert _dette(gestore) == 1


def test_l_antirimbalzo_non_mangia_l_annuncio_rimandato(gestore):
    """Chi cede non deve segnare il proprio antirimbalzo: si bloccherebbe da se'."""
    gestore._proteggi(5.0)
    gestore.annuncia("nuovo_profilo", fallback="cambio_schermata",
                     antirimbalzo=config.ANTIRIMBALZO_VOCE_S, cede=True)
    gestore._protetta_fino = 0.0
    gestore.aggiorna()
    assert _dette(gestore) == 1


def test_l_ultimo_focus_e_quello_che_si_sente(gestore):
    """Passando su piu' pulsanti durante l'ingresso vale dove sta il mouse adesso."""
    gestore._proteggi(5.0)
    for slug in ("nuovo_profilo", "profili_salvati", "impostazioni"):
        gestore.annuncia(slug, fallback="cambio_schermata", cede=True)
    assert gestore._rimandato == (("impostazioni",), "cambio_schermata")
    gestore._protetta_fino = 0.0
    gestore.aggiorna()
    assert _dette(gestore) == 1


def test_un_tasto_premuto_toglie_la_precedenza_all_ingresso(gestore):
    """Il movimento del mouse non e' una scelta, un tasto o un clic si'."""
    gestore._proteggi(5.0)
    gestore.interrompi_protezione()
    gestore.annuncia("nuovo_profilo", fallback="cambio_schermata", cede=True)
    assert _dette(gestore) == 1


def test_un_annuncio_non_di_focus_passa_e_scarta_quello_in_attesa(gestore):
    """Cambiando schermata durante l'ingresso, la parola in attesa non c'entra piu'."""
    gestore._proteggi(5.0)
    gestore.annuncia("nuovo_profilo", fallback="cambio_schermata", cede=True)
    gestore.annuncia("impostazioni", fallback="cambio_schermata")
    assert _dette(gestore) == 1
    assert gestore._rimandato is None


def test_la_protezione_dura_quanto_la_clip_vera(gestore):
    """Nessun numero scelto a mano: la finestra e' la durata del file."""
    import wave

    gestore.riproduci("avvio", protetta=True)
    with wave.open(str(config.CARTELLA_AUDIO / config.SUONI["avvio"]), "rb") as f:
        durata = f.getnframes() / f.getframerate()
    residuo = gestore._protetta_fino - pygame.time.get_ticks() / 1000.0
    assert durata - 0.2 < residuo <= durata


def test_la_protezione_non_si_accorcia(gestore):
    """Titolo (1,5 s) e campanacci (3,3 s) partono insieme: vince il piu' lungo."""
    gestore._proteggi(5.0)
    prima = gestore._protetta_fino
    gestore._proteggi(0.5)
    assert gestore._protetta_fino == prima


# --- la voce si puo' spegnere (Impostazioni -> Sonoro) ------------------------
#
# Richiesta arrivata all'educatrice: il software le e' stato chiesto anche per
# bambini NON ipovedenti, a cui la voce che legge ogni etichetta non serve. Il
# punto delicato e' che spegnere la VOCE non deve spegnere i SUONI: senza il
# giusto e lo sbagliato della digitazione l'app perderebbe meta' del suo feedback,
# e la redline della ridondanza vale anche qui.
@pytest.fixture
def gestore_muto(gestore):
    gestore.voce_attiva = False
    yield gestore
    gestore.voce_attiva = True


def test_a_voce_spenta_nessuna_clip_parlata(gestore_muto):
    gestore_muto.annuncia("indietro")
    assert gestore_muto._canale_voce.riproduzioni == 0


def test_a_voce_spenta_gli_effetti_suonano_lo_stesso(gestore_muto):
    """Il giusto e lo sbagliato della digitazione, i campanacci, l'ululato: tutti
    gli eventi di config.SUONI sono campanelli, nessuno e' una parola."""
    for evento in ("corretto", "errore", "avvio", "gioco_luna_piena"):
        prima = _dette(gestore_muto)
        gestore_muto.riproduci(evento)
        assert _dette(gestore_muto) > prima, evento


def test_a_voce_spenta_resta_il_suono_di_ripiego(gestore_muto):
    """Il focus non diventa muto: il ripiego e' un campanello, non una voce, ed e'
    l'unico segnale che resta a chi sposta la selezione."""
    gestore_muto.annuncia("indietro", fallback="cambio_schermata")
    assert gestore_muto._canale_effetti.riproduzioni == 1
    assert gestore_muto._canale_voce.riproduzioni == 0


def test_a_voce_accesa_la_clip_parla(gestore):
    """Il gemello del primo: se no quello passerebbe anche con l'audio rotto."""
    gestore.annuncia("indietro")
    assert gestore._canale_voce.riproduzioni == 1


def test_a_voce_spenta_le_battute_durano_uguale(gestore):
    """Le tre schermate parlate (parete, pastore, guida) misurano quanto tenere a
    schermo una battuta con `durata_voce`: a voce spenta il bambino deve avere lo
    stesso tempo per LEGGERLA. Si spegne la riproduzione, non la misura."""
    slug = config.PARETE_SLUG_INTRO_1
    acceso = gestore.durata_voce(slug)
    assert acceso > 0.0, "la clip di riferimento non e' caricata: il test non prova nulla"
    gestore.voce_attiva = False
    try:
        assert gestore.durata_voce(slug) == acceso
    finally:
        gestore.voce_attiva = True


def test_ogni_evento_sonoro_e_un_suono_non_una_voce():
    """La separazione su cui poggia tutto: la voce passa da `annuncia`, gli
    effetti da `riproduci`, e nessun evento di config.SUONI e' una clip parlata --
    EVENTI_VOCE dice solo su quale CANALE suonano (voce monofonica), non che siano
    parole. Se un domani entrasse fra i suoni un file di parlato, spegnere la voce
    non lo zittirebbe.
    """
    parlate = {r.split(";", 1)[0].strip() + ".wav"
               for r in MANIFESTO.read_text(encoding="utf-8").splitlines() if r.strip()}
    intrusi = sorted(f for f in config.SUONI.values() if f in parlate)
    assert intrusi == [], f"eventi sonori che sono clip parlate: {intrusi}"


def test_nessun_file_audio_ereditato_dal_programma_originale():
    """I cinque WAV del programma originale sono stati sostituiti: non devono tornare."""
    ereditati = {"Avvio.wav", "Conferma.wav", "Errore.wav", "avviso1.wav", "avviso2.wav"}
    presenti = {p.name for p in config.CARTELLA_AUDIO.glob("*.wav")}
    assert not (ereditati & presenti)
    assert not (ereditati & set(config.SUONI.values()))


# --- il manifesto dice quello che deve dire -----------------------------------
#
# Nasce dalle sei segnalazioni del 23 agosto 2026 sul sistema vocale. Il testo
# che va a SAPI e' un artefatto generato: se resta indietro rispetto ai dati,
# non cade niente -- la clip dice semplicemente la cosa sbagliata, e ce ne si
# accorge solo mettendo le cuffie.
def _generatore():
    """Importa scripts/genera_manifesto_voci.py, che un pacchetto non e'."""
    percorso = RADICE / "scripts" / "genera_manifesto_voci.py"
    spec = importlib.util.spec_from_file_location("genera_manifesto_voci", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_il_manifesto_e_aggiornato(tmp_path, monkeypatch):
    """Rigenerarlo non deve produrre nessuna differenza.

    E' il difetto classico di questa catena: si tocca dati/lezioni.json o un
    testo di config e ci si dimentica di rifare il manifesto. Il test lo scrive
    in una cartella temporanea, mai sopra quello vero.
    """
    gen = _generatore()
    copia = tmp_path / "voci_manifest.csv"
    monkeypatch.setattr(gen, "USCITA", copia)
    gen.main()
    assert copia.read_text(encoding="utf-8") == MANIFESTO.read_text(encoding="utf-8"), (
        "manifesto non aggiornato: lancia python scripts/genera_manifesto_voci.py"
    )


def test_ogni_tasto_nuovo_ha_un_nome_parlato():
    """Nessuna voce di `nuovi` puo' restare senza la clip che la nomina."""
    lez = carica_lezioni()
    senza = []
    for numero in lez.numeri:
        for voce in lez.tasti_da_mostrare(numero):
            if (mod_lezioni.voce_di(voce) or slug_lettera(voce)) is None:
                senza.append(f"L{numero}:{voce}")
    assert senza == [], f"tasti nuovi senza nome parlato: {' '.join(senza)}"


def test_ogni_lezione_annuncia_i_suoi_tasti_nuovi(testo_nel_manifesto):
    """La clip del Percorso dice "Lezione 3. Tasti nuovi: gi, acca, u, erre."

    Richiesta dell'educatrice (23 agosto 2026). Il nome di ogni tasto si
    verifica passando per la clip che lo nomina nel Tutorial: la parola deve
    essere la stessa nelle due schermate, se no il bambino sente due nomi per
    lo stesso tasto.

    Le lettere semplici sono l'eccezione: la loro clip dice la lettera ("n"),
    l'elenco dice il nome ("enne"), e il perche' sta nel test qui sotto.
    """
    lez = carica_lezioni()
    nomi_lettera = _generatore().NOME_LETTERA
    for numero in lez.numeri:
        detto = testo_nel_manifesto[f"lezione_{numero}"]
        assert detto.startswith(f"Lezione {numero}."), detto
        for voce in lez.tasti_da_mostrare(numero):
            slug = mod_lezioni.voce_di(voce) or slug_lettera(voce)
            nome = nomi_lettera.get(voce) or testo_nel_manifesto[slug].lower()
            assert nome in detto.lower(), f"lezione {numero}: manca '{nome}' in '{detto}'"


def test_nessuna_lezione_nomina_una_consonante_nuda(testo_nel_manifesto):
    """Dentro l'elenco dei tasti nuovi le lettere si scrivono per esteso.

    Difetto vero, segnalato dall'educatrice: "Lezione 5. Tasti nuovi: q, z, p,
    n." finiva letta "... pi, NUMERO", perche' per SAPI "n." e' l'abbreviazione
    di "numero". Una consonante sola dentro una frase e' sempre a rischio di
    essere espansa cosi'; scritta per esteso non c'e' piu' niente da espandere.

    Le vocali non entrano nel controllo: il loro nome E' la lettera.
    """
    lez = carica_lezioni()
    consonanti = "".join(c for c in "bcdfghjklmnpqrstvwxyz"
                         if c not in _generatore().SI_DICONO_DA_SE)
    for numero in lez.numeri:
        detto = testo_nel_manifesto[f"lezione_{numero}"].lower()
        nude = re.findall(rf"\b[{consonanti}]\b", detto)
        assert nude == [], f"lezione {numero} dice lettere nude {nude}: '{detto}'"


def test_i_nomi_delle_lettere_sono_nomi(testo_nel_manifesto):
    """La tabella dei nomi deve dire davvero un nome, non la lettera.

    Senza questo, riportare "enne" a "n" dentro `NOME_LETTERA` rimetterebbe il
    difetto e il test qui sopra continuerebbe a passare: prende i nomi da li'.
    """
    gen = _generatore()
    nomi_lettera = gen.NOME_LETTERA
    assert set(nomi_lettera) == set(string.ascii_lowercase)
    for lettera, nome in nomi_lettera.items():
        if lettera in gen.SI_DICONO_DA_SE:
            assert nome == lettera, f"'{lettera}' si dice da se': non si scrive '{nome}'"
        else:
            assert len(nome) > 1, f"la lettera {lettera} non ha un nome: '{nome}'"
    # Le vocali si dicono da se' perche' il loro nome E' la vocale; la "q" perche'
    # nessuna grafia del suo nome ("cu", "qu", "ku") SAPI la legge come la lettera
    # -- misurato l'11 settembre 2026 dopo una segnalazione di Riccardo, che
    # sentiva "un suono informe". E' un'eccezione misurata, non una dimenticanza.
    assert gen.SI_DICONO_DA_SE == "aeiouq"


def test_i_due_maiusc_non_si_annunciano_uguali(testo_nel_manifesto):
    """MAIUSC destro e sinistro sono TASTI diversi e vanno detti diversi.

    Segnalato dall'educatrice: le lezioni 7 e 8 insegnano i due MAIUSC, e
    dicevano tutt'e due "maiuscolo". Le lezioni si cercano nei dati e non si
    scrivono qui: la 7 e la 8 sono un fatto di `dati/lezioni.json`.
    """
    lez = carica_lezioni()
    assert mod_lezioni.voce_di(mod_lezioni.NUOVO_MAIUSC_DX) !=         mod_lezioni.voce_di(mod_lezioni.NUOVO_MAIUSC_SX)
    atteso = {mod_lezioni.NUOVO_MAIUSC_DX: "destro",
              mod_lezioni.NUOVO_MAIUSC_SX: "sinistro"}
    trovati = 0
    for numero in lez.numeri:
        detto = testo_nel_manifesto[f"lezione_{numero}"].lower()
        for voce, mano in atteso.items():
            if voce in lez.tasti_da_mostrare(numero):
                trovati += 1
                altra = "sinistro" if mano == "destro" else "destro"
                assert f"maiuscolo {mano}" in detto, detto
                assert altra not in detto, detto
    assert trovati == 2, "i due MAIUSC non stanno piu' in due lezioni diverse"


def test_le_frasi_nominano_i_segni(testo_nel_manifesto):
    """Le frasi passano da core/testo_parlato.py: i segni si sentono."""
    dati = json.loads((RADICE / "dati" / "lezioni.json").read_text(encoding="utf-8"))
    frasi = [f for lezione in dati["lezioni"] for f in lezione.get("frasi", [])]
    for frase in frasi:
        atteso = testo_parlato.testo_per_voce(frase)
        assert testo_nel_manifesto[slug_frase(frase)] == atteso


def test_le_battute_della_guida_restano_prosa(testo_nel_manifesto):
    assert testo_nel_manifesto[config.SILVIA_SLUG_INTRO] == config.SILVIA_FUMETTO_INTRO
    assert testo_nel_manifesto[config.SILVIA_SLUG_RIFUGIO] == config.SILVIA_FUMETTO_RIFUGIO


def test_le_parole_del_gioco_restano_parole(testo_nel_manifesto):
    parole = json.loads(
        (RADICE / "dati" / "parole.json").read_text(encoding="utf-8")
    )["parole"]
    for parola in parole:
        assert testo_nel_manifesto[slug_parola(parola)] == parola


# --- la coda della voce (7 novembre 2026) -------------------------------------
# pygame tiene UNA clip in attesa dietro quella che suona: per dire tre clip in
# fila (le Istruzioni: "punto esclamativo - mignolo sinistro - maiuscolo destro")
# le altre aspettano nel gestore, che le passa a pygame una alla volta.
def test_tre_clip_si_dicono_tutte_in_ordine(gestore):
    slugs = ("let_esclamativo", "mignolo_sinistro", "maiuscolo_destro")
    voci = [gestore._voci[s] for s in slugs]
    gestore.annuncia(*slugs)
    canale = gestore._canale_voce
    assert canale.riproduzioni == 1 and canale.accodate == voci[1:2]
    gestore.aggiorna()                   # la seconda non e' ancora partita: niente
    assert canale.accodate == voci[1:2]
    canale.in_attesa = None              # la seconda e' partita
    gestore.aggiorna()
    assert canale.accodate == voci[1:3]
    canale.in_attesa = None
    gestore.aggiorna()                   # e non ne arriva una quarta
    assert canale.accodate == voci[1:3]


def test_un_annuncio_nuovo_butta_la_coda_del_vecchio(gestore):
    """Il bambino chiede un altro tasto: la terza clip del primo non deve uscire dopo."""
    gestore.annuncia("let_esclamativo", "mignolo_sinistro", "maiuscolo_destro")
    gestore.annuncia("let_f", "indice_sinistro")
    canale = gestore._canale_voce
    canale.in_attesa = None
    gestore.aggiorna()
    assert gestore._voci["maiuscolo_destro"] not in canale.accodate


def test_fermare_la_voce_butta_la_coda(gestore):
    gestore.annuncia("let_esclamativo", "mignolo_sinistro", "maiuscolo_destro")
    gestore.ferma_voce()
    gestore.aggiorna()
    assert gestore._voci["maiuscolo_destro"] not in gestore._canale_voce.accodate


# --- il volume delle clip (7 novembre 2026) -----------------------------------
# "chiocciola" stava 7 dB sotto la mediana delle clip, e subito dopo veniva un
# "Alt Gr" forte: l'educatrice sentiva solo quello. `genera_voci_gemini.py
# livella` alza le clip troppo basse; qui si controlla che nessuna lo sia
# tornata. Stessa misura dello script (il parlato: finestre di 20 ms sopra un
# decimo della piu' forte), scritta senza numpy, che il .venv non ha.
LIVELLO_MINIMO_DB = -24.0   # scripts/genera_voci_gemini.py::LIVELLO_MINIMO_DB


def _livello_db(percorso) -> float:
    with wave.open(str(percorso), "rb") as f:
        frequenza = f.getframerate()
        x = array.array("h", f.readframes(f.getnframes()))
    n = frequenza // 50
    quadrati = [c * c for c in x]
    somme = [0]
    for q in quadrati:
        somme.append(somme[-1] + q)
    meta = n // 2
    inviluppo = [(somme[min(len(x), i + n - meta)] - somme[max(0, i - meta)]) / n
                 for i in range(len(x))]
    soglia = max(inviluppo) * 0.01          # un decimo, ma sulle ampiezze: al quadrato
    parlato = [q for q, e in zip(quadrati, inviluppo) if e > soglia]
    return 10 * math.log10(sum(parlato) / len(parlato) / 32768 ** 2)


def test_nessuna_clip_corta_e_troppo_bassa():
    """Le clip di un carattere, di un dito o di un tasto (le frasi sono lunghe da misurare
    senza numpy, e lo script le livella con la stessa regola)."""
    cartella = config.CARTELLA_AUDIO / "voce"
    if not cartella.is_dir():
        pytest.skip("clip vocali non generate su questa macchina")
    corte = [p for p in cartella.glob("*.wav")
             if p.stem.startswith(("let_", "num_", "tasto_", "maiuscolo_"))
             or p.stem in ("spazio", "pollice") or p.stem.endswith(("_destro", "_sinistro"))]
    assert len(corte) > 50
    basse = {p.stem: round(_livello_db(p), 1) for p in corte}
    basse = {s: l for s, l in basse.items() if l < LIVELLO_MINIMO_DB - 0.5}
    assert not basse
