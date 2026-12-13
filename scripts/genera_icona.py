"""Genera l'icona del programma dalla marmotta disegnata con Gemini.

STRUMENTO DI SVILUPPO, non parte dell'app a runtime. Legge
`sorgenti/grafica/icona/icona_gemini.png` (generata il 21 ottobre 2026 col prompt
che sta accanto, `prompt-gemini.md`) e scrive due file in `assets/`:

- `icona.ico`: l'icona dell'exe, quella che si vede in Esplora risorse e sul
  Desktop. La legge `sentiero-onefile.spec`. Contiene sei misure, perche'
  Windows sceglie quella che gli serve invece di rimpicciolirne una sola: 16 e
  24 nella barra delle applicazioni e nei menu, 32 e 48 sul Desktop, 64 e 256
  nelle viste grandi di Esplora risorse.
- `icona_finestra.png`, 64 pixel: l'icona della finestra mentre l'app e' aperta,
  impostata da `main.py`. Senza, ci sarebbe il serpentello di pygame.

Angoli arrotondati e bordo nero si aggiungono qui, come nel pannello degli
avatar (`ui/avatar.py::disegna_avatar`). Gemini non sa fare la trasparenza (la
finge disegnando una scacchiera), quindi l'immagine arriva col fondo azzurro
pieno fino ai bordi e gli angoli li ritaglia questo script.

Il file .ico si scrive a mano, senza librerie in piu': sono un'intestazione, una
riga per misura e le immagini PNG una dietro l'altra. Le icone con dentro dei PNG
le legge ogni Windows da Vista in poi.

    .venv\\Scripts\\python.exe scripts\\genera_icona.py

L'exe prende l'icona nuova solo quando lo si rigenera.
"""
from __future__ import annotations

import io
import os
import struct
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
ORIGINALE = RADICE / "sorgenti" / "grafica" / "icona" / "icona_gemini.png"
ICONA_EXE = RADICE / "assets" / "icona.ico"
ICONA_FINESTRA = RADICE / "assets" / "icona_finestra.png"

MISURE_EXE = (16, 24, 32, 48, 64, 256)
MISURA_FINESTRA = 64
# Si disegna a questa misura e poi si rimpicciolisce: raggio e bordo sono in
# frazione del lato, gli stessi provati nell'anteprima approvata da Riccardo.
LATO_LAVORO = 1024
RAGGIO = LATO_LAVORO // 8
BORDO = LATO_LAVORO // 24
NERO_BORDO = (17, 17, 17)  # il "tratto" della palette delle illustrazioni


def icona_grande(pygame):
    """L'immagine di Gemini con gli angoli arrotondati e il bordo nero."""
    originale = pygame.image.load(str(ORIGINALE)).convert_alpha()
    img = pygame.transform.smoothscale(originale, (LATO_LAVORO, LATO_LAVORO))
    # La maschera e' bianca e opaca dentro il rettangolo arrotondato e
    # trasparente fuori: il minimo canale per canale lascia l'immagine dentro e
    # la rende trasparente negli angoli.
    maschera = pygame.Surface((LATO_LAVORO, LATO_LAVORO), pygame.SRCALPHA)
    pygame.draw.rect(maschera, (255, 255, 255, 255), maschera.get_rect(),
                     border_radius=RAGGIO)
    img.blit(maschera, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.rect(img, NERO_BORDO, img.get_rect(), width=BORDO, border_radius=RAGGIO)
    return img


def png(pygame, superficie) -> bytes:
    flusso = io.BytesIO()
    pygame.image.save(superficie, flusso, "icona.png")
    return flusso.getvalue()


def scrivi_ico(immagini: list[tuple[int, bytes]]) -> bytes:
    """Un file .ico con dentro dei PNG: intestazione, una riga per misura, dati.

    Nella riga la misura sta in un byte, quindi 256 si scrive 0 (formato ICO).
    """
    intestazione = struct.pack("<HHH", 0, 1, len(immagini))
    righe = b""
    dati = b""
    posizione = 6 + 16 * len(immagini)
    for lato, contenuto in immagini:
        byte_lato = 0 if lato == 256 else lato
        righe += struct.pack("<BBBBHHII", byte_lato, byte_lato, 0, 0, 1, 32,
                             len(contenuto), posizione)
        dati += contenuto
        posizione += len(contenuto)
    return intestazione + righe + dati


def main() -> int:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame

    pygame.init()
    pygame.display.set_mode((1, 1))  # serve a convert_alpha
    grande = icona_grande(pygame)

    def a_misura(lato):
        return pygame.transform.smoothscale(grande, (lato, lato))

    ICONA_EXE.write_bytes(scrivi_ico([(lato, png(pygame, a_misura(lato)))
                                      for lato in MISURE_EXE]))
    pygame.image.save(a_misura(MISURA_FINESTRA), str(ICONA_FINESTRA))
    pygame.quit()
    print(f"Scritti {ICONA_EXE.relative_to(RADICE)} ({ICONA_EXE.stat().st_size} byte, "
          f"misure {', '.join(map(str, MISURE_EXE))}) e {ICONA_FINESTRA.relative_to(RADICE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
