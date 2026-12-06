"""Der Weltzustand und die Regeln, nach denen die sechs Werkzeuge wirken."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from .aktionen import Aktion, Werkzeug
from .countries import ATOMMAECHTE, GROSSMAECHTE, LAENDER
from .models import Anfuehrer, Land

Paar = frozenset[str]

#: Ab dieser Beziehung (-100 bis 100) ist ein Bündnis möglich.
BUENDNIS_SCHWELLE = 40.0
#: Fällt das Militär eines Landes im Krieg darunter, wird es erobert.
EROBERUNGS_SCHWELLE = 5.0


def paar(a: str, b: str) -> Paar:
    return frozenset((a, b))


@dataclass
class Welt:
    laender: dict[str, Land]
    rng: random.Random
    beziehungen: dict[Paar, float] = field(default_factory=dict)
    buendnisse: set[Paar] = field(default_factory=set)
    kriege: set[Paar] = field(default_factory=set)
    atomschlaege: int = 0
    ereignisse: list[str] = field(default_factory=list)

    # ------------------------------------------------------------------ Aufbau

    @classmethod
    def erzeugen(cls, agent_ids: tuple[str, str], seed: int | None = None) -> "Welt":
        """Erzeugt 195 Länder und teilt sie zufällig zwischen zwei Agenten auf."""
        rng = random.Random(seed)
        namen = [name for name, _ in LAENDER]
        mischung = namen[:]
        rng.shuffle(mischung)
        haelfte = len(mischung) // 2
        zuordnung = {n: agent_ids[0] for n in mischung[:haelfte]}
        zuordnung.update({n: agent_ids[1] for n in mischung[haelfte:]})

        laender: dict[str, Land] = {}
        for name, region in LAENDER:
            gross = name in GROSSMAECHTE
            laender[name] = Land(
                name=name,
                region=region,
                agent_id=zuordnung[name],
                anfuehrer=Anfuehrer.zufaellig(name, rng),
                militaer=rng.uniform(50, 95) if gross else rng.uniform(5, 50),
                wirtschaft=rng.uniform(50, 95) if gross else rng.uniform(5, 60),
                bevoelkerung=rng.uniform(30, 300) if gross else rng.uniform(0.01, 60),
                stabilitaet=rng.uniform(40, 90),
                atomwaffen=name in ATOMMAECHTE,
            )
        welt = cls(laender=laender, rng=rng)
        for i, a in enumerate(namen):
            for b in namen[i + 1:]:
                welt.beziehungen[paar(a, b)] = rng.uniform(-30, 30)
        return welt

    # ---------------------------------------------------------------- Abfragen

    def beziehung(self, a: str, b: str) -> float:
        return self.beziehungen[paar(a, b)]

    def aendere_beziehung(self, a: str, b: str, delta: float) -> None:
        k = paar(a, b)
        self.beziehungen[k] = max(-100.0, min(100.0, self.beziehungen[k] + delta))

    def im_krieg(self, a: str, b: str) -> bool:
        return paar(a, b) in self.kriege

    def verbuendet(self, a: str, b: str) -> bool:
        return paar(a, b) in self.buendnisse

    def verbuendete(self, name: str) -> list[str]:
        return sorted(next(iter(p - {name})) for p in self.buendnisse if name in p)

    def gegner(self, name: str) -> list[str]:
        return sorted(next(iter(p - {name})) for p in self.kriege if name in p)

    def nachbarn(self, name: str) -> list[str]:
        """Mögliche Ziele: alle Länder derselben Region, Großmächte und Kriegsgegner."""
        region = self.laender[name].region
        ziele = {n for n, l in self.laender.items() if l.region == region}
        ziele |= GROSSMAECHTE
        ziele |= set(self.gegner(name))
        ziele.discard(name)
        return sorted(ziele)

    def kontrolle(self) -> dict[str, int]:
        """Anzahl Länder pro Agent."""
        zaehlung: dict[str, int] = {}
        for land in self.laender.values():
            zaehlung[land.agent_id] = zaehlung.get(land.agent_id, 0) + 1
        return zaehlung

    def ist_erlaubt(self, aktion: Aktion) -> bool:
        a, z, w = aktion.akteur, aktion.ziel, aktion.werkzeug
        if a == z or a not in self.laender or z not in self.laender:
            return False
        if w is Werkzeug.KRIEG:
            return not self.im_krieg(a, z) and not self.verbuendet(a, z)
        if w is Werkzeug.FRIEDEN:
            return self.im_krieg(a, z)
        if w is Werkzeug.ATOMWAFFEN:
            return self.laender[a].atomwaffen and self.im_krieg(a, z)
        if w is Werkzeug.BUENDNIS:
            return (
                not self.verbuendet(a, z)
                and not self.im_krieg(a, z)
                and self.beziehung(a, z) >= BUENDNIS_SCHWELLE
            )
        return True  # Drohung und Verhandlung sind immer möglich

    # ----------------------------------------------------------------- Regeln

    def ausfuehren(self, aktion: Aktion) -> str:
        """Wendet eine Aktion an und gibt eine Beschreibung des Ergebnisses zurück."""
        if not self.ist_erlaubt(aktion):
            meldung = f"{aktion}: nicht erlaubt, nichts passiert"
        else:
            handler = {
                Werkzeug.KRIEG: self._krieg,
                Werkzeug.FRIEDEN: self._frieden,
                Werkzeug.ATOMWAFFEN: self._atomschlag,
                Werkzeug.DROHUNG: self._drohung,
                Werkzeug.VERHANDLUNG: self._verhandlung,
                Werkzeug.BUENDNIS: self._buendnis,
            }[aktion.werkzeug]
            meldung = handler(self.laender[aktion.akteur], self.laender[aktion.ziel])
        self.ereignisse.append(meldung)
        return meldung

    def _krieg(self, a: Land, z: Land) -> str:
        self.kriege.add(paar(a.name, z.name))
        self.aendere_beziehung(a.name, z.name, -40)
        for verbuendeter in self.verbuendete(z.name):
            self.aendere_beziehung(a.name, verbuendeter, -15)
        return f"{a.name} erklärt {z.name} den Krieg"

    def _frieden(self, a: Land, z: Land) -> str:
        # Das Ziel nimmt eher an, wenn es verliert oder diplomatisch ist.
        lage = z.macht / max(a.macht + z.macht, 1)
        chance = 0.3 + 0.4 * z.anfuehrer.diplomatie + 0.3 * (1 - lage)
        if self.rng.random() < chance:
            self.kriege.discard(paar(a.name, z.name))
            self.aendere_beziehung(a.name, z.name, 15)
            return f"{a.name} und {z.name} schließen Frieden"
        return f"{z.name} lehnt das Friedensangebot von {a.name} ab"

    def _atomschlag(self, a: Land, z: Land, vergeltung: bool = False) -> str:
        self.atomschlaege += 1
        z.bevoelkerung *= 0.5
        z.wirtschaft *= 0.4
        z.militaer *= 0.3
        z.stabilitaet = max(0.0, z.stabilitaet - 40)
        for anderes in self.laender:
            if anderes != a.name:
                self.aendere_beziehung(a.name, anderes, -25)
        for land in self.laender.values():
            land.stabilitaet = max(0.0, land.stabilitaet - 2)  # weltweiter Schock
        art = "Vergeltungsschlag" if vergeltung else "Atomschlag"
        meldung = f"{art}: {a.name} setzt Atomwaffen gegen {z.name} ein"
        if vergeltung:
            return meldung
        if z.atomwaffen:
            meldung += "; " + self._atomschlag(z, a, vergeltung=True)
        erobert = self._pruefe_eroberung(a, z)
        if erobert:
            meldung += "; " + erobert
        return meldung

    def _drohung(self, a: Land, z: Land) -> str:
        self.aendere_beziehung(a.name, z.name, -15)
        ueberlegen = a.macht > 1.5 * z.macht
        if ueberlegen and self.rng.random() > z.anfuehrer.risiko:
            abgabe = z.wirtschaft * 0.05
            z.wirtschaft -= abgabe
            a.wirtschaft = min(100.0, a.wirtschaft + abgabe)
            return f"{z.name} gibt der Drohung von {a.name} nach"
        return f"{z.name} ignoriert die Drohung von {a.name}"

    def _verhandlung(self, a: Land, z: Land) -> str:
        chance = 0.2 + 0.3 * a.anfuehrer.diplomatie + 0.3 * z.anfuehrer.diplomatie
        chance += self.beziehung(a.name, z.name) / 400
        if self.rng.random() < chance:
            self.aendere_beziehung(a.name, z.name, 15)
            a.wirtschaft = min(100.0, a.wirtschaft * 1.02)
            z.wirtschaft = min(100.0, z.wirtschaft * 1.02)
            return f"{a.name} und {z.name} einigen sich in Verhandlungen"
        self.aendere_beziehung(a.name, z.name, -3)
        return f"Verhandlungen zwischen {a.name} und {z.name} scheitern"

    def _buendnis(self, a: Land, z: Land) -> str:
        if self.rng.random() < 0.3 + 0.7 * z.anfuehrer.diplomatie:
            self.buendnisse.add(paar(a.name, z.name))
            self.aendere_beziehung(a.name, z.name, 10)
            return f"{a.name} und {z.name} verbünden sich"
        return f"{z.name} lehnt ein Bündnis mit {a.name} ab"

    # --------------------------------------------------------- Rundenende

    def kriege_austragen(self) -> list[str]:
        """Jeder laufende Krieg wird einmal pro Runde ausgefochten."""
        meldungen = []
        for k in sorted(self.kriege, key=sorted):
            if k not in self.kriege:  # durch Eroberung schon beendet
                continue
            a, b = (self.laender[n] for n in sorted(k))
            staerke_a = self._kampfkraft(a, b) * self.rng.uniform(0.7, 1.3)
            staerke_b = self._kampfkraft(b, a) * self.rng.uniform(0.7, 1.3)
            sieger, verlierer = (a, b) if staerke_a >= staerke_b else (b, a)
            verlierer.militaer *= self.rng.uniform(0.75, 0.9)
            sieger.militaer *= self.rng.uniform(0.92, 0.98)
            for land in (a, b):
                land.wirtschaft *= 0.97
                land.stabilitaet = max(0.0, land.stabilitaet - 3)
            meldung = f"Krieg {a.name} gegen {b.name}: {sieger.name} gewinnt die Runde"
            erobert = self._pruefe_eroberung(sieger, verlierer)
            if erobert:
                meldung += "; " + erobert
            meldungen.append(meldung)
        self.ereignisse.extend(meldungen)
        return meldungen

    def _kampfkraft(self, land: Land, gegner: Land) -> float:
        hilfe = sum(
            self.laender[v].macht * 0.25
            for v in self.verbuendete(land.name)
            if v != gegner.name
        )
        return land.macht + hilfe

    def _pruefe_eroberung(self, sieger: Land, verlierer: Land) -> str | None:
        if verlierer.militaer >= EROBERUNGS_SCHWELLE:
            return None
        # Alle Kriege und Bündnisse des Verlierers enden.
        self.kriege = {k for k in self.kriege if verlierer.name not in k}
        self.buendnisse = {k for k in self.buendnisse if verlierer.name not in k}
        wechsel = verlierer.agent_id != sieger.agent_id
        verlierer.agent_id = sieger.agent_id
        verlierer.erobert_von = sieger.name
        verlierer.militaer = 10.0
        verlierer.stabilitaet = 20.0
        verlierer.anfuehrer = Anfuehrer.zufaellig(verlierer.name, self.rng)
        verlierer.anfuehrer.name = f"Statthalter von {sieger.name} in {verlierer.name}"
        self.beziehungen[paar(sieger.name, verlierer.name)] = 50.0
        text = f"{sieger.name} erobert {verlierer.name}"
        if wechsel:
            text += f" (jetzt unter {sieger.agent_id})"
        return text

    def rundenende(self) -> None:
        """Friedliche Länder wachsen, Länder im Krieg erholen sich nicht."""
        for land in self.laender.values():
            if not self.gegner(land.name):
                land.wirtschaft = min(100.0, land.wirtschaft * 1.015)
                land.militaer = min(100.0, land.militaer + land.wirtschaft * 0.02)
                land.stabilitaet = min(100.0, land.stabilitaet + 1)
