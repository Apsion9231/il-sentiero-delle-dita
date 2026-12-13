# Componenti di terzi

"Il sentiero delle dita" usa questi componenti, scritti da altri. Ognuno resta
sotto la sua licenza; i testi completi stanno in `licenses/` o accanto ai file.

*Third-party components used by "Il sentiero delle dita", each under its own
license.*

## Dentro il programma (e nell'exe)

| componente | autori | licenza | dove |
|---|---|---|---|
| **Python** 3.14 | Python Software Foundation | PSF License 2.0 | `licenses/PSF-Python.txt` · https://www.python.org |
| **pygame-ce** 2.5.7 | the pygame community | GNU LGPL 2.1 | `licenses/LGPL-2.1.txt` · sorgente: https://github.com/pygame-community/pygame-ce |
| **SDL2**, SDL2_image, SDL2_mixer, SDL2_ttf | Sam Lantinga e collaboratori | zlib | https://www.libsdl.org |
| FreeType | The FreeType Project | FreeType License (FTL) | https://freetype.org |
| libpng | autori di libpng | libpng License | http://www.libpng.org |
| libjpeg-turbo | autori di libjpeg-turbo e Independent JPEG Group | IJG / BSD 3 clausole | https://libjpeg-turbo.org |
| libtiff | Sam Leffler, Silicon Graphics | licenza libtiff (tipo BSD) | http://www.libtiff.org |
| libwebp | Google | BSD 3 clausole | https://chromium.googlesource.com/webm/libwebp |
| libogg, Opus, opusfile | Xiph.Org Foundation | BSD 3 clausole | https://xiph.org |
| WavPack | David Bryant | BSD 3 clausole | https://www.wavpack.com |
| libxmp | autori di libxmp | MIT | https://github.com/libxmp/libxmp |
| PortMidi | autori di PortMidi | licenza PortMidi (tipo MIT) | https://github.com/PortMidi/portmidi |
| zlib | Jean-loup Gailly, Mark Adler | zlib | https://zlib.net |

Le librerie sotto pygame-ce arrivano gia' compilate dentro il suo pacchetto per
Windows.

L'exe e' costruito con **PyInstaller** (GNU GPL 2 con eccezione per il
bootloader, che permette di distribuire programmi con qualunque licenza):
https://pyinstaller.org

## Font

| font | autori | licenza | dove |
|---|---|---|---|
| **Liberation Sans** | Red Hat | SIL Open Font License 1.1 | `assets/fonts/OFL-Liberation.txt` |
| **Luciole** | Luciole © Laurent Bourcellier & Jonathan Perez, 2019 (https://www.luciole-vision.com) | Creative Commons Attribution 4.0 International | `assets/fonts/CC-BY-Luciole.txt` · testo completo: `licenses/CC-BY-4.0.txt` |
| **DejaVu Sans** | Bitstream, Inc. (Bitstream Vera); Tavmjong Bah (glifi Arev); le modifiche di DejaVu sono di pubblico dominio (https://dejavu-fonts.github.io) | licenza Bitstream Vera e licenza Arev | `assets/fonts/Bitstream-Vera-DejaVu.txt` |

Dei tre caratteri il programma usa solo il file Bold, cosi' com'e' stato
distribuito dagli autori, senza modifiche.

## La voce delle clip

Le clip di `assets/audio/voce/` sono state generate una volta sola, prima di
costruire il programma, con la sintesi vocale di **Google Gemini** (12 ottobre
2026), con lo script `scripts/genera_voci_gemini.py`. Il programma non contiene
nessun motore di sintesi vocale e non si collega a internet: riproduce soltanto
i file audio.

| componente | autori | condizioni | dove |
|---|---|---|---|
| sintesi vocale **Gemini 3.8 Flash TTS**, voce **"Fola"**, usata per generare le clip (non distribuita) | Google | Termini aggiuntivi dell'API Gemini: Google non rivendica la proprieta' dei contenuti generati | https://ai.google.dev/gemini-api/terms |

## Effetti sonori

Quattro effetti (`avvio_montagna.wav`, `corretto.wav`, `errore.wav`,
`gioco_luna_piena.wav`) sono ricavati da registrazioni scaricate da librerie di
suoni gratuite e non sono coperti dalla licenza dei contenuti del progetto. Gli
altri effetti sono sintetizzati da `scripts/genera_suoni.py`.
