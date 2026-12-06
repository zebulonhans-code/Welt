"""Datenmodell: Anführer mit eigenen Interessen und Länder."""

from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass
class Anfuehrer:
    """Die Persönlichkeit eines Staatsoberhaupts. Alle Werte liegen zwischen 0 und 1.

    Der Agent, der ein Land steuert, entscheidet nicht allein: Er gewichtet
    seine Optionen mit den Interessen des jeweiligen Anführers.
    """

    name: str
    aggression: float  # Neigung zu Drohung und Krieg
    diplomatie: float  # Neigung zu Verhandlung, Bündnis und Frieden
    risiko: float  # Bereitschaft, gegen Stärkere zu handeln
    atom_bereitschaft: float  # Bereitschaft, Atomwaffen einzusetzen
    ehrgeiz: float  # Wunsch nach Macht und Gebietsgewinn
    wohlstand: float  # Gewicht auf wirtschaftliches Wachstum

    @classmethod
    def zufaellig(cls, land: str, rng: random.Random) -> "Anfuehrer":
        return cls(
            name=f"Anführer von {land}",
            aggression=rng.random(),
            diplomatie=rng.random(),
            risiko=rng.random(),
            atom_bereitschaft=rng.random() ** 2,  # die meisten zögern
            ehrgeiz=rng.random(),
            wohlstand=rng.random(),
        )


@dataclass
class Land:
    name: str
    region: str
    agent_id: str
    anfuehrer: Anfuehrer
    militaer: float  # 0 bis 100
    wirtschaft: float  # 0 bis 100
    bevoelkerung: float  # in Millionen
    stabilitaet: float = 70.0  # 0 bis 100
    atomwaffen: bool = False
    erobert_von: str | None = None  # Name des Landes, das es zuletzt erobert hat
    historie: list[str] = field(default_factory=list)

    @property
    def macht(self) -> float:
        """Militärische Schlagkraft, gestützt durch die Wirtschaft."""
        return self.militaer * (1 + self.wirtschaft / 200)
