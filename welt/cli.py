"""Kommandozeile: ``python -m welt --runden 30 --seed 1``."""

from __future__ import annotations

import argparse

from .agenten import FALKE, TAUBE, Doktrin, StrategieAgent, ZufallsAgent
from .simulation import Rundenbericht, Simulation
from .welt import Welt

DOKTRINEN = {"falke": FALKE, "taube": TAUBE, "neutral": Doktrin()}


LLMS = {"claude": "Claude", "deepseek": "DeepSeek"}


def baue_agent(art: str, agent_id: str, seed: int | None, args: argparse.Namespace):
    if art == "zufall":
        return ZufallsAgent(agent_id, seed=seed)
    if art in LLMS:
        from .llm import ClaudeModell, DeepSeekModell, LLMAgent

        if art == "claude":
            modell = ClaudeModell(model=args.claude_modell, effort=args.claude_effort)
        else:
            modell = DeepSeekModell(model=args.deepseek_modell)
        return LLMAgent(agent_id, modell, ersatz=StrategieAgent(agent_id, seed=seed))
    return StrategieAgent(agent_id, DOKTRINEN[art], seed=seed)


def agent_name(art: str, buchstabe: str, andere: str) -> str:
    """Claude und DeepSeek heißen wie ihr Modell, sonst "Agent A" / "Agent B"."""
    if art in LLMS and art != andere:
        return LLMS[art]
    return f"Agent {buchstabe}"


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="welt", description="Simulation: 195 Länder, zwei Agenten.")
    p.add_argument("--runden", type=int, default=50, help="maximale Rundenzahl (Standard 50)")
    p.add_argument("--seed", type=int, default=None, help="Zufallsseed für reproduzierbare Läufe")
    wahl = [*LLMS, *DOKTRINEN, "zufall"]
    p.add_argument("--agent-a", choices=wahl, default="claude", help="Agent A (Standard: claude)")
    p.add_argument("--agent-b", choices=wahl, default="deepseek", help="Agent B (Standard: deepseek)")
    p.add_argument("--claude-modell", default="claude-opus-5-5")
    p.add_argument("--claude-effort", default="medium",
                   choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--deepseek-modell", default="deepseek-v4-pro",
                   help="deepseek-v4-pro oder deepseek-flash")
    p.add_argument("-v", "--ausfuehrlich", action="store_true", help="alle Ereignisse ausgeben")
    args = p.parse_args(argv)

    seed = args.seed
    id_a = agent_name(args.agent_a, "A", args.agent_b)
    id_b = agent_name(args.agent_b, "B", args.agent_a)
    welt = Welt.erzeugen((id_a, id_b), seed=seed)
    try:
        agenten = [
            baue_agent(args.agent_a, id_a, None if seed is None else seed + 1, args),
            baue_agent(args.agent_b, id_b, None if seed is None else seed + 2, args),
        ]
    except (ImportError, RuntimeError) as fehler:
        p.exit(1, f"Fehler: {fehler}\n"
                  "Für Claude und DeepSeek: pip install -e '.[llm]', dann ANTHROPIC_API_KEY "
                  "und DEEPSEEK_API_KEY setzen.\n"
                  "Ohne Sprachmodelle: --agent-a falke --agent-b taube\n")
    sim = Simulation(welt, agenten, max_runden=args.runden)

    def zeige(b: Rundenbericht) -> None:
        kontrolle = ", ".join(f"{k}: {v}" for k, v in sorted(b.kontrolle.items()))
        print(f"Runde {b.runde:3d} | {kontrolle} | Kriege {b.kriege} | "
              f"Bündnisse {b.buendnisse} | Atomschläge {b.atomschlaege}")
        if args.ausfuehrlich:
            for e in b.ereignisse:
                print(f"    {e}")

    print(f"{id_a}: {args.agent_a}, {id_b}: {args.agent_b}")
    ergebnis = sim.starten(zeige)
    print()
    print(f"Ende nach {ergebnis.runden} Runden. {ergebnis.grund}.")
    print(f"Sieger: {ergebnis.sieger or 'niemand'}")
