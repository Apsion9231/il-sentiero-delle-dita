"""Test della normalizzazione del testo parlato delle frasi.

Nasce da cinque segnalazioni dell'educatrice (23 agosto 2026), tutte con la
stessa radice: il testo arrivava a SAPI nudo, e a decidere come leggere `<`, `*`,
`/`, `(`, `)` e la punteggiatura era l'euristica interna della voce di Windows.
Cosi' `5>3 e 3<5` perdeva i due segni e `tre quarti fa 3/4` veniva letta "tre
quarti fa tre quarti" -- tautologica, e per un bambino che si appoggia
all'ascolto non dice niente.

Il test che conta davvero e' l'ultimo: passa sul CORPUS VERO e cade se domani si
insegna un simbolo nuovo che nessuno ha pensato a far leggere.
"""
import json
from pathlib import Path

import pytest

from core import nomi_caratteri
from core import testo_parlato

# TRAPPOLA: `testo_per_voce` comincia per "test", e pytest raccoglie come test
# ogni funzione di un modulo di test il cui nome cominci cosi'. Importarla nuda
# (o anche solo assegnarla a un nome di modulo) la fa eseguire come se fosse un
# caso di prova, con un errore di fixture mancante. Si chiama col modulo davanti.

RADICE = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def frasi() -> list[str]:
    dati = json.loads((RADICE / "dati" / "lezioni.json").read_text(encoding="utf-8"))
    return [f for lez in dati["lezioni"] for f in lez.get("frasi", [])]


# --- i casi segnalati dall'educatrice, uno per uno ----------------------------
@pytest.mark.parametrize("frase,atteso", [
    # 3) < e > non venivano letti affatto
    ("5>3 e 3<5", "5 maggiore 3 e 3 minore 5"),
    ("Tutti i numeri < 0.", "Tutti i numeri minore 0, punto"),
    # 2) l'asterisco della moltiplicazione si legge "per"
    ("Calcola 4*3", "Calcola 4 per 3"),
    ("6 * 7 = 42", "6 per 7 uguale 42"),
    # 5) la barra va letta, se no "tre quarti fa 3/4" diventa una tautologia
    ("tre quarti fa 3/4", "tre quarti fa 3 barra 4"),
    ("Oggi è il 12/10/1999", "Oggi è il 12 barra 10 barra 1999"),
    # 4) le parentesi
    ("Il gatto (nero) dorme.", "Il gatto parentesi aperta nero parentesi chiusa dorme, punto"),
    # 4) la punteggiatura
    ("Ho sete; cerco dell'acqua.", "Ho sete punto e virgola cerco dell'acqua, punto"),
    ("Vero o falso: 12 > 11", "Vero o falso due punti 12 maggiore 11"),
    ("Quanto fa 4*4?", "Quanto fa 4 per 4, punto interrogativo"),
    ("Ha detto \"vieni\".", "Ha detto virgolette vieni virgolette, punto"),
    ("Che bello!", "Che bello, punto esclamativo"),
    # gli altri segni, che non erano stati segnalati ma erano nelle stesse mani
    ("Vero al 90%.", "Vero al 90 percento, punto"),
    ("12+4=16", "12 più 4 uguale 16"),
    ("Costa 20 $.", "Costa 20 dollaro, punto"),
    ("anna@posta.it", "anna chiocciola posta punto it"),
])
def test_i_casi_segnalati(frase, atteso):
    assert testo_parlato.testo_per_voce(frase) == atteso


# --- l'asterisco cambia nome col contesto ------------------------------------
def test_asterisco_fra_cifre_si_legge_per():
    assert testo_parlato.testo_per_voce("2 * 5 = 10") == "2 per 5 uguale 10"
    assert testo_parlato.testo_per_voce("10*10") == "10 per 10"


def test_asterisco_fuori_da_una_moltiplicazione_resta_asterisco():
    """Il nome del TASTO, quello che dicono gia' Tutorial ed esercizio Tasti."""
    # Chiudendo la frase si prende anche la pausa, come ogni altro segno finale.
    assert testo_parlato.testo_per_voce("la nota *") == "la nota, asterisco"
    assert testo_parlato.testo_per_voce("*casa") == "asterisco casa"


# --- i due casi limite decisi da Riccardo ------------------------------------
def test_apostrofo_dentro_le_parole_resta_muto():
    """Letto, spezzerebbe la parola in due; SAPI lo gestisce gia' bene."""
    assert testo_parlato.testo_per_voce("aveva un po' di fame") == "aveva un po' di fame"
    assert testo_parlato.testo_per_voce("l'ospite è gradito") == "l'ospite è gradito"


def test_il_trattino_si_legge():
    assert testo_parlato.testo_per_voce("il treno Roma-Pisa") == "il treno Roma trattino Pisa"
    assert testo_parlato.testo_per_voce("calcola 100-10") == "calcola 100 trattino 10"


# --- cio' che non e' un segno non si tocca -----------------------------------
def test_le_accentate_restano_lettere():
    """Sono in NOMI ("a accentata") ma dentro una parola sono lettere.

    Il difetto da evitare e' "citta'" letta "citt a accentata": per questo la
    regola guarda `isalnum()` e non la sola presenza nella tabella.
    """
    assert testo_parlato.testo_per_voce("La città è bella") == "La città è bella"
    assert testo_parlato.testo_per_voce("perché sì") == "perché sì"


def test_il_simbolo_invio_sparisce():
    """Il ® non e' un carattere da digitare: era gia' cosi' e resta cosi'."""
    assert testo_parlato.testo_per_voce("ciao®") == "ciao"
    assert testo_parlato.testo_per_voce("a®b") == "a b"


def test_gli_spazi_non_si_moltiplicano():
    assert testo_parlato.testo_per_voce("  a  ,  b  ") == "a virgola b"


# --- l'invariante sul corpus vero --------------------------------------------
def test_nessun_segno_del_corpus_resta_senza_nome(frasi):
    """Dopo la normalizzazione nessuna frase contiene piu' un segno con un nome.

    E' il test che intercetta un simbolo insegnato domani: aggiungerlo a una
    lezione senza decidere come si legge non farebbe cadere niente, la clip
    direbbe semplicemente qualcosa di sbagliato o niente affatto.
    """
    # Le accentate stanno in NOMI ma sono lettere: restano, ed e' giusto. La
    # virgola sta fuori perche' nel testo parlato e' la PAUSA prima del segno
    # finale, non un segno da leggere: a tenerla onesta ci pensa il test dopo.
    nominabili = ({c for c in nomi_caratteri.NOMI if not c.isalnum()}
                  - set(testo_parlato.MUTI) - {testo_parlato.PAUSA})
    rimasti = {c for frase in frasi for c in testo_parlato.testo_per_voce(frase) if c in nominabili}
    assert rimasti == set(), f"segni non letti nelle frasi: {' '.join(sorted(rimasti))}"


def test_ogni_frase_del_corpus_resta_non_vuota(frasi):
    assert all(testo_parlato.testo_per_voce(f) for f in frasi)


# --- la pausa prima del segno che chiude la frase ----------------------------
def _chiude_con_un_segno(frase: str) -> bool:
    """Vero se l'ultimo carattere della frase e' un segno che si nomina."""
    ultimo = frase.rstrip()[-1:]
    return (bool(ultimo) and not ultimo.isalnum()
            and ultimo not in testo_parlato.MUTI
            and ultimo in nomi_caratteri.NOMI)


def test_la_pausa_sta_prima_del_segno_finale():
    """Senza, "Il gatto dorme punto" si sente come una parola della frase.

    Misurata sulla voce italiana a rate -3: la virgola vale 0,50 s di pausa, un
    punto ne varrebbe 1,33 e ricomincerebbe l'intonazione da capo.
    """
    assert testo_parlato.testo_per_voce("Il gatto dorme.") == "Il gatto dorme, punto"
    assert testo_parlato.testo_per_voce("Che bello!") == "Che bello, punto esclamativo"


def test_nessuna_pausa_se_la_frase_non_finisce_con_un_segno():
    assert testo_parlato.testo_per_voce("5>3 e 3<5") == "5 maggiore 3 e 3 minore 5"
    assert testo_parlato.testo_per_voce("anna@posta.it") == "anna chiocciola posta punto it"


def test_i_segni_interni_non_prendono_la_pausa():
    """Solo l'ULTIMO: una pausa a ogni segno spezzerebbe la frase in pezzi."""
    detto = testo_parlato.testo_per_voce("Il gatto (nero) dorme.")
    assert detto == "Il gatto parentesi aperta nero parentesi chiusa dorme, punto"


def test_la_virgola_del_testo_parlato_e_solo_la_pausa(frasi):
    """Nel corpus vero: al massimo una virgola per frase, e solo se serve.

    E' il test che tiene onesta l'eccezione dell'invariante qui sopra. Una
    virgola VERA della frase e' gia' diventata la parola "virgola", quindi
    trovarne due vorrebbe dire che un segno e' rimasto per strada.
    """
    for frase in frasi:
        detto = testo_parlato.testo_per_voce(frase)
        atteso = 1 if _chiude_con_un_segno(frase) else 0
        assert detto.count(testo_parlato.PAUSA) == atteso, f"{frase!r} -> {detto!r}"
