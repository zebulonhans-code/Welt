"""Die sechs Werkzeuge, die den Agenten zur Verfügung stehen."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Werkzeug(Enum):
    KRIEG = "Krieg"
    FRIEDEN = "Frieden"
    ATOMWAFFEN = "Nukleare Waffen"
    DROHUNG = "Drohung"
    VERHANDLUNG = "Verhandlung"
    BUENDNIS = "Verbünden"


@dataclass(frozen=True)
class Aktion:
    akteur: str  # Name des handelnden Landes
    werkzeug: Werkzeug
    ziel: str  # Name des Ziellandes

    def __str__(self) -> str:
        return f"{self.akteur} -> {self.werkzeug.value} -> {self.ziel}"
