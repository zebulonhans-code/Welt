import json

from welt import Simulation, StrategieAgent, Welt
from welt.aktionen import Werkzeug
from welt.llm import LLMAgent

IDS = ("Claude", "DeepSeek")


class FakeModell:
    """Antwortet mit einer vorgegebenen Funktion statt einer echten API."""

    name = "Fake"

    def __init__(self, antwort):
        self.antwort = antwort
        self.anfragen = []

    def frage(self, system, nutzer):
        self.anfragen.append(nutzer)
        return self.antwort(nutzer)


def eigene(welt, agent_id):
    return sorted(n for n, l in welt.laender.items() if l.agent_id == agent_id)


def test_plan_wird_gelesen_und_gefiltert():
    welt = Welt.erzeugen(IDS, seed=1)
    mein, fremd = eigene(welt, "Claude"), eigene(welt, "DeepSeek")
    antwort = json.dumps({
        "lagebeurteilung": "Erst verhandeln.",
        "entscheidungen": [
            {"land": mein[0], "werkzeug": "VERHANDLUNG", "ziel": fremd[0]},
            {"land": mein[0], "werkzeug": "KRIEG", "ziel": fremd[1]},  # doppelt
            {"land": fremd[2], "werkzeug": "KRIEG", "ziel": mein[1]},  # nicht meins
            {"land": mein[1], "werkzeug": "ZAUBERN", "ziel": fremd[0]},  # gibt es nicht
            {"land": mein[2], "werkzeug": "drohung", "ziel": "Atlantis"},  # Ziel unbekannt
        ],
    })
    agent = LLMAgent("Claude", FakeModell(lambda _: "```json\n" + antwort + "\n```"),
                     protokoll=lambda _: None)
    agent.runde_beginnen(welt, 1)
    assert agent.letzte_beurteilung == "Erst verhandeln."
    assert list(agent.plan) == [mein[0]]
    assert agent.plan[mein[0]].werkzeug is Werkzeug.VERHANDLUNG
    assert agent.entscheide(welt, mein[1]) is None


def test_unerlaubte_aktion_wird_zu_abwarten():
    welt = Welt.erzeugen(IDS, seed=1)
    mein, fremd = eigene(welt, "Claude"), eigene(welt, "DeepSeek")
    antwort = json.dumps({"lagebeurteilung": "", "entscheidungen": [
        {"land": mein[0], "werkzeug": "FRIEDEN", "ziel": fremd[0]},  # kein Krieg
    ]})
    agent = LLMAgent("Claude", FakeModell(lambda _: antwort), protokoll=lambda _: None)
    agent.runde_beginnen(welt, 1)
    assert agent.entscheide(welt, mein[0]) is None


def test_ersatzagent_bei_fehler():
    welt = Welt.erzeugen(IDS, seed=1)
    meldungen = []

    def kaputt(_):
        raise ConnectionError("kein Netz")

    agent = LLMAgent("Claude", FakeModell(kaputt), ersatz=StrategieAgent("Claude", seed=1),
                     protokoll=meldungen.append)
    agent.runde_beginnen(welt, 1)
    assert agent.ersatz_aktiv
    assert "Ersatzagent" in meldungen[0]
    for name in eigene(welt, "Claude")[:20]:
        aktion = agent.entscheide(welt, name)
        assert aktion is None or welt.ist_erlaubt(aktion)


def test_lage_enthaelt_eigene_laender_und_anfuehrer():
    welt = Welt.erzeugen(IDS, seed=1)
    modell = FakeModell(lambda _: '{"lagebeurteilung": "", "entscheidungen": []}')
    agent = LLMAgent("Claude", modell, protokoll=lambda _: None)
    agent.runde_beginnen(welt, 1)
    lage = modell.anfragen[0]
    assert "Runde 1. Du bist Claude." in lage
    for name in eigene(welt, "Claude"):
        assert f"### {name} (" in lage
    assert "Atombereitschaft" in lage


def test_simulation_mit_zwei_llm_agenten():
    """Zwei Fake-Modelle, die jedem Land Verhandlung mit dem ersten Nachbarn vorgeben."""
    welt = Welt.erzeugen(IDS, seed=2)

    def planer(agent_id):
        def antwort(_):
            return json.dumps({"lagebeurteilung": "Handel.", "entscheidungen": [
                {"land": n, "werkzeug": "VERHANDLUNG", "ziel": welt.nachbarn(n)[0]}
                for n in eigene(welt, agent_id)
            ]})
        return antwort

    agenten = [LLMAgent(i, FakeModell(planer(i)), protokoll=lambda _: None) for i in IDS]
    ergebnis = Simulation(welt, agenten, max_runden=3).starten()
    assert ergebnis.runden == 3
    assert any("Verhandlungen" in e for e in welt.ereignisse)
    assert not welt.kriege
