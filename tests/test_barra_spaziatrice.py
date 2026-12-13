"""Il tasto si chiama "barra spaziatrice", mai "barra spazio" (E9, ottobre 2026).

Richiesta dell'educatrice. Le scritte stanno in `config.py` e nei giochi, le
clip in `scripts/voci_manifest.csv`, che e' generato da quelle: un testo
dimenticato in uno dei tre posti farebbe tornare il nome vecchio in silenzio,
a schermo o a voce.
"""
import re
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
NOME_VECCHIO = re.compile(r"barra\s+spazio\b", re.IGNORECASE)


def _file_da_guardare() -> list[Path]:
    return ([RADICE / "config.py", RADICE / "scripts" / "voci_manifest.csv"]
            + sorted((RADICE / "giochi").glob("*.py"))
            + sorted((RADICE / "ui").glob("*.py")))


def test_nessun_testo_dice_piu_barra_spazio():
    trovati = []
    for percorso in _file_da_guardare():
        for numero, riga in enumerate(percorso.read_text(encoding="utf-8").splitlines(), 1):
            if NOME_VECCHIO.search(riga):
                trovati.append(f"{percorso.relative_to(RADICE)}:{numero}: {riga.strip()}")
    assert not trovati, "dice ancora 'barra spazio':\n" + "\n".join(trovati)
