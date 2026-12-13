# Icona del programma (E1, pacchetto 1) — prompt per Gemini

Scritto il 21 ottobre 2026. Da allegare: `riferimento_marmotta.png` (la marmotta
dell'avatar, resa dal programma nella palette di default). Il risultato va salvato qui
come `icona_gemini.png`.

Niente Inkscape per questo disegno: l'icona non si ricolora per palette, resta
un'immagine. Angoli arrotondati e bordo nero li aggiunge il codice, per questo si
chiede un fondo pieno fino ai bordi (Gemini non sa fare la trasparenza: la finge
con una scacchiera disegnata).

```
Ti allego un'immagine: è la mascotte di un programma per bambini, una marmotta.
Disegna l'ICONA del programma usando ESATTAMENTE questo personaggio: stessa faccia,
stessi occhi grandi, stesso naso nero, stessi due denti bianchi, stessi colori.

COSA C'È NELL'ICONA:
- Solo la TESTA della marmotta, con un accenno delle spalle in basso
- Vista frontale, centrata, sguardo verso chi guarda, espressione allegra
- La testa è GRANDE: occupa circa l'85% dell'immagine
- Niente zampe, niente coda, niente corpo, niente oggetti

DEVE LEGGERSI ANCHE PICCOLISSIMA (16 x 16 pixel, nella barra di Windows):
- Contorno nero MOLTO SPESSO e uniforme su ogni forma
- Poche forme grandi e semplici: testa, orecchie, occhi, muso, naso, denti
- Occhi grandi con la pupilla nera e il bianco ben visibile
- VIETATI i dettagli fini: niente baffi, niente peli disegnati, niente linee
  interne sottili, niente sopracciglia

STILE OBBLIGATORIO:
- Illustrazione vettoriale piatta, stile icona di un gioco per bambini
- Solo campiture di colore PIATTE E UNIFORMI
- VIETATI: gradienti, sfumature, ombre, riflessi, glow, texture, effetti 3D
- Solo questi colori:
  #B0682E marrone del pelo
  #E8BD8A beige del muso e dell'interno delle orecchie
  #111111 nero del contorno, del naso e delle pupille
  #FFFFFF bianco degli occhi e dei denti
  #C6E2F0 azzurro chiaro dello sfondo

SFONDO E FORMATO:
- Immagine QUADRATA, almeno 1024 x 1024 pixel
- Sfondo azzurro chiaro #C6E2F0 pieno e uniforme, che arriva fino ai quattro
  bordi dell'immagine
- NIENTE angoli arrotondati, NIENTE cornice, NIENTE bordo, NIENTE ombra intorno:
  li aggiungo io dopo
- NESSUN testo, NESSUNA lettera, NESSUN numero
```

Se la prima uscita non convince: **non rigenerare da zero**, si continua nella stessa
conversazione correggendo un dettaglio alla volta ("stessa icona, ma la testa più
grande", "stessa icona, contorno più spesso").
