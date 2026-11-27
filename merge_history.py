"""Local JSONL history for the read-only Merge Tactics panel."""

from datetime import datetime
import json
from time import time_ns


class MergeHistory:
    def __init__(self, path):
        self.path = path
        self.session = None
        self.last_seen = 0.0
        self.last_entry = 0.0
        self.last_state = None

    def write(self, **entry):
        row = {
            "horario": datetime.now().astimezone().isoformat(timespec="milliseconds"),
            "partida": self.session,
            **entry,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as output:
            output.write(json.dumps(row, ensure_ascii=False) + "\n")

    def observe(self, state, tip, now, *, capture_ms=None, age_ms=None):
        if state is None and self.session is None:
            return
        if state is None and now - self.last_seen >= 12:
            self.finish("sem fase reconhecida por 12 s")
            return
        if self.session is None:
            self.session = str(time_ns())
            self.last_entry = now - 3
            self.write(evento="inicio_observado")
        if state is not None:
            self.last_seen = now
        phase, offers, budget, choice = state or ("sem leitura", (), None, None)
        observation = phase, offers, budget, choice, tip
        if self.last_state == observation and now - self.last_entry < 3:
            return
        self.write(
            evento="quadro", fase=phase,
            ofertas=[{"tropa": card, "custo": cost, "fusao": merge}
                     for card, cost, merge in offers],
            elixir=budget, escolha=choice[0] if choice else None, dica=tip,
            captura_ms=capture_ms, idade_ms=age_ms,
        )
        self.last_state = observation
        self.last_entry = now

    def finish(self, reason):
        if self.session is not None:
            self.write(evento="fim_observado", motivo=reason)
            self.session = None
            self.last_state = None
