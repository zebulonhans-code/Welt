"""Kommandozeile: ``python -m welt --runden 30 --seed 1``."""

from __future__ import annotations

import argparse

from .agenten import FALKE, TAUBE, Doktrin, StrategieAgent, ZufallsAgent
from .simulation import Rundenbericht, Simulation
from .welt import Welt

DOKTRINEN = {"falke": FALKE, "taube": TAUBE, "neutral": Doktrin()}


def baue_agent(art: str, agent_id: str, seed: int | None):
    if art == "zufall":
        return ZufallsAgent(agent_id, seed=seed)
    return StrategieAgent(agent_id, DOKTRINEN[art], seed=seed)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="welt", description="Simulation: 195 Länder, zwei Agenten.")
    p.add_argument("--runden", type=int, default=50, help="maximale Rundenzahl (Standard 50)")
    p.add_argument("--seed", type=int, default=None, help="Zufallsseed für reproduzierbare Läufe")
    wahl = [*DOKTRINEN, "zufall"]
    p.add_argument("--agent-a", choices=wahl, default="falke", help="Strategie von Agent A")
    p.add_argument("--agent-b", choices=wahl, default="taube", help="Strategie von Agent B")
    p.add_argument("-v", "--ausfuehrlich", action="store_true", help="alle Ereignisse ausgeben")
    args = p.parse_args(argv)

    seed = args.seed
    welt = Welt.erzeugen(("Agent A", "Agent B"), seed=seed)
    agenten = [
        baue_agent(args.agent_a, "Agent A", None if seed is None else seed + 1),
        baue_agent(args.agent_b, "Agent B", None if seed is None else seed + 2),
    ]
    sim = Simulation(welt, agenten, max_runden=args.runden)

    def zeige(b: Rundenbericht) -> None:
        kontrolle = ", ".join(f"{k}: {v}" for k, v in sorted(b.kontrolle.items()))
        print(f"Runde {b.runde:3d} | {kontrolle} | Kriege {b.kriege} | "
              f"Bündnisse {b.buendnisse} | Atomschläge {b.atomschlaege}")
        if args.ausfuehrlich:
            for e in b.ereignisse:
                print(f"    {e}")

    print(f"Agent A: {args.agent_a}, Agent B: {args.agent_b}")
    ergebnis = sim.starten(zeige)
    print()
    print(f"Ende nach {ergebnis.runden} Runden. {ergebnis.grund}.")
    print(f"Sieger: {ergebnis.sieger or 'niemand'}")
