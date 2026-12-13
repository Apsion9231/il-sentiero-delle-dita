"""Asset vettoriali SVG: ricoloratura per ruolo, rasterizzazione e ritaglio.

Gli SVG in `assets/grafica/` sono ricalchi a tinte piatte (Inkscape). I codici
colore che contengono NON hanno significato di per se': prima di rasterizzare
vengono sostituiti con il colore del RUOLO corrispondente preso dalla palette,
cosi' lo stesso file serve qualsiasi combinazione di colori.

Vincoli del motore SVG di SDL_image (nanosvg), verificati sul campo:

- **niente gradienti** (li appiattisce all'ultimo stop) e **niente testo**: il
  testo lo disegna pygame con Atkinson Hyperlegible. Entrambi i limiti coincidono
  con le redline del progetto, quindi non sono una rinuncia;
- legge sia `fill="#xxx"` sia `style="fill:#xxx"` sia le classi CSS.

Un ricalco che ha rimosso lo sfondo bianco lascia **trasparenti anche le aree
bianche interne** (occhi, denti, neve, interno delle nuvole): `chiudi_fori`
le richiude riempiendo le zone racchiuse dai contorni.

La rasterizzazione avviene UNA volta per dimensione e resta in cache: a runtime
si lavora solo su superfici gia' pronte.
"""
from __future__ import annotations

import io

import pygame

import config

# Quanto puo' scostarsi un pixel da una tinta di sfondo e valere ancora sfondo
# (vedi `togli_sfondo`): serve a prendere le frange che il rasterizzatore lascia
# fra due campiture.
TOLLERANZA_SFONDO = 40

# Fogli rasterizzati (chiave: nome file + palette + dimensione) -> ritagli.
_CACHE: dict[tuple, dict[str, pygame.Surface]] = {}


def esadecimale(colore) -> str:
    """(r, g, b) -> '#rrggbb'. Accetta gia' una stringa e la lascia com'e'."""
    if isinstance(colore, str):
        return colore
    r, g, b = colore[:3]
    return f"#{r:02x}{g:02x}{b:02x}"


def _sostituisci(testo: str, mappa: dict[str, str]) -> str:
    """Sostituzione simultanea: il segnaposto evita di ri-sostituire un colore
    appena scritto (senza, due ruoli che si scambiano il colore si fondono)."""
    for da, a in mappa.items():
        testo = testo.replace(da, "\x00" + a[1:])
    return testo.replace("\x00", "#")


def su_fondo(superficie: pygame.Surface, colore) -> pygame.Surface:
    """Posa il pezzo su un fondo pieno: OGNI trasparenza diventa quel colore.

    Serve alle scenografie a PIENO FOGLIO, dove non esiste uno sfondo da tenere
    trasparente: li' ogni pixel trasparente e' un bianco che il "Rimuovi sfondo"
    di Inkscape ha portato via, e va rimesso.

    E' il caso che `chiudi_fori` non copre e non deve coprire: quella tiene fuori
    apposta le zone che TOCCANO IL BORDO, perche' su un soggetto ritagliato sono
    lo sfondo. In `pascolo.svg` (1 settembre 2026) una nuvola sfiorava il margine
    sinistro del foglio, restava trasparente e mostrava il colore del campo: una
    nuvola blu, in una scena in cui l'altra nuvola -- chiusa, e quindi riempita --
    era bianca. Il difetto non fa cadere niente e si vede solo guardando.
    """
    fondo = pygame.Surface(superficie.get_size(), pygame.SRCALPHA)
    fondo.fill(pygame.Color(*colore[:3]) if not isinstance(colore, str)
               else pygame.Color(colore))
    fondo.blit(superficie, (0, 0))
    return fondo


def chiudi_fori(superficie: pygame.Surface, colore) -> pygame.Surface:
    """Riempie le aree trasparenti racchiuse dai contorni (occhi, denti, nuvola).

    Le zone trasparenti che toccano il bordo sono lo sfondo e restano tali.

    Il trucco della cornice: si lavora su una copia con UN PIXEL trasparente di
    margine, cosi' tutte le zone che toccano il bordo diventano un'unica regione
    collegata all'angolo e si tolgono in un colpo solo. La prima versione girava
    invece su ogni componente per confrontarne il rettangolo col bordo: ogni
    `get_bounding_rects` riscandiva l'intera superficie, e sul foglio degli avatar
    (244 componenti, molte briciole di antialiasing) costava 450 ms contro i 65
    di adesso. Il risultato e' identico al pixel su tutti gli asset del progetto.
    """
    larghezza, altezza = superficie.get_size()
    espansa = pygame.Surface((larghezza + 2, altezza + 2), pygame.SRCALPHA)
    espansa.blit(superficie, (1, 1))

    maschera = pygame.mask.from_surface(espansa, 8)
    maschera.invert()
    maschera.erase(maschera.connected_component((0, 0)), (0, 0))

    tinta = pygame.Color(*colore[:3]) if not isinstance(colore, str) else pygame.Color(colore)
    fondo = pygame.Surface((larghezza + 2, altezza + 2), pygame.SRCALPHA)
    # unsetcolor=None: fuori dai fori non si scrive nulla, resta trasparente.
    maschera.to_surface(fondo, setcolor=tinta, unsetcolor=None)
    fondo.blit(espansa, (0, 0))
    return fondo.subsurface((1, 1, larghezza, altezza)).copy()


def _gonfia(maschera: pygame.mask.Mask, spessore: int) -> pygame.mask.Mask:
    """Allarga una maschera di `spessore` px in tutte le direzioni.

    Nucleo quadrato in due passate (prima orizzontale, poi verticale) invece di
    un disco in una: 4*spessore disegni invece di (2*spessore+1)^2 -- a spessore
    9 sono 36 contro 361, e la differenza fra un angolo quadro e uno tondo qui
    non la vede nessuno, perche' la fascia finisce sotto un contorno nero.
    """
    largo = maschera.copy()
    for dx in range(-spessore, spessore + 1):
        largo.draw(maschera, (dx, 0))
    alto = largo.copy()
    for dy in range(-spessore, spessore + 1):
        alto.draw(largo, (0, dy))
    return alto


def polpa(superficie: pygame.Surface, tratto, spessore: int) -> pygame.mask.Mask:
    """Maschera di cio' che il contorno nero RACCHIUDE, meno una fascia di
    `spessore` px lungo il bordo interno.

    Serve a sostituire il CONTENUTO di un soggetto lasciandogli la sua sagoma:
    dentro la maschera ci finiscono anche le righe nere interne (gli occhi, il
    becco di un pulcino), che vanno coperte; fuori resta il contorno esterno,
    che deve restare quello del disegno di partenza. Restano fuori anche i
    soggetti che passano DAVANTI (i rametti del nido sopra il pulcino): il loro
    colore e' collegato a quello che sta fuori dal contorno, quindi la maschera
    non li prende e chi ci disegna sopra non li cancella.

    `spessore` e' lo spessore del contorno: sotto, resta una riga del disegno
    vecchio lungo il bordo (che e' contorno anche lei, quindi non si nota);
    sopra, la sostituzione si ferma un filo prima del bordo.

    La superficie dev'essere OPACA (una scena, non un soggetto ritagliato): qui
    "fuori" e' quello che il contorno non racchiude, non quello che e'
    trasparente. Per un soggetto gia' ritagliato serve `sagoma_ritirata`.
    """
    larghezza, altezza = superficie.get_size()
    non_tratto = pygame.mask.from_threshold(superficie, tratto, (40, 40, 40, 255))
    non_tratto.invert()
    # Stesso trucco della cornice di `chiudi_fori`: con un bordo di un pixel
    # tutto acceso, ogni regione che tocca il bordo diventa un'unica componente
    # collegata all'angolo, e si prende in un colpo solo invece di girare su
    # tutte le componenti (che rifarebbe una scansione per ognuna).
    cornice = pygame.mask.Mask((larghezza + 2, altezza + 2), fill=True)
    cornice.erase(pygame.mask.Mask((larghezza, altezza), fill=True), (1, 1))
    cornice.draw(non_tratto, (1, 1))
    fuori = pygame.mask.Mask((larghezza, altezza))
    fuori.draw(cornice.connected_component((0, 0)), (-1, -1))
    dentro = _gonfia(fuori, spessore)
    dentro.invert()
    return dentro


def sagoma_ritirata(superficie: pygame.Surface, spessore: int) -> pygame.mask.Mask:
    """Maschera del soggetto RIENTRATA di `spessore` px: via il suo contorno.

    Il complemento di `polpa` per un soggetto gia' ritagliato, dove il fuori e'
    semplicemente il trasparente. Le aree chiuse gia' riempite (gli occhi, dopo
    `chiudi_fori`) sono opache e non si consumano: si ritira solo il bordo.
    """
    fuori = pygame.mask.from_surface(superficie, 8)
    fuori.invert()
    dentro = _gonfia(fuori, spessore)
    dentro.invert()
    return dentro


def ritaglia_con(superficie: pygame.Surface, maschera: pygame.mask.Mask) -> pygame.Surface:
    """Rende trasparente tutto cio' che sta fuori dalla maschera."""
    pezzo = superficie.copy()
    pezzo.blit(maschera.to_surface(setcolor=(255, 255, 255, 255),
                                   unsetcolor=(0, 0, 0, 0)),
               (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return pezzo


def togli_sfondo(superficie: pygame.Surface, colori) -> pygame.Surface:
    """Rende trasparente lo sfondo di un foglio a scena intera.

    Serve a ritagliare un soggetto da un disegno che si porta dietro il proprio
    ambiente -- il rifugio, che nel foglio sta gia' dentro il suo cielo, le sue
    montagne e il suo prato -- per posarlo su una scenografia diversa.

    Un rettangolo non basterebbe (il soggetto non e' rettangolare) e nemmeno
    cancellare tutti i pixel dei colori di sfondo: nel ricalco **una tinta puo'
    avere due mestieri**, ed e' il caso del grigio-azzurro che fa insieme le
    montagne lontane e i VETRI DELLE FINESTRE. Cancellandolo, dalle finestre si
    vedrebbe la scenografia dietro.

    Si toglie quindi solo cio' che **e' collegato al bordo**, che e' la stessa
    regola con cui `chiudi_fori` distingue un foro dallo sfondo: cielo, monti e
    prato arrivano al bordo del foglio, i vetri no. Il criterio non e' il colore, e'
    la topologia.
    """
    larghezza, altezza = superficie.get_size()
    espansa = pygame.Surface((larghezza + 2, altezza + 2), pygame.SRCALPHA)
    espansa.blit(superficie, (1, 1))

    # Le maschere si costruiscono con `from_threshold`, che gira in C: un giro in
    # Python su un foglio da un milione di pixel costerebbe qualche secondo, e
    # questo lavoro si fa al primo fotogramma.
    #
    # La TOLLERANZA non e' prudenza, e' necessaria: fra due campiture il
    # rasterizzatore lascia una frangia di colori intermedi, e senza tolleranza
    # resterebbero righe sottili sospese sopra la scenografia nuova. Non allarga il
    # rischio, perche' a decidere cosa sparisce e' comunque il collegamento al
    # bordo: una tinta del soggetto che somigli a una dello sfondo resta dov'e'.
    fondo = pygame.mask.Mask((larghezza + 2, altezza + 2))
    soglia = (TOLLERANZA_SFONDO, TOLLERANZA_SFONDO, TOLLERANZA_SFONDO, 255)
    for colore in colori:
        tinta = pygame.Color(*tuple(colore)[:3])
        fondo.draw(pygame.mask.from_threshold(espansa, tinta, soglia), (0, 0))
    # La cornice di un pixel: tutto lo sfondo vero diventa una sola regione
    # attaccata all'angolo, e si toglie in un colpo (stesso trucco di chiudi_fori).
    cornice = pygame.mask.Mask((larghezza + 2, altezza + 2), fill=True)
    cornice.erase(pygame.mask.Mask((larghezza, altezza), fill=True), (1, 1))
    fondo.draw(cornice, (0, 0))

    da_togliere = fondo.connected_component((0, 0))
    fuori = pygame.Surface((larghezza + 2, altezza + 2), pygame.SRCALPHA)
    da_togliere.to_surface(fuori, setcolor=(255, 255, 255, 255), unsetcolor=None)
    pulita = superficie.copy()
    # BLEND_RGBA_MIN con alfa 0 dove va tolto: azzera l'alfa e lascia il resto.
    velo = pygame.Surface((larghezza, altezza), pygame.SRCALPHA)
    velo.fill((255, 255, 255, 255))
    velo.blit(fuori.subsurface((1, 1, larghezza, altezza)), (0, 0),
              special_flags=pygame.BLEND_RGBA_SUB)
    pulita.blit(velo, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return pulita


def sfronda(superficie: pygame.Surface, frazione: float = 0.03) -> pygame.Surface:
    """Toglie le righe e le colonne quasi vuote sui quattro bordi.

    Serve dopo `togli_sfondo`: nel foglio del rifugio la linea dell'orizzonte e
    quella del terreno **arrivano fino al bordo** e sono disegnate col nero del
    contorno, quindi non sono sfondo (il colore non torna) e non si possono nemmeno
    staccare per componenti (toccano il contorno della baita, quindi le sono
    attaccate). Restano quattro filamenti sospesi sopra la scenografia nuova.

    La regola che li riconosce non guarda il colore ne' la forma: **una colonna che
    contiene tre pixel d'inchiostro su settecento non e' il soggetto**. Si entra dai
    quattro lati finche' le righe e le colonne sono quasi vuote e ci si ferma alla
    prima piena, che e' dove comincia il soggetto vero.
    """
    larghezza, altezza = superficie.get_size()
    pulita = superficie.copy()
    vuoto = (0, 0, 0, 0)

    # Il criterio e' il CONTEGGIO dei pixel, non la loro estensione: due filamenti
    # a quote lontane danno un'estensione grande quanto tutta la colonna e
    # passerebbero per soggetto. La prima stesura usava `get_bounding_rect` e non
    # toglieva niente.
    def quanti(rect: pygame.Rect) -> int:
        return pygame.mask.from_surface(pulita.subsurface(rect)).count()

    soglia_v = max(2, int(altezza * frazione))
    for verso in (range(larghezza), range(larghezza - 1, -1, -1)):
        for x in verso:
            colonna = pygame.Rect(x, 0, 1, altezza)
            if quanti(colonna) > soglia_v:
                break
            pulita.fill(vuoto, colonna)

    soglia_o = max(2, int(larghezza * frazione))
    for verso in (range(altezza), range(altezza - 1, -1, -1)):
        for y in verso:
            riga = pygame.Rect(0, y, larghezza, 1)
            if quanti(riga) > soglia_o:
                break
            pulita.fill(vuoto, riga)
    return pulita


def solo_soggetto(superficie: pygame.Surface) -> pygame.Surface:
    """Toglie le briciole di altri soggetti entrate nel rettangolo di ritaglio.

    Quando due soggetti dello stesso foglio hanno i rettangoli che si accavallano
    (i palchi del cervo salgono accanto alla coda dell'aquila), nel ritaglio
    dell'uno finisce un pezzetto dell'altro. Si tiene la forma piu' grande e tutto
    cio' che NON tocca il bordo: le pupille, staccate dal contorno dalla sclera
    trasparente, restano; le intrusioni, che entrano dal bordo, se ne vanno.

    Da usare solo sui fogli di soggetti separati: su un ritaglio che e' una fetta
    di paesaggio (la fascia dei monti del gioco) le forme tagliate dal bordo sono
    legittime, e questa pulizia le cancellerebbe.
    """
    larghezza, altezza = superficie.get_size()
    componenti = pygame.mask.from_surface(superficie, 8).connected_components()
    if len(componenti) < 2:
        return superficie

    tenute = pygame.mask.Mask((larghezza, altezza))
    piu_grande = max(componenti, key=lambda c: c.count())
    for componente in componenti:
        r = componente.get_bounding_rects()[0]
        interna = r.x > 0 and r.y > 0 and r.right < larghezza and r.bottom < altezza
        if componente is piu_grande or interna:
            tenute.draw(componente, (0, 0))

    pulita = superficie.copy()
    pulita.blit(
        tenute.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)),
        (0, 0), special_flags=pygame.BLEND_RGBA_MULT,
    )
    return pulita


def foglio(
    nome_file: str,
    ruoli: dict[str, str],
    palette: dict,
    ritagli: dict[str, tuple[int, int, int, int]],
    dimensione: tuple[int, int],
    *,
    chiave_palette: str = "",
    ripulisci: tuple[str, ...] = (),
    con_fori: tuple[str, ...] = (),
    colore_fori=(255, 255, 255),
) -> dict[str, pygame.Surface]:
    """Rasterizza `assets/grafica/<nome_file>` ricolorato e ne ritaglia i pezzi.

    `ruoli` mappa i codici colore del ricalco sui nomi di ruolo della palette;
    `ritagli` da' i rettangoli dei pezzi nello spazio di `dimensione`.
    I pezzi elencati in `ripulisci` passano da `solo_soggetto`, quelli elencati
    in `con_fori` da `chiudi_fori`.
    """
    # I RITAGLI fanno parte della chiave, non solo file/palette/dimensione. Due
    # giochi possono chiedere lo stesso foglio con la stessa palette ma pezzi
    # diversi -- il lupo vuole tutti e sei gli alberi, l'aquila i tre senza neve --
    # e senza i nomi nella chiave il secondo si ritrova i pezzi del primo: o un
    # KeyError, o (peggio) il pezzo sbagliato disegnato senza che nessuno se ne
    # accorga. Costa una rasterizzazione in piu' per ogni combinazione diversa,
    # una volta sola, e toglie di mezzo una trappola che aspettava il quarto gioco.
    # Stessa trappola per RIPULISCI/CON_FORI/COLORE_FORI: due chiamate con stesso
    # file/palette/dimensione/ritagli ma rifiniture diverse si ritroverebbero
    # altrimenti i pezzi dell'una nell'altra, in silenzio.
    chiave = (
        nome_file, chiave_palette, dimensione, tuple(sorted(ritagli)),
        tuple(sorted(ripulisci)), tuple(sorted(con_fori)), tuple(colore_fori),
    )
    if chiave in _CACHE:
        return _CACHE[chiave]

    percorso = config.CARTELLA_GRAFICA / nome_file
    testo = percorso.read_text(encoding="utf-8")
    testo = _sostituisci(testo, {c: esadecimale(palette[r]) for c, r in ruoli.items()})

    # In memoria: niente file temporanei, cosi' l'app gira anche installata in
    # una cartella di sola lettura e dentro l'eseguibile PyInstaller.
    intero = pygame.image.load_sized_svg(io.BytesIO(testo.encode("utf-8")), dimensione)

    pezzi: dict[str, pygame.Surface] = {}
    for nome, rettangolo in ritagli.items():
        pezzo = intero.subsurface(pygame.Rect(*rettangolo)).copy()
        if nome in ripulisci:
            pezzo = solo_soggetto(pezzo)
        if nome in con_fori:
            pezzo = chiudi_fori(pezzo, colore_fori)
        pezzi[nome] = pezzo
    del intero  # il foglio intero non serve piu': si tengono solo i ritagli

    _CACHE[chiave] = pezzi
    return pezzi


def macchia(superficie: pygame.Surface, colore) -> pygame.Rect | None:
    """Rettangolo della macchia piu' grande di quel colore, o None se non c'e'.

    Serve dove un soggetto porta dentro di se' una zona a tinta piatta su cui va
    stampato del testo: la zona chiara al centro della mela, quella dentro l'orma
    del lupo. La zona NON e' centrata sul rettangolo di ritaglio (picciolo e
    foglia della mela stanno tutti in alto e tirano su il centro geometrico), e
    non e' nemmeno grande quanto si crede: si misura invece di stimarla, cosi'
    resta giusta anche se un domani il ricalco cambia.

    Chi ci scrive dentro usa il rettangolo due volte: per centrare il testo e per
    sceglierne il corpo con `widget.font_nel_riquadro`.
    """
    maschera = pygame.mask.from_threshold(superficie, colore, (24, 24, 24, 255))
    rettangoli = maschera.get_bounding_rects()
    if not rettangoli:
        return None
    return max(rettangoli, key=lambda r: r.width * r.height)


def scala_ad_altezza(superficie: pygame.Surface, altezza: int) -> pygame.Surface:
    r = altezza / superficie.get_height()
    return pygame.transform.smoothscale(
        superficie, (max(1, round(superficie.get_width() * r)), max(1, altezza))
    )


def scala_nel_riquadro(superficie: pygame.Surface, larghezza_max: int,
                       altezza_max: int) -> pygame.Surface:
    """Scala il disegno perche' entri in un rettangolo, senza deformarlo.

    Il caso generale di `scala_per_contenere`, che e' il suo quadrato. Serve
    quando il soggetto e' molto piu' largo che alto e lo spazio disponibile pure:
    dentro un quadrato la tastiera delle Impostazioni veniva alta un quarto di
    quello che poteva, perche' a limitarla era il lato corto e non lo spazio.
    """
    larghezza, altezza = superficie.get_size()
    r = min(larghezza_max / larghezza, altezza_max / altezza)
    return pygame.transform.smoothscale(
        superficie, (max(1, round(larghezza * r)), max(1, round(altezza * r)))
    )


def scala_per_contenere(superficie: pygame.Surface, lato: int) -> pygame.Surface:
    """Scala il disegno perche' entri in un quadrato di `lato`, senza deformarlo.

    Serve quando i soggetti dello stesso foglio hanno proporzioni molto diverse
    (l'aquila ad ali spiegate e' larga e bassa, il cervo coi palchi e' alto e
    stretto): scalarli all'altezza farebbe debordare l'una e rimpicciolire l'altro.
    """
    return scala_nel_riquadro(superficie, lato, lato)


def scala_a_larghezza(superficie: pygame.Surface, larghezza: int) -> pygame.Surface:
    r = larghezza / superficie.get_width()
    return pygame.transform.smoothscale(
        superficie, (max(1, larghezza), max(1, round(superficie.get_height() * r)))
    )
