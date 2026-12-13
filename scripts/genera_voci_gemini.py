"""Le clip vocali con la voce "Fola" della sintesi vocale di Gemini (dal 12 ottobre 2026).

E' lo script che ha fatto le 851 clip di `assets/audio/voce/` e quello da usare per rifarne
qualcuna. Le prove e le scelte d'ascolto che stanno dietro a ogni numero di questo file sono in
`documenti/voci/Gemini-TTS.md`; il riassunto per chi tocca le clip in `note/audio/clip-vocali.md`.

Serve un Python con **numpy e scipy** (non quello del .venv dell'app, che non li ha e non deve
averli): per esempio il Python installato nel sistema, con `pip install numpy scipy`.

    python scripts/genera_voci_gemini.py rifai let_v par_buona     # rifa' quelle clip
    python scripts/genera_voci_gemini.py mancanti                  # le clip del manifesto che mancano
    python scripts/genera_voci_gemini.py tutte                     # tutte da capo (~50 richieste)
    python scripts/genera_voci_gemini.py livella                   # alza le clip troppo basse (niente Gemini)
    aggiungere --prova per vedere le richieste che farebbe, senza chiamare niente

**Ogni giro di chiamate si chiede a Riccardo prima**, e prima si contano le richieste: il progetto
Google ne ha 100 AL GIORNO (si azzerano alle 9 italiane), 10 al minuto. Lo script stampa quante
ne servono; i limiti stanno in `documenti/voci/Gemini-TTS.md`, "Limiti di Google".

Come escono le clip (tutte scelte di Riccardo all'ascolto, 12 ottobre 2026):
- le **26 lettere**: una richiesta per lettera, testo = nome italiano ("elle", "cappa"; J "gei",
  V "vi", O scritta "o'" accentata con lo Style che chiede la o aperta), poi accelerate quanto
  basta perche' la voce duri quanto quella di Elsa (`ELSA_LETTERE`);
- **tutto il resto a gruppi**, una clip per riga in una sola richiesta, tagliato sulle pause e
  **non accelerato**: in gruppo Gemini legge gia' alla velocita' di Elsa, da sola no. Per questo
  anche una clip rifatta da sola entra in un gruppo, completato con clip di riempimento che poi
  si buttano;
- silenzio rifilato come `rifila_clip.py` (20 ms in testa, 60 in coda), 16 kHz mono 16 bit;
- **livellate**: una clip che esce piu' bassa di `LIVELLO_MINIMO_DB` si alza fino a
  `LIVELLO_OBIETTIVO_DB` (7 novembre 2026: "chiocciola" stava 7 dB sotto le altre e, seguita da un
  "Alt Gr" forte, l'educatrice sentiva solo quello). `livella` fa lo stesso sulle clip gia' fatte;
- le battute di **pastore, rifugista e bambino** (`BATTUTE`) hanno una voce maschile loro
  (`PERSONAGGI`, 30 ottobre 2026): una richiesta per personaggio, senza riempimento.

`rifai` e `mancanti` scrivono subito in `assets/audio/voce/` (git tiene le versioni vecchie) e
lasciano in `build/voce_gemini/<data-ora>/` le registrazioni grezze, le clip di prima e
`ascolta.html` per confrontarle. Dopo aver aggiunto o tolto clip, `genera_manifesto_voci.py`
prima e la caccia alle orfane dopo (vedi CLAUDE.md, "Trappole", Audio).
"""
from __future__ import annotations

import csv
import html
import re
import shutil
import sys
import time
import wave
from datetime import datetime
from pathlib import Path

try:
    import numpy as np
    from scipy.signal import resample_poly
except ImportError:
    raise SystemExit("Servono numpy e scipy: usa il Python di sistema, non quello del .venv "
                     "(vedi l'intestazione di questo file)")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gemini_tts  # noqa: E402

RADICE = Path(__file__).resolve().parent.parent
MANIFESTO = RADICE / "scripts" / "voci_manifest.csv"
VOCE_DIR = RADICE / "assets" / "audio" / "voce"
LAVORO = RADICE / "build" / "voce_gemini"

VOCE = "Fola"   # in libreria e' `en-us-fola`; il filtro "Italian" di AI Studio la mostra perche' parla italiano
STILE = "Leggi con calma e con calore, come una maestra che parla a un bambino di sette anni"
STILE_O = STILE + ". Pronuncia la o bella aperta, come in 'oca' e 'orso', non chiusa."
ISTRUZIONI_GRUPPO = (". Ogni riga e' una frase a se': leggila da sola, con la sua intonazione"
                     " completa, come se fosse l'unica. Fra una riga e l'altra fai una pausa lunga,"
                     " di almeno un secondo. Non leggere le righe come un elenco.")
STILE_GRUPPO = STILE + ISTRUZIONI_GRUPPO

# I personaggi che parlano con una voce loro, maschile (scelte da Riccardo il 30 ottobre 2026
# all'ascolto di tre candidate per ciascuno, `Mock Giochi/Prototipi Voce/Gemini/voci_maschili/`).
# Fra le voci it-IT della libreria non ce n'e' nessuna di bambino: il bambino e' la voce piu'
# giovane (22 anni) a cui lo stile chiede di parlare come un bambino. Tutto il resto resta Fola.
PERSONAGGI = {
    "pastore": ("it-it-storyteller-5", "Parla come un anziano pastore di montagna, bonario e "
                "allegro, che si rivolge a un bambino di sette anni"),
    "rifugista": ("it-it-training-2", "Parla come un rifugista di montagna gentile e "
                  "incoraggiante, che si rivolge a un bambino di sette anni"),
    "bambino": ("it-it-tutor-8", "Parla come un bambino di otto anni: voce giovane, acuta, "
                "allegra ed entusiasta"),
}
BATTUTE = {
    "pastore_intro": "pastore", "pastore_maglione": "pastore",
    "parete_intro_1": "rifugista", "parete_intro_3": "rifugista", "parete_vetta_1": "rifugista",
    "parete_intro_2": "bambino", "parete_vetta_2": "bambino",
}

NOMI_LETTERE = {
    "a": "a", "b": "bi", "c": "ci", "d": "di", "e": "e", "f": "effe", "g": "gi",
    "h": "acca", "i": "i", "j": "gei", "k": "cappa", "l": "elle", "m": "emme",
    "n": "enne", "o": "ò", "p": "pi", "q": "cu", "r": "erre", "s": "esse", "t": "ti",
    "u": "u", "v": "vi", "w": "doppia vu", "x": "ics", "y": "ipsilon", "z": "zeta",
}
# Durata della VOCE (senza silenzio) delle lettere di Elsa, misurata sulle sue clip il 12
# ottobre 2026 prima di sostituirle: e' il metro a cui si allinea ogni lettera di Fola.
ELSA_LETTERE = {
    "a": 0.1311, "b": 0.2628, "c": 0.2717, "d": 0.2368, "e": 0.1485, "f": 0.4122, "g": 0.3067,
    "h": 0.4312, "i": 0.1458, "j": 0.3291, "k": 0.4843, "l": 0.3839, "m": 0.4195, "n": 0.3848,
    "o": 0.1518, "p": 0.2172, "q": 0.2046, "r": 0.4186, "s": 0.4488, "t": 0.2381, "u": 0.1444,
    "v": 0.2489, "w": 0.8029, "x": 0.4613, "y": 0.7393, "z": 0.5271,
}

# Eccezioni chieste da Riccardo all'ascolto. Valgono per la registrazione su cui sono state
# misurate: se la clip si rifa', si riascolta e si ricontrolla il numero.
TESTI_PER_GEMINI = {
    "par_buona": "buona",    # "Buona" usciva come un'esclamazione lunga
    # Il "Brr" si allungava e si mangiava la "virgola" (tre registrazioni su tre, 7 novembre
    # 2026): il "!" e le virgole servono solo da pausa, le parole sono le stesse del manifesto
    "frase_404e542b": "Brr! Virgola, che gelo, punto esclamativo",
}
ACCELERA_A_PARTE = {"par_buona": 1.34}       # e anche minuscola restava 1,76 volte Elsa

# Quante clip per richiesta, per tipo (12 ottobre 2026: 46 richieste per 825 clip, nessun errore).
TAGLIA_GRUPPO = {"frase": 16, "parola": 30, "corta": 25, "lunga": 9}
MINIMO_GRUPPO = 4          # sotto, si aggiungono clip di riempimento
PASSO_S = 6.3              # fra l'inizio di due richieste: 10 al minuto con margine
FREQUENZA = 16000
SOGLIA = 0.02              # come rifila_clip.py: frazione del picco sotto la quale e' silenzio
MARGINE_TESTA_S = 0.020
MARGINE_CODA_S = 0.060
# Il livello della voce si misura sul PARLATO, non sul file intero: le finestre di 20 ms piu'
# forti di un decimo della piu' forte (cosi' il silenzio fra le parole non abbassa la media di
# una frase lunga). Misurate cosi', il 7 novembre 2026 le 859 clip avevano la mediana a -19,9 dB
# e il decimo piu' basso sotto -23. Si alza solo chi sta sotto il minimo, e lo si porta alla
# mediana, mai oltre il picco: i livelli fra minimo e mediana Riccardo li ha gia' sentiti.
LIVELLO_MINIMO_DB = -24.0
LIVELLO_OBIETTIVO_DB = -20.0
PICCO_MASSIMO_DB = -1.0


# --- il manifesto e cosa si manda a Gemini ------------------------------------------------

def manifesto() -> dict[str, str]:
    with open(MANIFESTO, encoding="utf-8") as f:
        return {r[0]: r[1] for r in csv.reader(f, delimiter=";") if len(r) >= 2}


def lettera(slug: str) -> str | None:
    m = re.fullmatch(r"let_([a-z])", slug)
    return m.group(1) if m else None


def tipo(slug: str, testo: str) -> str:
    if slug.startswith("frase_") and slug != "frase_completata":
        return "frase"
    if slug.startswith("par_"):
        return "parola"
    return "lunga" if re.search(r"[.!?]\s+\S", testo) else "corta"


def da_dire(slug: str, testo: str) -> str:
    if slug in TESTI_PER_GEMINI:
        return TESTI_PER_GEMINI[slug]
    c = lettera(slug)
    if c:
        return NOMI_LETTERE[c]
    if slug.startswith("lezione_"):
        # nelle lezioni la q sta nuda fra i nomi delle altre lettere (per SAPI era meglio cosi')
        return re.sub(r"(?<![\w'])q(?![\w'])", "cu", testo)
    return testo


# --- le richieste ------------------------------------------------------------------------

def pianifica(slugs: list[str], testi: dict[str, str]) -> list[dict]:
    """Le richieste da fare: una per lettera, una per personaggio, le altre a gruppi per tipo.

    Le battute di un personaggio vanno tutte in una richiesta, senza riempimento: sono poche,
    e il riempimento verrebbe da un'altra voce.
    """
    richieste = [{"id": s, "slugs": [s], "lettera": True} for s in slugs if lettera(s)]
    for chi in PERSONAGGI:
        sue = [s for s in slugs if BATTUTE.get(s) == chi]
        if sue:
            richieste.append({"id": f"{chi}_01", "slugs": sue, "lettera": False,
                              "personaggio": chi})
    per_tipo: dict[str, list[str]] = {}
    for s in slugs:
        if not lettera(s) and s not in BATTUTE:
            per_tipo.setdefault(tipo(s, testi[s]), []).append(s)
    for k, ss in per_tipo.items():
        n = TAGLIA_GRUPPO[k]
        for i in range(0, len(ss), n):
            pezzo = ss[i:i + n]
            riempi = []
            if len(pezzo) < MINIMO_GRUPPO:
                altri = [s for s in testi if not lettera(s) and s not in slugs
                         and s not in BATTUTE and tipo(s, testi[s]) == k and (VOCE_DIR / f"{s}.wav").exists()]
                riempi = altri[:MINIMO_GRUPPO - len(pezzo)]
            richieste.append({"id": f"{k}_{i // n + 1:02d}", "slugs": pezzo + riempi,
                              "riempimento": riempi, "lettera": False})
    return richieste


def chiama(testo: str, voce: str, stile: str, dest: Path, ultimo: list[float]) -> None:
    """Una richiesta, col passo fra le chiamate e i 429 di Google."""
    while True:
        time.sleep(max(0.0, ultimo[0] + PASSO_S - time.monotonic()))
        ultimo[0] = time.monotonic()
        try:
            gemini_tts.salva_wav(gemini_tts.sintetizza(testo, voce, stile), dest)
            return
        except RuntimeError as e:
            msg = str(e)
            if msg.startswith("HTTP 429") and re.search(r"per ?day|PerDay|daily", msg, re.I):
                raise SystemExit("LIMITE GIORNALIERO di Google raggiunto: si riprende rilanciando "
                                 "dopo le 9 (ora italiana); le richieste gia' fatte restano.\n"
                                 + msg[:400])
            if msg.startswith("HTTP 429"):
                m = re.search(r'"retryDelay":\s*"(\d+)', msg)
                pausa = int(m.group(1)) + 2 if m else 60
                print(f"  Google chiede di rallentare: aspetto {pausa} s", flush=True)
                time.sleep(pausa)
                continue
            raise


def genera(richieste: list[dict], testi: dict[str, str], cartella: Path) -> None:
    """Fa le richieste che mancano in `cartella` (si puo' rilanciare: riprende)."""
    cartella.mkdir(parents=True, exist_ok=True)
    da_fare = [r for r in richieste if not (cartella / f"{r['id']}.wav").exists()]
    ultimo = [0.0]
    for n, r in enumerate(da_fare, 1):
        voce = VOCE
        if r["lettera"]:
            stile = STILE_O if r["slugs"][0] == "let_o" else STILE
        elif r.get("personaggio"):
            voce, stile = PERSONAGGI[r["personaggio"]]
            stile += ISTRUZIONI_GRUPPO
        else:
            stile = STILE_GRUPPO
        testo = "\n".join(da_dire(s, testi[s]) for s in r["slugs"])
        for tentativo in (1, 2):
            try:
                chiama(testo, voce, stile, cartella / f"{r['id']}.wav", ultimo)
                break
            except RuntimeError as e:
                print(f"  {r['id']}: errore {tentativo} {str(e)[:200]}", flush=True)
                if tentativo == 2:
                    raise SystemExit("due errori di fila: mi fermo (rilanciando riprende)")
                time.sleep(15)
        print(f"[{n}/{len(da_fare)}] {r['id']}: {len(r['slugs'])} clip", flush=True)


# --- l'audio -----------------------------------------------------------------------------

def leggi(percorso: Path) -> tuple[np.ndarray, int]:
    with wave.open(str(percorso)) as w:
        return (np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64),
                w.getframerate())


def scrivi(percorso: Path, y: np.ndarray) -> None:
    with wave.open(str(percorso), "wb") as o:
        o.setnchannels(1)
        o.setsampwidth(2)
        o.setframerate(FREQUENZA)
        o.writeframes(y.tobytes())


def estremi_voce(x: np.ndarray) -> tuple[int, int]:
    idx = np.nonzero(np.abs(x) >= np.abs(x).max() * SOGLIA)[0]
    return int(idx[0]), int(idx[-1])


def durata_voce(percorso: Path) -> float:
    x, sr = leggi(percorso)
    p, u = estremi_voce(x)
    return (u - p) / sr


def wsola(x: np.ndarray, fattore: float, sr: int) -> np.ndarray:
    """Accelera di `fattore` senza cambiare l'altezza (finestre di 30 ms che si agganciano)."""
    fin = int(0.030 * sr)
    hs = fin // 2
    ha = int(round(hs * fattore))
    tol = int(0.010 * sr)
    w = np.hanning(fin)
    n_out = int(len(x) / fattore) + fin
    y = np.zeros(n_out + fin)
    norm = np.zeros(n_out + fin)
    xp = np.concatenate([np.zeros(tol), x, np.zeros(fin + tol + ha)])
    pos_in, pos_out, delta = 0, 0, 0
    while pos_in + delta + fin + tol < len(xp) - tol and pos_out + fin < len(y):
        inizio = tol + pos_in + delta
        y[pos_out:pos_out + fin] += xp[inizio:inizio + fin] * w
        norm[pos_out:pos_out + fin] += w
        naturale = xp[inizio + hs:inizio + hs + fin]
        pos_in += ha
        pos_out += hs
        base = tol + pos_in
        cand = xp[base - tol:base + tol + fin]
        if len(cand) < 2 * tol + fin or len(naturale) < fin:
            break
        delta = int(np.argmax(np.correlate(cand, naturale, "valid"))) - tol
    norm[norm < 1e-6] = 1
    return (y / norm)[:int(len(x) / fattore)]


def finisci(x: np.ndarray, sr: int, fattore: float) -> np.ndarray:
    """Accelera la sola voce, rimette i margini di silenzio, porta a 16 kHz 16 bit."""
    p, u = estremi_voce(x)
    voce = wsola(x[p:u + 1], fattore, sr) if fattore > 1 else x[p:u + 1]
    y = np.concatenate([x[max(0, p - int(sr * MARGINE_TESTA_S)):p], voce,
                        x[u + 1:u + 1 + int(sr * MARGINE_CODA_S)]])
    if sr != FREQUENZA:
        y = resample_poly(y, FREQUENZA, sr)
    return np.clip(np.round(livella(y, FREQUENZA)), -32768, 32767).astype("<i2")


def livello_db(x: np.ndarray, sr: int) -> float:
    """Il livello del parlato in dB rispetto al fondo scala (vedi LIVELLO_MINIMO_DB)."""
    x = x / 32768.0
    n = max(1, sr // 50)
    inviluppo = np.sqrt(np.convolve(x ** 2, np.ones(n) / n, "same"))
    parlato = x[inviluppo > inviluppo.max() * 0.1]
    return float(20 * np.log10(np.sqrt((parlato ** 2).mean()) + 1e-12))


def guadagno_db(x: np.ndarray, sr: int) -> float:
    """Di quanti dB va alzata una clip: zero se non e' troppo bassa."""
    livello = livello_db(x, sr)
    if livello >= LIVELLO_MINIMO_DB:
        return 0.0
    picco = float(20 * np.log10(np.abs(x).max() / 32768.0 + 1e-12))
    return max(0.0, min(LIVELLO_OBIETTIVO_DB - livello, PICCO_MASSIMO_DB - picco))


def livella(x: np.ndarray, sr: int) -> np.ndarray:
    return x * 10 ** (guadagno_db(x, sr) / 20)


def livella_esistenti(prova: bool) -> None:
    """Alza le clip troppo basse di `assets/audio/voce/`. Niente rete: legge e riscrive i WAV."""
    alzate = []
    for percorso in sorted(VOCE_DIR.glob("*.wav")):
        x, sr = leggi(percorso)
        g = guadagno_db(x, sr)
        if g < 0.5:            # mezzo dB non si sente: il file resta com'e', byte per byte
            continue
        alzate.append((percorso.stem, livello_db(x, sr), g))
        if not prova:
            scrivi(percorso, np.clip(np.round(x * 10 ** (g / 20)), -32768, 32767).astype("<i2"))
    for slug, livello, g in alzate:
        print(f"{slug:28s} {livello:6.1f} dB  +{g:4.1f}")
    print(f"{len(alzate)} clip {'da alzare' if prova else 'alzate'}.")


# --- il taglio dei gruppi ----------------------------------------------------------------

PAUSA_MIN_S = 0.15     # piu' corte sono fra due sillabe, non fra due clip
PREMIO_PAUSA = 4.0     # per secondo di pausa (fino a 1,2 s)
TOLLERANZA = 0.5       # sul logaritmo del rapporto di durata: 1,65 volte = costo 1


def pause(x: np.ndarray, sr: int) -> tuple[list[dict], float]:
    """Le pause fra due pezzi di voce, e quanta voce c'e' in tutto (in secondi)."""
    passo = int(0.010 * sr)
    rms = np.sqrt(np.convolve(x ** 2, np.ones(passo) / passo, "same"))[::passo]
    zitto = rms < rms.max() * SOGLIA
    risultato, i, voce = [], 0, 0
    while i < len(zitto):
        if zitto[i]:
            j = i
            while j < len(zitto) and zitto[j]:
                j += 1
            if i > 0 and j < len(zitto):
                risultato.append({"a": i * passo, "b": j * passo, "dur": (j - i) / 100,
                                  "voce_prima": voce / 100})
            i = j
        else:
            voce += 1
            i += 1
    return risultato, voce / 100


def scegli_tagli(pp: list[dict], voce_tot: float, attese: list[float]) -> list[int] | None:
    """Le n-1 pause di taglio: lunghe, e tali che ogni pezzo duri quanto previsto.

    Il confronto si fa PEZZO PER PEZZO (durata di ogni clip contro la sua attesa), non sulle
    posizioni accumulate: su trenta parole lo scarto accumulato spostava i confini attesi di
    secondi interi e faceva scegliere pause di un centesimo (12 ottobre 2026). Programmazione
    dinamica; ritorna gli indici in `pp`.
    """
    n = len(attese)
    if n == 1:
        return []
    cand = [i for i, p in enumerate(pp) if p["dur"] >= PAUSA_MIN_S]
    m = len(cand)
    if m < n - 1:
        return None
    v = np.array([pp[i]["voce_prima"] for i in cand])
    premio = PREMIO_PAUSA * np.minimum([pp[i]["dur"] for i in cand], 1.2)
    scala = voce_tot / sum(attese)

    def pezzo(lung, k):
        return (np.log(np.maximum(lung, 0.02) / (scala * attese[k])) / TOLLERANZA) ** 2

    best = np.full((n - 1, m), np.inf)
    da = np.zeros((n - 1, m), dtype=int)
    best[0] = pezzo(v, 0) - premio
    for k in range(1, n - 1):
        for j in range(k, m):
            tot = best[k - 1, :j] + pezzo(v[j] - v[:j], k)
            i = int(np.argmin(tot))
            best[k, j] = tot[i] - premio[j]
            da[k, j] = i
    j = int(np.argmin(best[n - 2] + pezzo(voce_tot - v, n - 1)))
    scelte = [j]
    for k in range(n - 2, 0, -1):
        j = da[k, j]
        scelte.append(j)
    return [cand[j] for j in scelte[::-1]]


def attesa(slug: str, testo: str) -> float:
    """Quanto dovrebbe durare la voce della clip: la clip che c'e' gia', o una stima dal testo."""
    f = VOCE_DIR / f"{slug}.wav"
    return (durata_voce(f) if f.exists() else 0.075 * len(testo)) + 0.1


def taglia(r: dict, testi: dict[str, str], cartella: Path) -> dict[str, tuple[np.ndarray, int]]:
    """Le clip di una richiesta, ancora a 24 kHz e col loro silenzio."""
    x, sr = leggi(cartella / f"{r['id']}.wav")
    if r["lettera"]:
        return {r["slugs"][0]: (x, sr)}
    pp, voce_tot = pause(x, sr)
    scelte = scegli_tagli(pp, voce_tot, [attesa(s, testi[s]) for s in r["slugs"]])
    if scelte is None:
        raise SystemExit(f"{r['id']}: meno pause che clip, Gemini ha unito delle righe")
    usate = [pp[j]["dur"] for j in scelte]
    scartate = [p["dur"] for i, p in enumerate(pp) if i not in scelte]
    if usate and scartate and max(scartate) >= min(usate) * 0.8:
        print(f"  {r['id']}: taglio incerto (pausa usata {min(usate):.2f} s, scartata "
              f"{max(scartate):.2f} s): controllare all'ascolto", flush=True)
    confini = [0] + [(pp[j]["a"] + pp[j]["b"]) // 2 for j in scelte] + [len(x)]
    return {s: (x[a:b], sr) for s, a, b in zip(r["slugs"], confini, confini[1:])}


def fattore_per(slug: str, x: np.ndarray, sr: int) -> float:
    c = lettera(slug)
    if c:
        p, u = estremi_voce(x)
        return max(1.0, (u - p) / sr / ELSA_LETTERE[c])
    return ACCELERA_A_PARTE.get(slug, 1.0)


# --- i comandi ---------------------------------------------------------------------------

def rifai(slugs: list[str], prova: bool, cartella: Path | None = None) -> None:
    testi = manifesto()
    ignoti = [s for s in slugs if s not in testi]
    if ignoti:
        raise SystemExit(f"non sono nel manifesto: {' '.join(ignoti)}")
    richieste = pianifica(slugs, testi)
    print(f"{len(slugs)} clip in {len(richieste)} richieste a Gemini:")
    for r in richieste:
        extra = f" (+{len(r['riempimento'])} di riempimento)" if r.get("riempimento") else ""
        print(f"  {r['id']}: {len(r['slugs']) - len(r.get('riempimento', []))} clip{extra}")
    if prova:
        return
    cartella = cartella or LAVORO / datetime.now().strftime("%Y%m%d-%H%M%S")
    genera(richieste, testi, cartella)
    (cartella / "prima").mkdir(exist_ok=True)
    righe = []
    for r in richieste:
        for s, (x, sr) in taglia(r, testi, cartella).items():
            if s in r.get("riempimento", []):
                continue
            vecchia = VOCE_DIR / f"{s}.wav"
            if vecchia.exists():
                shutil.copy2(vecchia, cartella / "prima" / f"{s}.wav")
            y = finisci(x, sr, fattore_per(s, x, sr))
            scrivi(vecchia, y)
            shutil.copy2(vecchia, cartella / f"{s}_dopo.wav")
            prima = (cartella / "prima" / f"{s}.wav")
            rapporto = durata_voce(vecchia) / durata_voce(prima) if prima.exists() else None
            righe.append((s, testi[s], rapporto))
    pagina(righe, cartella)
    print(f"Scritte {len(righe)} clip in {VOCE_DIR}. Da ascoltare: {cartella / 'ascolta.html'}")


def pagina(righe: list[tuple[str, str, float | None]], cartella: Path) -> None:
    corpo = ""
    for s, testo, rapporto in righe:
        nota = "" if rapporto is None else f"durata x{rapporto:.2f} rispetto a prima"
        sospetta = rapporto is not None and not 0.6 <= rapporto <= 1.7
        corpo += (f'<div class="cl{" sosp" if sospetta else ""}"><div class="t">'
                  f'{html.escape(testo)}<small>{s} {nota}</small></div>'
                  + (f'<button class="ms" data-src="prima/{s}.wav">Prima</button>'
                     if rapporto is not None else "")
                  + f'<button data-src="{s}_dopo.wav">Dopo</button></div>\n')
    (cartella / "ascolta.html").write_text("""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Clip rifatte</title>
<style>
body { background:#000; color:#fff; font:19px/1.5 Arial, sans-serif; margin:0; padding:16px; max-width:1000px; }
h1 { color:#ffd800; font-size:28px; }
.cl { display:flex; align-items:center; gap:10px; padding:6px 4px; border-bottom:1px solid #555; }
.cl.sosp .t { color:#ff8a80; }
.t { flex:1; font-size:22px; font-weight:bold; } .t small { display:block; font-weight:normal; font-size:14px; color:#bbb; }
button { font:bold 19px Arial, sans-serif; padding:8px 14px; min-width:90px; background:#ffd800; color:#000; border:3px solid #ffd800; cursor:pointer; }
button.ms { background:#7fd4ff; border-color:#7fd4ff; }
button.suona { background:#fff; border-color:#fff; }
</style></head><body><h1>Clip rifatte: prima e dopo</h1>
<p>In rosso le clip che durano molto piu' o molto meno di prima.</p>
""" + corpo + """<script>
const audio = new Audio();
document.querySelectorAll('button[data-src]').forEach(b => b.onclick = () => {
  document.querySelectorAll('.suona').forEach(x => x.classList.remove('suona'));
  b.classList.add('suona'); audio.onended = () => b.classList.remove('suona');
  audio.pause(); audio.src = b.dataset.src; audio.currentTime = 0; audio.play();
});
</script></body></html>
""", encoding="utf-8")


def main(argv: list[str]) -> None:
    prova = "--prova" in argv
    argv = [a for a in argv if a != "--prova"]
    if not argv or argv[0] not in ("rifai", "mancanti", "tutte", "livella"):
        raise SystemExit(__doc__)
    if argv[0] == "livella":
        livella_esistenti(prova)
        return
    testi = manifesto()
    if argv[0] == "rifai":
        if len(argv) < 2:
            raise SystemExit("rifai: indicare gli slug delle clip (prima colonna del manifesto)")
        rifai(argv[1:], prova)
    elif argv[0] == "mancanti":
        mancano = [s for s in testi if not (VOCE_DIR / f"{s}.wav").exists()]
        if not mancano:
            print("Nessuna clip mancante.")
            return
        rifai(mancano, prova)
    else:
        # cartella fissa: se il limite giornaliero ferma il giro, rilanciando riprende da li'
        rifai(list(testi), prova, LAVORO / "tutte")


if __name__ == "__main__":
    main(sys.argv[1:])
