"""Wrapper di pygame.mixer: registry evento->clip, clip vocali e due canali.

Due canali: 'effetti' (suoni brevi, possono sovrapporsi) e 'voce' (monofonico,
una clip per volta, con ducking degli effetti). Volumi indipendenti da config.

Clip vocali (assets/audio/voce/*.wav, generate offline con scripts/genera_voci.ps1;
NESSUNA sintesi vocale a runtime): `annuncia("frasi")` legge l'etichetta, con
possibilita' di accodarne altre ("lezione" + "12"). Se una clip manca,
si ripiega sull'evento placeholder indicato: l'app funziona anche senza voci.

La riproduzione vocale si puo' SPEGNERE (Impostazioni -> Sonoro): `voce_attiva`
zittisce `annuncia` e basta -- gli effetti passano tutti da `riproduci` e non la
guardano, quindi restano. E' l'unico punto di strozzatura che serve, perche' la
voce dell'app passa tutta di qui.

Robusto: se il mixer non e' disponibile, degrada a no-op silenzioso.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pygame

import config
from core import nomi_caratteri
# Lo slug delle parole vive in core/ e non qui: lo deve leggere anche
# scripts/genera_manifesto_voci.py, che e' uno strumento di sviluppo e non deve
# tirarsi dietro pygame. Una tabella sola per generazione e runtime.
from core.parole import slug_parola  # noqa: F401  (riesportato: i giochi lo prendono da qui)


def slug_frase(testo: str) -> str:
    """Slug stabile della clip che legge una frase (indipendente dall'ordine).

    Deriva dal solo hash del testo, cosi' generazione (offline) e runtime
    concordano anche con le frasi mescolate. Il numero di lezione NON entra
    nello slug: la voce legge un testo, e a quale lezione quel testo sia
    assegnato non cambia una virgola di come suona. Tenerlo dentro significava
    che spostare una frase da una lezione all'altra ne buttava via la clip.
    """
    h = hashlib.md5(testo.encode("utf-8")).hexdigest()[:8]
    return f"frase_{h}"


def slug_lettera(carattere: str) -> str | None:
    """Slug della clip vocale che pronuncia un carattere, o None se ignoto.

    Non distingue maiuscole e minuscole: per quello serve `slugs_lettera`.
    """
    c = carattere.lower()
    speciale = nomi_caratteri.slug_di(c)
    if speciale:
        return speciale
    if len(c) == 1 and (("a" <= c <= "z") or c.isdigit()):
        return f"let_{c}"
    return None


def slugs_lettera(carattere: str) -> tuple[str, ...]:
    """Le clip da leggere in fila per annunciare un carattere.

    Una sola clip di norma; due per le maiuscole ("a" + "maiuscola"), che
    altrimenti suonerebbero identiche alle minuscole. Tupla vuota se il
    carattere non ha voce.
    """
    slug = slug_lettera(carattere)
    if slug is None:
        return ()
    if carattere.isupper():
        return (slug, nomi_caratteri.SLUG_MAIUSCOLA)
    return (slug,)


class GestoreSuoni:
    def __init__(
        self,
        cartella: Path = config.CARTELLA_AUDIO,
        registry: dict[str, str] | None = None,
        *,
        volume_voce: float = config.VOLUME_VOCE,
        volume_effetti: float = config.VOLUME_EFFETTI,
        eventi_voce: set[str] | None = None,
        ducking: bool = config.DUCKING_ABILITATO,
        voce_attiva: bool = True,
    ):
        self._registry = dict(registry if registry is not None else config.SUONI)
        self._eventi_voce = eventi_voce or set()  # in Fase 1 nessuno: clip vocali future
        self._suoni: dict[str, pygame.mixer.Sound] = {}
        self._attivo = pygame.mixer.get_init() is not None
        self._canale_effetti = None
        self._canale_voce = None
        self._ducking = ducking
        # Riproduzione vocale dei testi (Impostazioni -> Sonoro). Si cambia da
        # `main.App.imposta_voce`, quindi e' un attributo pubblico e non un
        # parametro soltanto: la scelta si applica subito, senza riavviare.
        self.voce_attiva = voce_attiva
        self._volume_effetti = volume_effetti
        self._effetti_abbassati = False
        # Quando e' stato detto l'ultima volta un annuncio con antirimbalzo.
        self._ultimo_annuncio: dict[tuple, float] = {}
        # Fino a quando una clip protetta (l'ingresso) non va coperta, e
        # l'annuncio di focus che nel frattempo aspetta il proprio turno.
        self._protetta_fino = 0.0
        self._rimandato: tuple[tuple[str, ...], str | None] | None = None
        # Le clip di un annuncio che non stanno ancora nella coda di pygame.
        # pygame tiene UNA clip in attesa dietro quella che suona, e fino al
        # 7 novembre 2026 questo era il limite di tutto l'impianto: due clip per
        # annuncio, non tre. Ora le altre aspettano qui e `aggiorna` le passa a
        # pygame una alla volta, appena la precedente e' partita: la clip in
        # attesa c'e' sempre, quindi fra una e l'altra non resta un buco.
        self._coda: list[pygame.mixer.Sound] = []

        if not self._attivo:
            return

        # Due canali riservati: 0 = voce (monofonico), 1 = effetti.
        pygame.mixer.set_num_channels(max(8, pygame.mixer.get_num_channels()))
        self._canale_voce = pygame.mixer.Channel(0)
        self._canale_effetti = pygame.mixer.Channel(1)
        self._canale_voce.set_volume(volume_voce)
        self._canale_effetti.set_volume(volume_effetti)

        for evento, nome_file in self._registry.items():
            percorso = cartella / nome_file
            if percorso.exists():
                try:
                    self._suoni[evento] = pygame.mixer.Sound(str(percorso))
                except pygame.error:
                    pass  # clip non caricabile: si prosegue senza

        # Clip vocali pre-generate (slug -> Sound). Cartella opzionale.
        self._voci: dict[str, pygame.mixer.Sound] = {}
        cartella_voce = cartella / "voce"
        if cartella_voce.is_dir():
            for percorso in cartella_voce.glob("*.wav"):
                try:
                    self._voci[percorso.stem] = pygame.mixer.Sound(str(percorso))
                except pygame.error:
                    pass

    def riproduci(self, evento: str, *, protetta: bool = False) -> None:
        """Riproduce la clip associata all'evento sul canale appropriato.

        `protetta`: finche' dura, gli annunci di focus tacciono e aspettano
        (vedi `annuncia`). Serve alla musichetta d'ingresso.
        """
        if not self._attivo:
            return
        suono = self._suoni.get(evento)
        if suono is None:
            return
        if protetta:
            self._proteggi(suono.get_length())
        if evento in self._eventi_voce:
            # Voce monofonica: una nuova annuncio interrompe la precedente.
            self._coda = []
            self._canale_voce.play(suono)
            if self._ducking:
                # Ducking: abbassa gli effetti mentre parla la voce.
                self._canale_effetti.set_volume(self._volume_effetti * 0.3)
                self._effetti_abbassati = True
        else:
            # Effetti: forza la riproduzione anche se il canale e' occupato.
            self._canale_effetti.play(suono)

    def annuncia(self, *slugs: str, fallback: str | None = None,
                 antirimbalzo: float = 0.0, protetta: bool = False,
                 cede: bool = False) -> None:
        """Legge una o piu' clip vocali in sequenza (es. "lezione", "num_12").

        Canale voce monofonico: un nuovo annuncio interrompe il precedente.
        Se nessuna clip richiesta esiste, riproduce l'evento `fallback` (se dato).

        `antirimbalzo` (secondi) fa ignorare la richiesta se lo STESSO annuncio e'
        gia' partito da meno di quel tempo. Serve al focus del mouse: sul bordo di
        un pulsante il puntatore entra e esce di continuo e la clip ripartiva da
        capo a ogni rientro. Di default e' spento, perche' un annuncio chiesto dal
        bambino (il "Ripeti frase") deve poter ripartire sempre.

        `protetta`: questa clip non va coperta (il nome del software all'ingresso).
        `cede`: questo e' un annuncio di FOCUS, quindi aspetta il proprio turno se
        una clip protetta sta ancora suonando. Non si perde: parte da solo appena
        l'ingresso e' finito (`aggiorna`).
        """
        if not self._attivo:
            return
        # Prima di tutto il resto: se cede, non deve nemmeno segnare
        # l'antirimbalzo, altrimenti si bloccherebbe da se' alla ripartenza.
        if cede and self._protetta_in_corso():
            self._rimandato = (slugs, fallback)
            return
        if antirimbalzo > 0.0:
            ora = pygame.time.get_ticks() / 1000.0
            chiave = (slugs, fallback)
            precedente = self._ultimo_annuncio.get(chiave)
            if precedente is not None and ora - precedente < antirimbalzo:
                return
            self._ultimo_annuncio[chiave] = ora
        if not self.voce_attiva:
            # Voce spenta dall'educatrice: nessuna clip parlata, ma il RIPIEGO
            # suona lo stesso. Non e' un'incoerenza: gli eventi di `config.SUONI`
            # sono tutti campanelli e non parole (`EVENTI_VOCE` dice solo su quale
            # canale suonano), e quel campanello e' l'unico segnale che resta a chi
            # sposta il focus. Cade invece l'annuncio in attesa, che era una voce.
            self._rimandato = None
            self._coda = []
            if fallback:
                self.riproduci(fallback, protetta=protetta)
            return
        suoni =[self._voci[s] for s in slugs if s and s in self._voci]
        # Una voce nuova rende stantio l'annuncio di focus in attesa: se e'
        # cambiata schermata, quella parola non c'entra piu' niente.
        self._rimandato = None
        if not suoni:
            if fallback:
                self.riproduci(fallback, protetta=protetta)
            return
        if protetta:
            self._proteggi(sum(s.get_length() for s in suoni))
        self._canale_voce.play(suoni[0])
        if len(suoni) > 1:
            self._canale_voce.queue(suoni[1])  # pygame accoda una sola clip extra...
        self._coda = suoni[2:]                 # ...le altre le passa `aggiorna`
        if self._ducking:
            self._canale_effetti.set_volume(self._volume_effetti * 0.3)
            self._effetti_abbassati = True

    def durata_voce(self, *slugs: str) -> float:
        """Quanto durano in tutto le clip richieste, in secondi (0.0 se mancano).

        Serve al minigioco della guida, dove l'invito a premere la barra
        spaziatrice compare SOLO quando Silvia ha finito di parlare (richiesta di
        Riccardo, 16 agosto 2026). La durata la da' il file e non un numero scelto
        a mano: rigenerare la clip a una velocita' diversa ritara l'attesa da se',
        che e' la stessa regola gia' usata dalla clip d'ingresso protetta.

        Zero anche quando l'audio e' spento del tutto: chi chiama deve avere una
        riserva, se no la schermata resterebbe bloccata su una macchina muta.

        **NON guarda `voce_attiva`, ed e' voluto** (10 settembre 2026): la clip non
        si sente ma il tempo che dava per leggere quella battuta serve uguale. Le
        tre schermate parlate che misurano di qui -- il dialogo della parete, il
        pastore, la guida -- tengono cosi' la battuta a schermo per lo stesso tempo
        a voce accesa e a voce spenta, e non c'e' una riga da cambiare in nessuna
        delle tre. Si spegne la riproduzione, non la misura.
        """
        if not self._attivo:
            return 0.0
        return sum(self._voci[s].get_length() for s in slugs if s in self._voci)

    def durata_evento(self, evento: str) -> float:
        """Quanto dura la clip di un evento sonoro, in secondi (0.0 se manca).

        Il gemello di `durata_voce` per il canale effetti. Serve al nono
        minigioco, che tiene a schermo la scena del lupo e della luna piena
        finche' l'ululato non e' finito: l'attesa la detta il file, non un
        numero scelto a mano, cosi' sostituire la clip ritara la schermata da
        se'. Zero anche a mixer spento -- chi chiama deve avere una riserva, se
        no su una macchina muta la schermata passerebbe di colpo.
        """
        if not self._attivo:
            return 0.0
        suono = self._suoni.get(evento)
        return suono.get_length() if suono is not None else 0.0

    # --- clip d'ingresso protetta --------------------------------------------
    def _proteggi(self, durata: float) -> None:
        """Zittisce gli annunci di focus per `durata` secondi (mai accorciare).

        La durata e' quella vera della clip, non un numero scelto a mano: cosi'
        cambiare la musichetta o la clip del titolo ritara la finestra da se'.
        """
        ora = pygame.time.get_ticks() / 1000.0
        self._protetta_fino = max(self._protetta_fino, ora + durata)

    def _protetta_in_corso(self) -> bool:
        return pygame.time.get_ticks() / 1000.0 < self._protetta_fino

    def interrompi_protezione(self) -> None:
        """Il bambino ha premuto un tasto o cliccato: comanda lui, non l'ingresso.

        Un movimento del mouse NON conta -- il puntatore puo' trovarsi sopra una
        tessera senza che nessuno l'abbia toccato, ed e' proprio il caso da cui
        nasce tutto questo. Cade anche l'annuncio in attesa: l'azione appena fatta
        ne produrra' uno suo.
        """
        self._protetta_fino = 0.0
        self._rimandato = None

    def ferma_voce(self) -> None:
        """Taglia l'annuncio in corso.

        Serve alla pagina Crediti, la cui clip dura circa un minuto: uscendo, la
        voce non deve continuare a parlare sopra la schermata successiva. Gli
        altri annunci sono corti e si interrompono da soli col successivo.
        """
        if self._attivo and self._canale_voce is not None:
            self._coda = []
            self._canale_voce.stop()

    def aggiorna(self) -> None:
        """Da chiamare ogni frame: ducking a fine voce e annuncio rimandato.

        Qui l'ingresso "consegna" la voce al resto dell'app: appena la clip
        protetta e' finita parte l'annuncio di focus rimasto in attesa, cioe'
        l'etichetta su cui il puntatore si trova adesso.
        """
        if not self._attivo:
            return
        if self._coda and self._canale_voce.get_queue() is None:
            # La clip che aspettava e' partita: si mette in attesa la prossima.
            # Se intanto il canale si e' fermato (un fotogramma lunghissimo),
            # `queue` su un canale fermo la fa partire subito: non si perde.
            self._canale_voce.queue(self._coda.pop(0))
        if self._rimandato is not None and not self._protetta_in_corso():
            slugs, fallback = self._rimandato
            self._rimandato = None
            self.annuncia(*slugs, fallback=fallback)
        if not self._effetti_abbassati:
            return
        if not self._canale_voce.get_busy():
            self._canale_effetti.set_volume(self._volume_effetti)
            self._effetti_abbassati = False
