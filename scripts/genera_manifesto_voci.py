"""Genera il manifesto delle clip vocali (scripts/voci_manifest.csv).

STRUMENTO DI SVILUPPO, non parte dell'app a runtime. Elenca tutte le frasi da
registrare: scripts/genera_voci.ps1 le trasforma in WAV con la voce italiana di
Windows (SAPI, solo in fase di build: a runtime l'app resta 100% offline e
riproduce i WAV come qualunque altra clip).

Formato CSV: slug;testo   ->   assets/audio/voce/<slug>.wav
"""
from __future__ import annotations

import csv
import hashlib
import json
import string
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RADICE))
USCITA = Path(__file__).resolve().parent / "voci_manifest.csv"

import config  # noqa: E402  (dopo l'inserimento della radice in sys.path)
from core import lezioni as mod_lezioni  # noqa: E402
from core import nomi_caratteri  # noqa: E402
from core.parole import slug_parola  # noqa: E402  (la stessa che usa il runtime)
from core.testo_parlato import testo_per_voce  # noqa: E402
from giochi import elenco  # noqa: E402  (i titoli dei giochi, derivati e non riscritti)


def _slug_frase(testo: str) -> str:
    """Deve coincidere con audio.suoni.slug_frase (stesso hash)."""
    h = hashlib.md5(testo.encode("utf-8")).hexdigest()[:8]
    return f"frase_{h}"

ETICHETTE = {
    # pulsanti e voci di menu
    "esercizi": "Esercizi",
    # Il secondo pulsante del menu del bambino: era "Statistiche" fino al 26
    # agosto 2026. Lo slug e' anche il nome della voce in ui/scena_profilo.py.
    "record_giochi": "Record giochi",
    "tasti": "Tasti",
    # "Parole e frasi" dal 23 ottobre 2026 (E3): lo slug resta "frasi" perche' e'
    # l'id della voce in ui/scena_percorso.py; la clip va rifatta per nome.
    "frasi": "Parole e frasi",
    "gioco": "Gioco",
    # "Istruzioni" dal 10 settembre 2026: era "Come si fa" (e lo slug era
    # "come_si_fa"). In ui/scena_percorso.py lo slug E' l'id della voce.
    "istruzioni": "Istruzioni",
    # I due MAIUSC sono TASTI DIVERSI e vanno detti diversi: alla lezione 8 si
    # impara quello destro, alla 9 quello sinistro, e finche' le due clip
    # dicevano tutt'e due "maiuscolo" le due lezioni annunciavano la stessa
    # cosa (segnalato dall'educatrice). Il nome arriva da qui anche al
    # Tutorial, passando per core/lezioni.py::voce_di.
    "maiuscolo_destro": "Maiuscolo destro",
    "maiuscolo_sinistro": "Maiuscolo sinistro",
    # Le tessere della home e il pulsante dell'educatrice, 10 settembre 2026:
    # "Nuovo sentiero"/"Sentieri salvati"/"Elimina sentieri" (3 settembre) sono
    # tornati a dire profilo. Il punto interrogativo sta nel TESTO, mai nello
    # slug -- come "come_ti_chiami".
    "nuovo_profilo": "Nuovo profilo",
    "chi_si_allena_oggi": "Chi si allena oggi?",
    "elimina_profili": "Elimina profili",
    "si": "Sì",
    "no": "No",
    "impostazioni": "Impostazioni",
    # La quarta tessera dell'hub Impostazioni e le sue due righe (10 settembre
    # 2026). Il testo delle due righe e' lo STESSO che si legge a schermo: sono
    # una preferenza che si sente, e sentirne dire meta' sarebbe peggio di niente.
    "sonoro": "Sonoro",
    "voce_testi_attivata": "Riproduzione vocale testi attivata",
    "voce_testi_disattivata": "Riproduzione vocale testi disattivata",
    # La quinta tessera dell'hub Impostazioni e le sue due righe (11 settembre
    # 2026). Le righe sono due e basta: l'avviso "Si applica alla prossima
    # apertura" e' stato tolto insieme alla rinuncia che descriveva, quando il
    # cambio di modalita' e' diventato immediato.
    "schermo": "Schermo",
    "schermo_intero": "Schermo intero",
    "finestra": "Finestra",
    # La sesta tessera dell'hub Impostazioni (E11, 24 ottobre 2026): i giochi da
    # togliere dalla scelta. Al focus ogni card dice il titolo del gioco (le clip
    # `gioco_*` qui sotto), all'Invio si sente lo stato nuovo. L'avviso per
    # l'ultimo gioco acceso e' piu' giu', letto da config come la scritta.
    "giochi": "Giochi",
    # La settima tessera, solo nella versione dello Store (15 dicembre 2026).
    "icona_sul_desktop": "Icona sul desktop",
    "gioco_acceso": "Acceso",
    "gioco_spento": "Spento",
    "prosegui": "Prosegui",
    "indietro": "Indietro",
    # Le due frecce della schermata "Scegli il gioco" (27 agosto 2026). "indietro"
    # e' la stessa clip del pulsante globale: la freccia che torna alla pagina
    # precedente dice la stessa parola, e due clip uguali sarebbero due file.
    "avanti": "Avanti",
    "scegli_il_gioco": "Scegli il gioco",
    # I due pulsanti in fondo all'esercizio Frasi (23 agosto 2026).
    "cambia_frase": "Cambia frase",
    "ripeti_frase": "Ripeti frase",
    "lezione": "Lezione",
    # "crediti" e "brano_crediti" tolti il 3 settembre 2026 insieme alla
    # schermata (archivio/scena_crediti.py): il credito autori in home e' solo
    # scritto, non letto.
    # annunci
    "il_sentiero_delle_dita": "Il sentiero delle dita",
    "come_ti_chiami": "Come ti chiami?",
    # "il tuo animale" fino all'aggiunta della guida, che animale non e'.
    "scegli_avatar": "Scegli il tuo personaggio",
    "benvenuto": "Benvenuto!",
    # "Ottimo lavoro!" lo dicono le due schermate d'esercizio (richiesta
    # dell'educatrice, 23 agosto 2026) e da 10 settembre 2026 anche tutti e dieci
    # i minigiochi, che prima dicevano "Bravo!" -- una clip sola per tutti, vedi
    # config.SLUG_FINE_PARTITA. "Nuovo record!" si ACCODA a quella quando il
    # record cade: sono due clip, il massimo che il canale voce mette in fila.
    "ottimo_lavoro": "Ottimo lavoro!",
    "nuovo_record": "Nuovo record!",
    # Il titolo di fine partita quando le vite sono finite (E16, ottobre 2026):
    # config.TITOLO_RIPROVA / config.SLUG_RIPROVA.
    "riprovaci": "Riprovaci!",
    "frase_completata": "Frase completata!",
    # La domanda di Esc durante partite ed esercizi (main.py, D9 del piano di
    # ottobre 2026). Il testo si COMPONE da quello a schermo, cosi' voce e
    # scritta non possono divergere.
    "vuoi_uscire": " ".join((config.TESTO_VUOI_USCIRE,) + config.RIGHE_VUOI_USCIRE),
    "bloccato": "Bloccato",
    "ancora_esercizio": "Ancora un po' di esercizio e si sblocca",
    # Senza "Bravo!"/"Fantastico!" in testa: queste due clip si accodano a
    # "Ottimo lavoro!", e due esclamazioni di fila erano una di troppo.
    "sbloccato_frasi": "Hai sbloccato parole e frasi!",
    "sbloccato_gioco": "Hai sbloccato i giochi!",
    # velocita' gioco (controllo educatrice)
    "lento": "Lento",
    "medio": "Medio",
    "veloce": "Veloce",
    # palette
    "rosso_su_nero": "Rosso su nero",
    "giallo_su_nero": "Giallo su nero",
    "bianco_su_nero": "Bianco su nero",
    "nero_su_bianco": "Nero su bianco",
    "bianco_su_blu": "Bianco su blu",
    # La voce della palette monocromatica: ui/scena_colori.py la chiede con
    # questo slug e finora mancava dal manifesto, quindi dopo un clone pulito
    # quella riga restava muta.
    "monocromatica_giallo_su_nero": "Monocromatica giallo su nero",
    # tessere dell'hub Impostazioni. Lo slug "colori" non c'entra niente con la
    # palette di id "colori", che e' "Rosso su nero" e ha il suo slug qui sopra.
    "colori": "Colori",
    "carattere": "Carattere",
    "tastiera": "Tastiera",
    # font (ui/scena_font.py). A schermo c'e' il nome tecnico, qui il nome
    # SEMPLICE: SAPI su "parentesi" e su "Hyperlegible" fa un pasticcio. Le due
    # forme stanno insieme in config.FONT_DISPONIBILI.
    "font_arial": "Arial",
    # Atkinson ("Alta leggibilità") e' uscito il 24 ottobre 2026 (E5, D4): al
    # suo posto i due caratteri liberi nuovi. Come si pronunciano lo si sente al
    # giro di generazione.
    "font_luciole": "Luciole",
    "font_dejavu": "DejaVu Sans",
    # geometrie di tastiera (ui/scena_tastiere.py). Stesso trattamento a due
    # forme dei font: a schermo il nome col segno che si riconosce guardando la
    # propria tastiera ("Invio non a L", "< > vicino ad ALT GR"), qui il nome
    # corto -- SAPI sulle parentesi e sui simboli fa lo stesso pasticcio. Le due
    # forme stanno insieme in config.TASTIERE_DISPONIBILI. Chi ascolta e'
    # l'educatrice, non il bambino: bastano corte (richiesta di Riccardo).
    "tastiera_iso": "Tastiera ISO",
    "tastiera_mista": "Tastiera mista",
    "tastiera_ansi": "Tastiera ANSI italiana",
    # avatar: i sei animali di montagna fra cui sceglie il bambino. La guida e
    # il rifugista non sono piu' avatar dal 24 ottobre 2026 (E8, D5 del piano di
    # ottobre): le loro due clip ("La guida", "Il rifugista") non le chiede piu'
    # nessuno.
    "marmotta": "Marmotta",
    "stambecco": "Stambecco",
    "aquila": "Aquila",
    "orso": "Orso",
    "lupo": "Lupo",
    "cervo": "Cervo",
    # dita (tutorial)
    "mignolo_sinistro": "Mignolo sinistro",
    "anulare_sinistro": "Anulare sinistro",
    "medio_sinistro": "Medio sinistro",
    "indice_sinistro": "Indice sinistro",
    "pollice": "Pollice",
    "indice_destro": "Indice destro",
    "medio_destro": "Medio destro",
    "anulare_destro": "Anulare destro",
    "mignolo_destro": "Mignolo destro",
    # tasti che un carattere non lo producono affatto, ma sono "tasti nuovi" di
    # una lezione e il Tutorial li deve nominare (core/lezioni.py::voce_di)
    "tasto_invio": "Invio",
    "tasto_altgr": "Alt Gr",
}
# I nomi dei caratteri speciali (accentate comprese) e la clip "maiuscola" non
# stanno qui ma in core/nomi_caratteri.py, insieme al carattere che nominano:
# a runtime serve la stessa tabella per sapere quale clip riprodurre, e tenerne
# due copie e' gia' costato venti caratteri muti.


# Slug -> testo di TUTTE le clip che nominano qualcosa: le etichette di qui piu'
# i nomi dei caratteri. Serve all'annuncio "Lezione N, tasti nuovi ..." per non
# riscrivere quei nomi una seconda volta.
_TESTI_DELLE_CLIP = {**ETICHETTE, **dict(nomi_caratteri.clip_da_generare())}


# Il NOME italiano delle 26 lettere, per l'elenco dei tasti nuovi.
#
# Serve perche' SAPI, davanti a una lettera sola, non legge sempre il nome della
# lettera: legge l'ABBREVIAZIONE che quella lettera e' in italiano. "Tasti nuovi:
# q, z, p, n." finiva in "... pi, NUMERO", perche' "n." e' l'abbreviazione di
# "numero" (segnalato dall'educatrice). Scrivendo il nome per esteso non c'e' piu'
# niente da espandere, e il suono che esce e' lo stesso che SAPI produceva quando
# indovinava. Le cinque vocali si scrivono da se': il loro nome E' la lettera.
#
# Vale solo per le lettere semplici dentro questo elenco: le accentate hanno gia'
# un nome discorsivo in core/nomi_caratteri.py ("a accentata"), e le cifre le
# legge come numeri, che e' giusto.
#
# LA "Q" SI SCRIVE DA SE' come le vocali, ed e' misurato e non dedotto (11
# settembre 2026, segnalazione di Riccardo: "cu" usciva come un suono informe).
# Nessuna grafia del nome la fa suonare come la lettera -- "cu", "qu", "ku", "cu'"
# e "CU" durano tutte da 1,7 a 2,8 volte la clip `let_q.wav`, cioe' SAPI le legge
# come sillabe o sigle. La "q" nuda invece produce un file IDENTICO byte per byte
# a `let_q.wav`, e resta identica anche seguita da virgola o da punto: davanti a
# lei l'espansione dell'abbreviazione, che e' il motivo di questa tabella, non
# scatta. Dentro la frase la differenza si misura: la "q" ci aggiunge 0,634 s, la
# "cu" 1,053.
NOME_LETTERA = {
    "a": "a", "b": "bi", "c": "ci", "d": "di", "e": "e", "f": "effe",
    # "gei" e "vi" (non "i lunga" e "vu") dal 12 ottobre 2026, voce Gemini: la clip
    # della lettera da sola dice cosi', su richiesta di Riccardo, e l'elenco della
    # lezione deve dire lo stesso nome.
    "g": "gi", "h": "acca", "i": "i", "j": "gei", "k": "cappa",
    "l": "elle", "m": "emme", "n": "enne", "o": "o", "p": "pi", "q": "q",
    "r": "erre", "s": "esse", "t": "ti", "u": "u", "v": "vi",
    "w": "doppia vu", "x": "ics", "y": "ipsilon", "z": "zeta",
}
# Le lettere il cui NOME e' la lettera stessa: le cinque vocali (il loro nome e'
# la vocale) piu' la "q" (vedi sopra). Le usa il test che pretende che le altre
# abbiano un nome per esteso.
SI_DICONO_DA_SE = "aeiouq"


def _nome_del_tasto(voce: str) -> str:
    """Come si chiama a voce un tasto nuovo di una lezione (voce di `nuovi`).

    Si deriva, non si riscrive: dal token si passa per `core.lezioni.voce_di()`
    allo SLUG della clip che lo nomina nel Tutorial, e dallo slug al testo. Cosi'
    la parola che il Percorso dice e quella che dice il Tutorial sono la stessa
    per costruzione. Minuscolo perche' sta dentro un elenco.

    Le lettere semplici sono l'eccezione e passano da `NOME_LETTERA`: la loro clip
    dice la LETTERA ("n"), che e' giusto quando la si pronuncia da sola ma dentro
    una frase SAPI la espande come abbreviazione (vedi la tabella).
    """
    slug = mod_lezioni.voce_di(voce)
    if slug is not None:
        return _TESTI_DELLE_CLIP[slug].lower()
    nome = nomi_caratteri.NOMI.get(voce)
    if nome:
        return nome[1].lower()
    return NOME_LETTERA.get(voce, voce)


def _testo_lezione(numero: int, nuovi: list[str]) -> str:
    """La clip del Percorso: "Lezione 3. Tasti nuovi: g, h, u, r."

    UNA clip sola e non due in coda (richiesta dell'educatrice, 23 agosto 2026):
    fra due clip accodate resta una pausa udibile, ed e' lo stesso motivo per cui
    "Lezione N" non e' mai stata "lezione" + "N".
    """
    tasti = ", ".join(_nome_del_tasto(v) for v in nuovi)
    return f"Lezione {numero}. Tasti nuovi: {tasti}."


def main() -> None:
    # Lezioni e frasi da dati/lezioni.json: e' il file che decide quante clip
    # "Lezione N" e "N" servono, cosi' cambiare il numero di lezioni non lascia
    # indietro il manifesto.
    dati = json.loads((RADICE / "dati" / "lezioni.json").read_text(encoding="utf-8"))

    righe: list[tuple[str, str]] = list(ETICHETTE.items())
    righe += [(f"let_{c}", c) for c in string.ascii_lowercase]
    righe += [(f"let_{c}", c) for c in string.digits]
    righe += nomi_caratteri.clip_da_generare()
    righe += [(f"num_{n}", str(n)) for n in range(1, len(dati["lezioni"]) + 1)]

    # I titoli dei minigiochi, letti quando la card prende il focus nella
    # schermata "Scegli il gioco". Si LEGGONO da giochi/elenco.py, non si
    # riscrivono qui: cosi' il nome sulla card e il nome nella clip non possono
    # divergere, ed e' la stessa regola dei nomi dei tasti. I posti che non
    # esistono ancora non hanno clip -- il loro quadrato e' vuoto e muto.
    righe += [(f"gioco_{posto.chiave}", posto.titolo)
              for posto in elenco.GIOCHI if posto.esiste]
    # Impostazioni -> Giochi: l'avviso quando si prova a spegnere l'ultimo
    # gioco acceso. Lo stesso testo della scritta a schermo.
    righe.append(("resta_un_gioco", config.TESTO_AVVISO_GIOCHI))
    # L'icona sul desktop (ui/scena_icona.py, 15 dicembre 2026): una clip per
    # pagina, titolo e righe di fila, gli stessi della schermata.
    righe += [(slug, " ".join((titolo,) + testo))
              for slug, titolo, testo in config.ICONA_PAGINE.values()]

    # La pagina "Dove mettere le dita" delle Istruzioni della lezione 1 (E15,
    # 24 ottobre 2026): una clip per passo, testo letto da config come la scena.
    righe += [(slug, testo) for slug, _, testo, _ in config.ISTRUZIONI_PASSI_DITA]

    # Il pannello della fase "pronti" degli altri quattro giochi (29 agosto 2026,
    # stessa idea del quinto piu' sotto): la schermata di gioco compare gia'
    # ferma, con sopra un pannello che dice cosa si digita e come si comincia,
    # letto per intero dalla voce. Il testo viene da config, lo stesso che finisce
    # a schermo. Gli a capo sono per l'occhio: alla voce diventano spazi.
    righe.append((config.GIOCO_SLUG_PRONTI,
                  config.GIOCO_ISTRUZIONI_PRONTI.replace(chr(10), " ")))
    righe.append((config.ORSO_SLUG_PRONTI,
                  config.ORSO_ISTRUZIONI_PRONTI.replace(chr(10), " ")))
    righe.append((config.LUPO_SLUG_PRONTI,
                  config.LUPO_ISTRUZIONI_PRONTI.replace(chr(10), " ")))
    righe.append((config.AQUILA_SLUG_PRONTI,
                  config.AQUILA_ISTRUZIONI_PRONTI.replace(chr(10), " ")))
    righe.append((config.PESCA_SLUG_PRONTI,
                  config.PESCA_ISTRUZIONI_PRONTI.replace(chr(10), " ")))
    righe.append((config.PASTORE_SLUG_PRONTI,
                  config.PASTORE_ISTRUZIONI_PRONTI.replace(chr(10), " ")))
    righe.append((config.PARETE_SLUG_PRONTI,
                  config.PARETE_ISTRUZIONI_PRONTI.replace(chr(10), " ")))
    righe.append((config.LUNA_SLUG_PRONTI,
                  config.LUNA_ISTRUZIONI_PRONTI.replace(chr(10), " ")))
    righe.append((config.ELENA_SLUG_PRONTI,
                  config.ELENA_ISTRUZIONI_PRONTI.replace(chr(10), " ")))

    # Le clip parlate del decimo minigioco (7 settembre 2026): la reazione alla
    # tappa e l'invito a proseguire piu' veloce si accodano sulla STESSA
    # chiamata di `annuncia` (due clip e' il massimo che il canale voce
    # monofonico riesce a mettere in fila), ed entrambe hanno il loro slug
    # cosi' compaiono anche separate nel pannello a schermo.
    righe.append((config.ELENA_SLUG_TAPPA,
                  config.ELENA_FRASE_TAPPA.replace(chr(10), " ")))
    righe.append((config.ELENA_SLUG_SFIDA,
                  config.ELENA_ISTRUZIONI_SFIDA.replace(chr(10), " ")))

    # Le clip parlate del settimo minigioco (1 settembre 2026). Due sono le
    # battute del pastore -- quella d'apertura e quella del maglione vinto -- e la
    # terza e' l'invito alla sfida, che si ACCODA alla seconda: due clip sono
    # esattamente il massimo che il canale voce monofonico riesce a mettere in
    # fila. Come per Silvia, il testo viene da config, lo stesso che finisce a
    # schermo, e gli slug cominciano tutti per "pastore_" cosi' genera_voci.ps1 li
    # legge alla velocita' della prosa.
    righe.append((config.PASTORE_SLUG_INTRO,
                  config.PASTORE_FUMETTO_INTRO.replace(chr(10), " ")))
    righe.append((config.PASTORE_SLUG_MAGLIONE,
                  config.PASTORE_FUMETTO_MAGLIONE.replace(chr(10), " ")))
    righe.append((config.PASTORE_SLUG_SFIDA,
                  config.PASTORE_ISTRUZIONI_SFIDA.replace(chr(10), " ")))

    # Le clip parlate dell'ottavo minigioco (2 settembre 2026). Qui sono SEI e
    # non tre perche' il gioco si apre con un dialogo a tre battute e si chiude
    # con uno a due: le battute passano una alla volta, e ognuna ha la sua clip.
    # Non e' una scelta di ritmo -- il canale voce e' monofonico e accoda una
    # sola clip in piu', quindi mandarne tre insieme taglierebbe le prime due.
    # Come sempre il testo viene da config, lo stesso che finisce a schermo:
    # quello che si vede e quello che si sente non possono divergere.
    righe.append((config.PARETE_SLUG_INTRO_1,
                  config.PARETE_INTRO_1.replace(chr(10), " ")))
    righe.append((config.PARETE_SLUG_INTRO_2,
                  config.PARETE_INTRO_2.replace(chr(10), " ")))
    righe.append((config.PARETE_SLUG_INTRO_3,
                  config.PARETE_INTRO_3.replace(chr(10), " ")))
    righe.append((config.PARETE_SLUG_VETTA_1,
                  config.PARETE_VETTA_1.replace(chr(10), " ")))
    righe.append((config.PARETE_SLUG_VETTA_2,
                  config.PARETE_VETTA_2.replace(chr(10), " ")))
    righe.append((config.PARETE_SLUG_SFIDA,
                  config.PARETE_ISTRUZIONI_SFIDA.replace(chr(10), " ")))

    # Le clip parlate del quinto minigioco. Il testo viene da config, lo stesso
    # che finisce a schermo: quello che si vede e quello che si sente non possono
    # divergere. Le prime due sono le battute della guida; le altre due sono
    # nate il 29 agosto 2026, quando l'audio ha smesso di leggere soltanto
    # quello che dice Silvia e ha cominciato a dire anche COME SI GIOCA -- per un
    # ipovedente quelle righe erano le uniche che spiegavano il gioco, ed erano
    # scritte e mute. Gli slug cominciano tutti per "silvia_", e per questo
    # genera_voci.ps1 li legge da solo alla velocita' della prosa.
    righe.append((config.SILVIA_SLUG_INTRO, config.SILVIA_FUMETTO_INTRO))
    righe.append((config.SILVIA_SLUG_RIFUGIO, config.SILVIA_FUMETTO_RIFUGIO))
    righe.append((config.SILVIA_SLUG_INVITO, config.SILVIA_INVITO_INTRO))
    # Gli a capo del pannello servono all'occhio, non alla voce: si leggono come
    # pause di frase, quindi diventano spazi.
    righe.append((config.SILVIA_SLUG_PRONTI,
                  config.SILVIA_ISTRUZIONI_GIOCO.replace(chr(10), " ")))
    # L'invito a ripartire dell'arrivo al rifugio: nato il 29 agosto 2026, si
    # accoda alla battuta della guida come `silvia_invito` si accoda a
    # `silvia_seguimi`. Anche qui l'a capo e' per l'occhio e diventa uno spazio.
    righe.append((config.SILVIA_SLUG_INVITO_RIFUGIO,
                  config.SILVIA_INVITO_RIFUGIO.replace(chr(10), " ")))
    # Le parole del gioco della guida: una clip per parola, letta quando la parola
    # esce dallo zaino. Vengono da dati/parole.json, cosi' aggiungerne una al
    # corpus basta a farle nascere la clip al prossimo giro.
    parole = json.loads(
        (RADICE / "dati" / "parole.json").read_text(encoding="utf-8")
    )["parole"]
    righe += [(slug_parola(p), p) for p in parole]

    visti: set[str] = set()
    for lez in dati["lezioni"]:
        n = lez["numero"]
        righe.append((f"lezione_{n}", _testo_lezione(n, lez["nuovi"])))
        for frase in lez.get("frasi", []):
            # Lo slug e' l'hash del testo ORIGINALE, non di quello parlato: cosi'
            # cambiare come si legge un simbolo non rinomina mille file (e non
            # lascia orfana nessuna clip gia' sul disco dell'educatrice).
            slug = _slug_frase(frase)
            if slug in visti:
                continue
            visti.add(slug)
            righe.append((slug, testo_per_voce(frase)))

    # Uno slug = un testo. Se due tabelle diverse rivendicano lo stesso slug con
    # testi diversi, l'ultima riga scritta vincerebbe in silenzio e la clip
    # direbbe la cosa sbagliata: meglio fermarsi.
    testo_di: dict[str, str] = {}
    for slug, testo in righe:
        if testo_di.setdefault(slug, testo) != testo:
            raise SystemExit(
                f"slug '{slug}' con due testi diversi: "
                f"'{testo_di[slug]}' e '{testo}'"
            )

    with USCITA.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        for slug, testo in righe:
            w.writerow([slug, testo])
    print(f"Manifesto scritto: {USCITA} ({len(righe)} clip)")


if __name__ == "__main__":
    main()
