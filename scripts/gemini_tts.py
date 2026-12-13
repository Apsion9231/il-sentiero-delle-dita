"""Chiamata alla sintesi vocale di Gemini, con la sola libreria standard.

Serve a `genera_voci_gemini.py`; non lo usa l'app, che a runtime non si collega a niente.

La chiave sta nella variabile d'ambiente GEMINI_API_KEY (utente o sistema; la si legge anche se
e' stata impostata dopo l'avvio di questo processo) e **non viene mai stampata**. La crea
Riccardo in AI Studio, nel progetto Google che ha il credito ("Voce App ipovedente"): una chiave
di un altro progetto risponde 403 SERVICE_DISABLED.

**Limiti del progetto** (Livello 1, letti il 12 ottobre 2026): 100 richieste AL GIORNO, 10 al
minuto, per progetto e non per chiave. Tutto in `documenti/voci/Gemini-TTS.md`, "Limiti di Google".
Ogni giro di chiamate si chiede a Riccardo prima.
"""
from __future__ import annotations

import base64
import json
import os
import struct
import urllib.error
import urllib.request
import wave
from pathlib import Path

BASE = "https://generativelanguage.googleapis.com/v1beta"
MODELLO = "gemini-3.8-flash-tts"


def chiave() -> str:
    if os.environ.get("GEMINI_API_KEY"):
        return os.environ["GEMINI_API_KEY"]
    import winreg
    posti = [(winreg.HKEY_CURRENT_USER, r"Environment"),
             (winreg.HKEY_LOCAL_MACHINE,
              r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")]
    for radice, percorso in posti:
        try:
            with winreg.OpenKey(radice, percorso) as k:
                return winreg.QueryValueEx(k, "GEMINI_API_KEY")[0]
        except OSError:
            pass
    raise SystemExit("GEMINI_API_KEY non trovata: va creata in AI Studio e salvata da Riccardo")


def sintetizza(testo: str, voce: str, stile: str, modello: str = MODELLO) -> bytes:
    """I byte del WAV prodotto da Gemini (24 kHz mono 16 bit).

    `testo` viene letto alla lettera; le istruzioni di lettura vanno in `stile`. Un errore HTTP
    diventa RuntimeError col codice in testa ("HTTP 429: ..."), cosi' chi chiama riconosce i limiti.
    """
    corpo = {
        "model": modello,
        "input": [{"type": "user_input", "content": [{
            "type": "text", "text": testo,
            "annotations": [{"type": "speech_metadata", "style": stile}]}]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voce}]},
    }
    req = urllib.request.Request(
        BASE + "/interactions", method="POST", data=json.dumps(corpo).encode(),
        headers={"x-goog-api-key": chiave(), "Content-Type": "application/json"})
    try:
        ris = json.loads(urllib.request.urlopen(req, timeout=180).read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:600]}") from None
    audio = [c for s in ris.get("steps", []) if s.get("type") == "model_output"
             for c in s.get("content", []) if c.get("type") == "audio"]
    if not audio:
        raise RuntimeError("nessun audio nella risposta: " + json.dumps(ris)[:600])
    return base64.b64decode(audio[-1]["data"])


def salva_wav(dati: bytes, dest: Path) -> float:
    """Riscrive il WAV con un'intestazione pulita e ritorna la durata in secondi.

    I WAV scaricati da AI Studio dichiaravano il doppio dei byte al secondo; rileggendo i blocchi
    e riscrivendo col modulo `wave` l'intestazione e' sempre giusta.
    """
    i, fmt, pcm = 12, None, b""
    while i < len(dati) - 8:
        blocco, taglia = dati[i:i + 4], struct.unpack("<I", dati[i + 4:i + 8])[0]
        if blocco == b"fmt ":
            fmt = struct.unpack("<HHIIHH", dati[i + 8:i + 24])
        if blocco == b"data":
            pcm = dati[i + 8:i + 8 + taglia]
            break
        i += 8 + taglia + (taglia & 1)
    if fmt is None:
        raise RuntimeError("WAV senza blocco fmt")
    with wave.open(str(dest), "wb") as w:
        w.setnchannels(fmt[1])
        w.setsampwidth(fmt[5] // 8)
        w.setframerate(fmt[2])
        w.writeframes(pcm)
    return len(pcm) / (fmt[1] * fmt[5] // 8) / fmt[2]
