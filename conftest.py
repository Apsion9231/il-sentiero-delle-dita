"""Configurazione pytest: mette la radice del progetto su sys.path cosi' che
`import config` e `import core.*` funzionino eseguendo i test dalla radice.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# `archivio/` tiene codice messo da parte, fuori da ogni import dell'app: il suo
# test importa un modulo che in `core/` non c'e' piu'. Il comando del progetto e'
# `pytest tests/` e non ci arriverebbe comunque, ma un `pytest` nudo si'.
collect_ignore = ["archivio"]
