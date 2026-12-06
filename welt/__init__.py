"""Welt: 195 Länder, zwei Agenten, sechs Werkzeuge."""

from .agenten import FALKE, TAUBE, Agent, Doktrin, StrategieAgent, ZufallsAgent
from .aktionen import Aktion, Werkzeug
from .simulation import Ergebnis, Simulation
from .welt import Welt

__all__ = [
    "Agent", "Aktion", "Doktrin", "Ergebnis", "FALKE", "Simulation",
    "StrategieAgent", "TAUBE", "Welt", "Werkzeug", "ZufallsAgent",
]
