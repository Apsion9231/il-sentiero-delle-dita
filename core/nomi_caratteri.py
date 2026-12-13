"""Come si chiama, a voce, ogni carattere che non e' una lettera o una cifra.

Tabella unica: carattere -> (slug della clip, testo da pronunciare). La leggono
in due, e devono leggere la stessa cosa:

  * `audio/suoni.py` a runtime, per sapere QUALE clip riprodurre;
  * `scripts/genera_manifesto_voci.py` in fase di build, per sapere COSA farle
    dire.

Finche' le due informazioni stavano in due file diversi (`_SLUG_SPECIALI` di qua,
`ETICHETTE`/`ACCENTATE` di la') potevano divergere in silenzio, ed e' esattamente
quello che e' successo: venti caratteri delle lezioni 8, 10 e 13-15 erano muti e
nessuno se n'era accorto fino alla segnalazione dell'educatrice.

Lettere e cifre non stanno qui: la voce italiana di Windows le legge da sola dal
carattere nudo (`a`, `7`), e la regola sta in `audio.suoni.slug_lettera`.

Modulo di sola logica: nessun pygame, nessun import del progetto.
"""
from __future__ import annotations

# Clip che qualifica la lettera maiuscola, accodata alla clip della lettera:
# "a" + "maiuscola". Richiesta dell'educatrice: senza, `A` e `a` suonavano
# identiche (la clip e' la stessa) proprio dalla lezione 7, dove le maiuscole
# diventano bersagli veri.
SLUG_MAIUSCOLA = "maiuscola"
TESTO_MAIUSCOLA = "maiuscola"

# carattere -> (slug, testo pronunciato)
#
# I nomi sono quelli che userebbe un'insegnante a voce, non quelli tipografici:
# "e commerciale" e non "ampersand", "chiocciola" e non "at". Le accentate si
# dicono per esteso ("a accentata") perche' la sola vocale, letta da SAPI, non si
# distingue dalla vocale semplice: e' il motivo per cui risultavano "non lette".
NOMI: dict[str, tuple[str, str]] = {
    # accentate (lezione 6, la é alla 9 perche' e' MAIUSC + è)
    "à": ("let_a_grave", "a accentata"),
    "è": ("let_e_grave", "e accentata"),
    "é": ("let_e_acuto", "e accentata acuta"),
    "ì": ("let_i_grave", "i accentata"),
    "ò": ("let_o_grave", "o accentata"),
    "ù": ("let_u_grave", "u accentata"),
    # punteggiatura (lezioni 8, 9, 10, 13)
    "'": ("let_apostrofo", "Apostrofo"),
    ",": ("let_virgola", "Virgola"),
    ".": ("let_punto", "Punto"),
    "-": ("let_trattino", "Trattino"),
    "+": ("let_piu", "Più"),
    "!": ("let_esclamativo", "Punto esclamativo"),
    "?": ("let_interrogativo", "Punto interrogativo"),
    '"': ("let_virgolette", "Virgolette"),
    "(": ("let_parentesi_aperta", "Parentesi aperta"),
    ")": ("let_parentesi_chiusa", "Parentesi chiusa"),
    ";": ("let_punto_e_virgola", "Punto e virgola"),
    ":": ("let_due_punti", "Due punti"),
    # segni e simboli (lezioni 13, 14, 15). £ & # [ ] restano stampati sui
    # tasti fisici ma non si insegnano piu' (decisione di Riccardo, 22 agosto
    # 2026): tolti da dati/lezioni.json, le loro clip qui sarebbero orfane.
    "*": ("let_asterisco", "Asterisco"),
    "=": ("let_uguale", "Uguale"),
    "<": ("let_minore", "Minore"),
    ">": ("let_maggiore", "Maggiore"),
    "/": ("let_barra", "Barra"),
    "$": ("let_dollaro", "Dollaro"),
    "%": ("let_percento", "Percento"),
    "@": ("let_chiocciola", "Chiocciola"),
    # lo spazio non e' bersaglio nell'esercizio Tasti, ma lo e' nelle Frasi
    " ": ("spazio", "Spazio"),
}


def slug_di(carattere: str) -> str | None:
    """Slug della clip che nomina un carattere speciale, o None se non e' in tabella."""
    voce = NOMI.get(carattere)
    return voce[0] if voce else None


def clip_da_generare() -> list[tuple[str, str]]:
    """Coppie (slug, testo) da mettere nel manifesto, senza doppioni."""
    righe: dict[str, str] = {}
    for slug, testo in NOMI.values():
        righe.setdefault(slug, testo)
    righe.setdefault(SLUG_MAIUSCOLA, TESTO_MAIUSCOLA)
    return list(righe.items())
