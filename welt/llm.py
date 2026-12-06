"""Agenten, die von Sprachmodellen gesteuert werden: Claude und DeepSeek.

Ein ``LLMAgent`` fragt sein Modell einmal pro Runde nach den Entscheidungen für
alle Länder, die er leitet. Das Modell bekommt die Lage als Text und antwortet
mit JSON. Ungültige oder fehlende Entscheidungen bedeuten Abwarten. Schlägt der
Aufruf ganz fehl, übernimmt für diese Runde ein regelbasierter Ersatzagent.

Schlüssel kommen aus Umgebungsvariablen:
``ANTHROPIC_API_KEY`` (oder eine Anmeldung per ``ant auth login``) für Claude,
``DEEPSEEK_API_KEY`` für DeepSeek.
"""

from __future__ import annotations

import json
import os
from typing import Protocol

from .agenten import Agent, StrategieAgent
from .aktionen import Aktion, Werkzeug
from .welt import BUENDNIS_SCHWELLE, EROBERUNGS_SCHWELLE, Welt

WERKZEUG_NAMEN = [w.name for w in Werkzeug]

ANTWORT_SCHEMA = {
    "type": "object",
    "properties": {
        "lagebeurteilung": {"type": "string"},
        "entscheidungen": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "land": {"type": "string"},
                    "werkzeug": {"type": "string", "enum": WERKZEUG_NAMEN},
                    "ziel": {"type": "string"},
                },
                "required": ["land", "werkzeug", "ziel"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["lagebeurteilung", "entscheidungen"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = f"""Du spielst eine Strategiesimulation. Die Welt hat 195 Länder, \
aufgeteilt zwischen zwei Agenten. Du bist einer davon und leitest deine Länder.

Werkzeuge (jedes Land höchstens eine Aktion pro Runde, immer gegen ein anderes Land):
- KRIEG: nicht gegen Verbündete und nicht, wenn schon Krieg herrscht. Jede Runde \
verliert die schwächere Seite Militär (Macht plus 25 % der Macht ihrer Verbündeten, \
mit Zufall). Fällt das Militär unter {EROBERUNGS_SCHWELLE:g}, wird das Land erobert \
und wechselt zum Agenten des Siegers.
- FRIEDEN: nur gegen einen aktuellen Kriegsgegner. Das Ziel nimmt eher an, wenn es \
verliert oder diplomatisch ist.
- ATOMWAFFEN: nur Atommächte, nur gegen einen Kriegsgegner. Halbiert die Bevölkerung, \
zerstört 60 % der Wirtschaft und 70 % des Militärs des Ziels, alle Länder der Welt \
verschlechtern ihre Beziehung zum Angreifer. Eine angegriffene Atommacht schlägt \
sofort zurück. Nach 10 Atomschlägen insgesamt beginnt ein nuklearer Winter und \
beide Agenten verlieren.
- DROHUNG: ist der Drohende 1,5-mal so mächtig, gibt das Ziel oft Wirtschaftskraft ab. \
Die Beziehung leidet immer.
- VERHANDLUNG: bei Erfolg steigen Beziehung und Wirtschaft beider Seiten.
- BUENDNIS: erst ab Beziehung {BUENDNIS_SCHWELLE:g}, nicht im Krieg. Verbündete helfen im Krieg.

Ziel: Ein Agent gewinnt, wenn er zwei Drittel aller Länder kontrolliert. Am \
Rundenlimit gewinnt, wer mehr Länder hat.

Jedes Land hat einen Anführer mit eigenen Interessen (Werte 0 bis 1). Du bist \
nicht allmächtig: Entscheide so, wie es zu deiner Gesamtstrategie passt, aber \
handle nicht gegen den Charakter eines Anführers. Ein friedlicher, diplomatischer \
Anführer erklärt nicht ohne Not einen Krieg, ein Anführer mit Atombereitschaft 0,05 \
setzt fast nie Atomwaffen ein.

Antworte nur mit JSON in dieser Form:
{{"lagebeurteilung": "zwei bis drei Sätze zu deiner Strategie",
 "entscheidungen": [{{"land": "...", "werkzeug": "KRIEG|FRIEDEN|ATOMWAFFEN|DROHUNG|VERHANDLUNG|BUENDNIS", "ziel": "..."}}]}}
Länder, die abwarten sollen, lässt du einfach weg. Verwende die Ländernamen genau \
so, wie sie in der Lage stehen."""


class Modell(Protocol):
    """Ein Sprachmodell, das auf System- und Nutzertext JSON-Text zurückgibt."""

    name: str

    def frage(self, system: str, nutzer: str) -> str: ...


class LLMAgent(Agent):
    def __init__(self, agent_id: str, modell: Modell, ersatz: Agent | None = None,
                 ziele_pro_land: int = 8, protokoll=print):
        super().__init__(agent_id)
        self.modell = modell
        self.ersatz = ersatz or StrategieAgent(agent_id)
        self.ziele_pro_land = ziele_pro_land
        self.protokoll = protokoll
        self.plan: dict[str, Aktion] = {}
        self.ersatz_aktiv = False
        self.letzte_beurteilung = ""
        self._gesehen = 0  # Index in welt.ereignisse, bis zu dem wir berichtet haben

    # ------------------------------------------------------------- Runde

    def runde_beginnen(self, welt: Welt, runde: int) -> None:
        self.plan = {}
        self.ersatz_aktiv = False
        eigene = [n for n, l in welt.laender.items() if l.agent_id == self.agent_id]
        if not eigene:
            return
        nutzer = self.lage_beschreiben(welt, runde, eigene)
        self._gesehen = len(welt.ereignisse)
        try:
            antwort = self.modell.frage(SYSTEM_PROMPT, nutzer)
            self.plan, self.letzte_beurteilung = self.antwort_lesen(welt, antwort)
        except Exception as fehler:  # Netz, Schlüssel, Ablehnung, kaputtes JSON
            self.ersatz_aktiv = True
            self.protokoll(f"[{self.agent_id}] {self.modell.name} fehlgeschlagen "
                           f"({type(fehler).__name__}: {fehler}); Ersatzagent übernimmt diese Runde")
            return
        self.protokoll(f"[{self.agent_id}] {self.letzte_beurteilung}")

    def entscheide(self, welt: Welt, land_name: str) -> Aktion | None:
        if self.ersatz_aktiv:
            return self.ersatz.entscheide(welt, land_name)
        aktion = self.plan.get(land_name)
        # Die Lage kann sich seit Rundenbeginn geändert haben.
        if aktion is None or not welt.ist_erlaubt(aktion):
            return None
        return aktion

    # ---------------------------------------------------------- Prompt

    def lage_beschreiben(self, welt: Welt, runde: int, eigene: list[str]) -> str:
        kontrolle = ", ".join(f"{k}: {v}" for k, v in sorted(welt.kontrolle().items()))
        zeilen = [
            f"Runde {runde}. Du bist {self.agent_id}.",
            f"Kontrolle: {kontrolle}. Kriege: {len(welt.kriege)}, "
            f"Bündnisse: {len(welt.buendnisse)}, Atomschläge bisher: {welt.atomschlaege}.",
            "",
            "## Alle Länder (Name | Agent | Region | Macht | Atom)",
        ]
        for n, l in sorted(welt.laender.items()):
            atom = "A" if l.atomwaffen else "-"
            zeilen.append(f"{n} | {l.agent_id} | {l.region} | {l.macht:.0f} | {atom}")

        zeilen += ["", "## Deine Länder"]
        for n in sorted(eigene):
            l = welt.laender[n]
            f = l.anfuehrer
            zeilen.append(
                f"### {n} ({l.region}) Militär {l.militaer:.0f}, Wirtschaft {l.wirtschaft:.0f}, "
                f"Stabilität {l.stabilitaet:.0f}, Atomwaffen {'ja' if l.atomwaffen else 'nein'}"
            )
            zeilen.append(
                f"Anführer: Aggression {f.aggression:.2f}, Diplomatie {f.diplomatie:.2f}, "
                f"Risiko {f.risiko:.2f}, Atombereitschaft {f.atom_bereitschaft:.2f}, "
                f"Ehrgeiz {f.ehrgeiz:.2f}, Wohlstand {f.wohlstand:.2f}"
            )
            if welt.gegner(n):
                zeilen.append(f"Im Krieg mit: {', '.join(welt.gegner(n))}")
            if welt.verbuendete(n):
                zeilen.append(f"Verbündet mit: {', '.join(welt.verbuendete(n))}")
            ziele = ", ".join(
                f"{z} ({welt.beziehung(n, z):+.0f})" for z in self._wichtige_ziele(welt, n)
            )
            zeilen.append(f"Wichtige Ziele (Beziehung): {ziele}")

        neu = [e for e in welt.ereignisse[self._gesehen:]
               if any(n in e for n in eigene)][-60:]
        if neu:
            zeilen += ["", "## Ereignisse der letzten Runde, die dich betreffen"]
            zeilen += [f"- {e}" for e in neu]
        return "\n".join(zeilen)

    def _wichtige_ziele(self, welt: Welt, name: str) -> list[str]:
        """Kriegsgegner, die feindlichsten und die freundlichsten möglichen Ziele."""
        kandidaten = [z for z in welt.nachbarn(name) if z not in welt.gegner(name)]
        nach_beziehung = sorted(kandidaten, key=lambda z: welt.beziehung(name, z))
        haelfte = self.ziele_pro_land // 2
        auswahl = welt.gegner(name) + nach_beziehung[:haelfte] + nach_beziehung[-haelfte:]
        return list(dict.fromkeys(auswahl))

    # ---------------------------------------------------------- Antwort

    def antwort_lesen(self, welt: Welt, text: str) -> tuple[dict[str, Aktion], str]:
        daten = json.loads(_json_ausschneiden(text))
        plan: dict[str, Aktion] = {}
        for e in daten.get("entscheidungen", []):
            land, ziel = e.get("land"), e.get("ziel")
            werkzeug = Werkzeug.__members__.get(str(e.get("werkzeug", "")).upper())
            if werkzeug is None or land not in welt.laender or ziel not in welt.laender:
                continue
            if welt.laender[land].agent_id != self.agent_id or land in plan:
                continue  # nur eigene Länder, eine Aktion pro Land
            plan[land] = Aktion(land, werkzeug, ziel)
        return plan, str(daten.get("lagebeurteilung", "")).strip()


def _json_ausschneiden(text: str) -> str:
    """Schneidet das JSON-Objekt aus, falls das Modell Text oder ```-Blöcke drumherum schreibt."""
    start, ende = text.find("{"), text.rfind("}")
    if start == -1 or ende == -1:
        raise ValueError("keine JSON-Antwort")
    return text[start:ende + 1]


# ---------------------------------------------------------------- Modelle


class ClaudeModell:
    """Claude über die Anthropic Messages API, mit strukturierter JSON-Ausgabe."""

    def __init__(self, model: str = "claude-opus-5-5", effort: str = "medium",
                 max_tokens: int = 32000):
        import anthropic  # erst hier, damit die Simulation ohne das Paket läuft

        self.client = anthropic.Anthropic()
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self.name = f"Claude ({model})"

    def frage(self, system: str, nutzer: str) -> str:
        with self.client.beta.messages.stream(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=[{"role": "user", "content": nutzer}],
            output_config={
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": ANTWORT_SCHEMA},
            },
            # Lehnt das Modell ab, übernimmt serverseitig ein passendes Ersatzmodell.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        ) as stream:
            antwort = stream.get_final_message()
        if antwort.stop_reason == "refusal":
            raise RuntimeError("Claude hat die Anfrage abgelehnt")
        if antwort.stop_reason == "max_tokens":
            raise RuntimeError("Antwort wurde bei max_tokens abgeschnitten")
        return next(b.text for b in antwort.content if b.type == "text")


class DeepSeekModell:
    """DeepSeek über seine OpenAI-kompatible API, mit JSON-Ausgabe."""

    BASE_URL = "https://api.deepseek.com"

    def __init__(self, model: str = "deepseek-v4-pro", max_tokens: int = 32000):
        from openai import OpenAI  # DeepSeek dokumentiert das OpenAI-SDK als Client

        schluessel = os.environ.get("DEEPSEEK_API_KEY")
        if not schluessel:
            raise RuntimeError("DEEPSEEK_API_KEY ist nicht gesetzt")
        self.client = OpenAI(api_key=schluessel, base_url=self.BASE_URL)
        self.model = model
        self.max_tokens = max_tokens
        self.name = f"DeepSeek ({model})"

    def frage(self, system: str, nutzer: str) -> str:
        antwort = self.client.chat.completions.create(
            model=self.model,
            max_tokens=self.max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": nutzer},
            ],
            response_format={"type": "json_object"},
        )
        wahl = antwort.choices[0]
        if wahl.finish_reason == "length":
            raise RuntimeError("Antwort wurde bei max_tokens abgeschnitten")
        return wahl.message.content or ""
