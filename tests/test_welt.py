import pytest

from welt import (FALKE, TAUBE, Aktion, Simulation, StrategieAgent, Welt, Werkzeug,
                  ZufallsAgent)
from welt.countries import ATOMMAECHTE, LAENDER
from welt.simulation import NUKLEARER_WINTER

IDS = ("A", "B")


@pytest.fixture
def welt():
    return Welt.erzeugen(IDS, seed=42)


def test_195_eindeutige_laender():
    namen = [n for n, _ in LAENDER]
    assert len(namen) == 195
    assert len(set(namen)) == 195


def test_laender_werden_auf_zwei_agenten_verteilt(welt):
    kontrolle = welt.kontrolle()
    assert set(kontrolle) == set(IDS)
    assert sum(kontrolle.values()) == 195
    assert abs(kontrolle["A"] - kontrolle["B"]) <= 1


def test_atommaechte(welt):
    assert {n for n, l in welt.laender.items() if l.atomwaffen} == ATOMMAECHTE


def test_erzeugen_ist_reproduzierbar():
    a, b = Welt.erzeugen(IDS, seed=7), Welt.erzeugen(IDS, seed=7)
    assert a.laender["Deutschland"] == b.laender["Deutschland"]
    assert a.beziehungen == b.beziehungen


def test_krieg_und_frieden_regeln(welt):
    krieg = Aktion("Frankreich", Werkzeug.KRIEG, "Spanien")
    frieden = Aktion("Frankreich", Werkzeug.FRIEDEN, "Spanien")
    assert not welt.ist_erlaubt(frieden)
    welt.ausfuehren(krieg)
    assert welt.im_krieg("Frankreich", "Spanien")
    assert not welt.ist_erlaubt(krieg)
    assert welt.ist_erlaubt(frieden)


def test_kein_angriff_auf_sich_selbst(welt):
    assert not welt.ist_erlaubt(Aktion("Chile", Werkzeug.KRIEG, "Chile"))


def test_atomwaffen_nur_fuer_atommaechte_im_krieg(welt):
    welt.ausfuehren(Aktion("Deutschland", Werkzeug.KRIEG, "Polen"))
    assert not welt.ist_erlaubt(Aktion("Deutschland", Werkzeug.ATOMWAFFEN, "Polen"))
    assert not welt.ist_erlaubt(Aktion("Frankreich", Werkzeug.ATOMWAFFEN, "Polen"))
    welt.ausfuehren(Aktion("Frankreich", Werkzeug.KRIEG, "Polen"))
    assert welt.ist_erlaubt(Aktion("Frankreich", Werkzeug.ATOMWAFFEN, "Polen"))


def test_atomschlag_mit_vergeltung(welt):
    indien, pakistan = welt.laender["Indien"], welt.laender["Pakistan"]
    bev_i, bev_p = indien.bevoelkerung, pakistan.bevoelkerung
    welt.ausfuehren(Aktion("Indien", Werkzeug.KRIEG, "Pakistan"))
    meldung = welt.ausfuehren(Aktion("Indien", Werkzeug.ATOMWAFFEN, "Pakistan"))
    assert "Vergeltungsschlag" in meldung
    assert welt.atomschlaege == 2
    assert pakistan.bevoelkerung == pytest.approx(bev_p / 2)
    assert indien.bevoelkerung == pytest.approx(bev_i / 2)


def test_buendnis_braucht_gute_beziehung(welt):
    aktion = Aktion("Kenia", Werkzeug.BUENDNIS, "Uganda")
    welt.beziehungen[frozenset(("Kenia", "Uganda"))] = 0
    assert not welt.ist_erlaubt(aktion)
    welt.beziehungen[frozenset(("Kenia", "Uganda"))] = 90
    welt.laender["Uganda"].anfuehrer.diplomatie = 1.0
    welt.ausfuehren(aktion)
    assert welt.verbuendet("Kenia", "Uganda")
    assert not welt.ist_erlaubt(Aktion("Kenia", Werkzeug.KRIEG, "Uganda"))


def test_eroberung_wechselt_den_agenten(welt):
    sieger, verlierer = welt.laender["Brasilien"], welt.laender["Uruguay"]
    verlierer.agent_id = "B" if sieger.agent_id == "A" else "A"
    welt.ausfuehren(Aktion("Brasilien", Werkzeug.KRIEG, "Uruguay"))
    sieger.militaer, sieger.wirtschaft = 100, 100
    verlierer.militaer = 5.5
    for _ in range(10):
        welt.kriege_austragen()
        if verlierer.erobert_von:
            break
    assert verlierer.erobert_von == "Brasilien"
    assert verlierer.agent_id == sieger.agent_id
    assert not welt.im_krieg("Brasilien", "Uruguay")


def test_agenten_waehlen_nur_erlaubte_aktionen(welt):
    agenten = [StrategieAgent("A", FALKE, seed=1), ZufallsAgent("B", seed=2)]
    for agent in agenten:
        for name in list(welt.laender)[:40]:
            aktion = agent.entscheide(welt, name)
            assert aktion is None or welt.ist_erlaubt(aktion)


def test_simulation_endet_und_ist_reproduzierbar():
    def lauf():
        welt = Welt.erzeugen(IDS, seed=3)
        sim = Simulation(welt, [StrategieAgent("A", FALKE, seed=4),
                                StrategieAgent("B", TAUBE, seed=5)], max_runden=15)
        return sim.starten(), welt

    (e1, w1), (e2, w2) = lauf(), lauf()
    assert 1 <= e1.runden <= 15
    assert e1.sieger in (None, *IDS)
    assert (e1.runden, e1.sieger, e1.grund) == (e2.runden, e2.sieger, e2.grund)
    assert w1.ereignisse == w2.ereignisse
    assert sum(e1.berichte[-1].kontrolle.values()) == 195


def test_nuklearer_winter_beendet_das_spiel(welt):
    sim = Simulation(welt, [ZufallsAgent("A"), ZufallsAgent("B")])
    welt.atomschlaege = NUKLEARER_WINTER
    ergebnis = sim.pruefe_ende()
    assert ergebnis is not None and ergebnis.sieger is None


def test_genau_zwei_agenten():
    with pytest.raises(ValueError):
        Simulation(Welt.erzeugen(IDS, seed=1), [ZufallsAgent("A")])
