"""Die zwei Agenten, die die Länder leiten.

Ein Agent trifft für jedes seiner Länder pro Runde höchstens eine Entscheidung.
Er verfolgt eine eigene Doktrin, berücksichtigt aber die Interessen des
jeweiligen Anführers. So handeln Länder desselben Agenten nicht im Gleichschritt.

Eigene Agenten (zum Beispiel ein LLM-Agent) erben von ``Agent`` und
implementieren ``entscheide``.
"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from dataclasses import dataclass

from .aktionen import Aktion, Werkzeug
from .welt import BUENDNIS_SCHWELLE, Welt


class Agent(ABC):
    def __init__(self, agent_id: str):
        self.agent_id = agent_id

    def runde_beginnen(self, welt: Welt, runde: int) -> None:
        """Wird zu Beginn jeder Runde aufgerufen. LLM-Agenten planen hier die ganze Runde."""

    @abstractmethod
    def entscheide(self, welt: Welt, land_name: str) -> Aktion | None:
        """Gibt die Aktion des Landes für diese Runde zurück, oder None für Abwarten."""


class ZufallsAgent(Agent):
    """Wählt eine zufällige erlaubte Aktion. Nützlich als Vergleich und für Tests."""

    def __init__(self, agent_id: str, seed: int | None = None):
        super().__init__(agent_id)
        self.rng = random.Random(seed)

    def entscheide(self, welt: Welt, land_name: str) -> Aktion | None:
        if self.rng.random() < 0.5:
            return None
        ziel = self.rng.choice(welt.nachbarn(land_name))
        moeglich = [
            Aktion(land_name, w, ziel)
            for w in Werkzeug
            if welt.ist_erlaubt(Aktion(land_name, w, ziel))
        ]
        return self.rng.choice(moeglich) if moeglich else None


@dataclass
class Doktrin:
    """Die übergeordnete Linie eines Agenten. Werte zwischen 0 und 1."""

    expansion: float = 0.5  # Wunsch, Länder des anderen Agenten zu erobern
    zusammenhalt: float = 0.5  # Hemmung, eigene Länder anzugreifen
    atom_zurueckhaltung: float = 0.7  # dämpft den Einsatz von Atomwaffen


FALKE = Doktrin(expansion=0.8, zusammenhalt=0.6, atom_zurueckhaltung=0.4)
TAUBE = Doktrin(expansion=0.3, zusammenhalt=0.8, atom_zurueckhaltung=0.9)


class StrategieAgent(Agent):
    """Bewertet jede erlaubte Aktion und wählt die beste.

    Die Bewertung verbindet drei Dinge: die Lage (Machtverhältnis, Beziehung,
    laufende Kriege), die Interessen des Anführers und die Doktrin des Agenten.
    """

    ABWARTEN = 0.15

    def __init__(self, agent_id: str, doktrin: Doktrin | None = None, seed: int | None = None):
        super().__init__(agent_id)
        self.doktrin = doktrin or Doktrin()
        self.rng = random.Random(seed)

    def entscheide(self, welt: Welt, land_name: str) -> Aktion | None:
        beste, beste_wertung = None, self.ABWARTEN
        for ziel in welt.nachbarn(land_name):
            for werkzeug in Werkzeug:
                aktion = Aktion(land_name, werkzeug, ziel)
                if not welt.ist_erlaubt(aktion):
                    continue
                wertung = self.bewerte(welt, aktion) + self.rng.uniform(0, 0.1)
                if wertung > beste_wertung:
                    beste, beste_wertung = aktion, wertung
        return beste

    def bewerte(self, welt: Welt, aktion: Aktion) -> float:
        land = welt.laender[aktion.akteur]
        ziel = welt.laender[aktion.ziel]
        f = land.anfuehrer
        d = self.doktrin
        verhaeltnis = land.macht / max(ziel.macht, 1.0)
        beziehung = welt.beziehung(land.name, ziel.name) / 100  # -1 bis 1
        fremd = ziel.agent_id != self.agent_id
        # Bonus gegen Länder des anderen Agenten, Malus gegen eigene.
        lager = d.expansion if fremd else -d.zusammenhalt
        w = aktion.werkzeug

        if w is Werkzeug.KRIEG:
            if verhaeltnis < 1.2 and f.risiko < 0.8:
                return 0.0
            schutz = sum(welt.laender[v].macht for v in welt.verbuendete(ziel.name))
            abschreckung = 0.5 if ziel.atomwaffen else 0.0
            return (
                0.5 * f.aggression * f.ehrgeiz
                + 0.2 * min(verhaeltnis - 1, 2)
                + 0.3 * lager
                - 0.3 * beziehung
                - 0.003 * schutz
                - abschreckung
                - 0.3 * len(welt.gegner(land.name))
                - 0.3  # Krieg ist teuer
            )
        if w is Werkzeug.ATOMWAFFEN:
            verzweiflung = max(0.0, 1 - verhaeltnis)
            return (
                2 * f.atom_bereitschaft * (0.3 + 1.5 * verzweiflung) * (1 - d.atom_zurueckhaltung)
                + 0.2 * f.risiko
                - 0.2
            )
        if w is Werkzeug.FRIEDEN:
            return (
                0.4 * f.diplomatie
                + 0.4 * max(0.0, 1 - verhaeltnis)
                + 0.2 * f.wohlstand
                + 0.01 * (100 - land.stabilitaet)
                - 0.2 * lager
            )
        if w is Werkzeug.DROHUNG:
            return (
                0.4 * f.aggression
                + 0.2 * min(verhaeltnis - 1, 1)
                + 0.2 * lager
                - 0.3 * beziehung
                - 0.3
            )
        if w is Werkzeug.VERHANDLUNG:
            return (
                0.3 * f.diplomatie
                + 0.3 * f.wohlstand
                - 0.2 * abs(beziehung)
                - 0.1 * lager
            )
        if w is Werkzeug.BUENDNIS:
            return (
                0.4 * f.diplomatie
                + 0.2 * (welt.beziehung(land.name, ziel.name) - BUENDNIS_SCHWELLE) / 60
                + 0.1 * min(ziel.macht / 50, 1)
                + 0.2 * (0 if fremd else 1)
                - 0.05 * len(welt.verbuendete(land.name))
            )
        return 0.0
