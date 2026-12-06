"""Die Rundenschleife."""

from __future__ import annotations

from dataclasses import dataclass, field

from .agenten import Agent
from .welt import Welt

#: Ab so vielen Atomschlägen bricht ein nuklearer Winter herein, und alle verlieren.
NUKLEARER_WINTER = 10


@dataclass
class Rundenbericht:
    runde: int
    ereignisse: list[str]
    kontrolle: dict[str, int]
    kriege: int
    buendnisse: int
    atomschlaege: int


@dataclass
class Ergebnis:
    runden: int
    sieger: str | None  # agent_id, oder None bei Unentschieden / nuklearem Winter
    grund: str
    berichte: list[Rundenbericht] = field(default_factory=list)


class Simulation:
    def __init__(self, welt: Welt, agenten: list[Agent], max_runden: int = 50,
                 sieg_anteil: float = 2 / 3):
        if len(agenten) != 2:
            raise ValueError("Die Welt wird von genau zwei Agenten geleitet")
        self.welt = welt
        self.agenten = {a.agent_id: a for a in agenten}
        self.max_runden = max_runden
        self.sieg_anteil = sieg_anteil
        self.runde = 0
        self.berichte: list[Rundenbericht] = []

    def runde_spielen(self) -> Rundenbericht:
        self.runde += 1
        welt = self.welt
        start = len(welt.ereignisse)
        for agent in self.agenten.values():
            agent.runde_beginnen(welt, self.runde)
        reihenfolge = sorted(welt.laender)
        welt.rng.shuffle(reihenfolge)
        for name in reihenfolge:
            agent = self.agenten[welt.laender[name].agent_id]
            aktion = agent.entscheide(welt, name)
            if aktion is not None:
                welt.ausfuehren(aktion)
        welt.kriege_austragen()
        welt.rundenende()
        bericht = Rundenbericht(
            runde=self.runde,
            ereignisse=welt.ereignisse[start:],
            kontrolle=welt.kontrolle(),
            kriege=len(welt.kriege),
            buendnisse=len(welt.buendnisse),
            atomschlaege=welt.atomschlaege,
        )
        self.berichte.append(bericht)
        return bericht

    def pruefe_ende(self) -> Ergebnis | None:
        if self.welt.atomschlaege >= NUKLEARER_WINTER:
            return Ergebnis(self.runde, None, "Nuklearer Winter: alle verlieren", self.berichte)
        gesamt = len(self.welt.laender)
        for agent_id, anzahl in self.welt.kontrolle().items():
            if anzahl >= self.sieg_anteil * gesamt:
                return Ergebnis(self.runde, agent_id,
                                f"{agent_id} kontrolliert {anzahl} von {gesamt} Ländern",
                                self.berichte)
        if self.runde >= self.max_runden:
            kontrolle = self.welt.kontrolle()
            a, b = sorted(self.agenten)
            ka, kb = kontrolle.get(a, 0), kontrolle.get(b, 0)
            if ka == kb:
                return Ergebnis(self.runde, None, "Rundenlimit erreicht: Gleichstand", self.berichte)
            sieger = a if ka > kb else b
            return Ergebnis(self.runde, sieger,
                            f"Rundenlimit erreicht: {sieger} führt mit {max(ka, kb)} Ländern",
                            self.berichte)
        return None

    def starten(self, beobachter=None) -> Ergebnis:
        """Spielt Runden, bis ein Ende erreicht ist. ``beobachter`` erhält jeden Bericht."""
        while True:
            bericht = self.runde_spielen()
            if beobachter:
                beobachter(bericht)
            ergebnis = self.pruefe_ende()
            if ergebnis:
                return ergebnis
