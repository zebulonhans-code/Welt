# Welt

Eine Simulation mit 195 Ländern. Jedes Land wird von einem der beiden Agenten
geleitet. Jedes Land hat einen eigenen Anführer mit eigenen Interessen, und die
Agenten haben sechs Werkzeuge: **Krieg, Frieden, nukleare Waffen, Drohung,
Verhandlung und Verbünden**.

## Schnellstart

Benötigt Python 3.10 oder neuer, sonst nichts.

```bash
python -m welt --seed 1                   # Falke (A) gegen Taube (B), bis zu 50 Runden
python -m welt --seed 1 -v                # mit allen Ereignissen
python -m welt --agent-a taube --agent-b zufall --runden 30
python -m pytest                          # Tests (pip install pytest)
```

Mit `--seed` ist jeder Lauf reproduzierbar.

## Aufbau

| Datei | Inhalt |
| --- | --- |
| `welt/countries.py` | Die 195 Länder nach Region, Atommächte und Großmächte |
| `welt/models.py` | `Land` und `Anfuehrer` (Aggression, Diplomatie, Risiko, Atombereitschaft, Ehrgeiz, Wohlstand) |
| `welt/aktionen.py` | Die sechs Werkzeuge und `Aktion(akteur, werkzeug, ziel)` |
| `welt/welt.py` | Weltzustand (Beziehungen, Bündnisse, Kriege) und die Regeln |
| `welt/agenten.py` | `Agent` (Basisklasse), `StrategieAgent` mit Doktrin, `ZufallsAgent` |
| `welt/simulation.py` | Rundenschleife und Spielende |
| `welt/cli.py` | Kommandozeile |

Militär und Wirtschaft sind keine echten Daten, sondern werden pro Seed gewürfelt.
Großmächte und die neun Atommächte bekommen höhere Werte.

## Regeln in Kürze

- **Runde:** Jedes Land kommt in zufälliger Reihenfolge einmal dran. Sein Agent
  wählt eine Aktion gegen ein Land derselben Region, eine Großmacht oder einen
  Kriegsgegner, oder er wartet ab. Danach wird jeder laufende Krieg ausgefochten,
  und Länder im Frieden wachsen.
- **Krieg:** Nicht gegen Verbündete. Jede Runde verliert die schwächere Seite
  (Macht plus 25 % der Macht ihrer Verbündeten, mit Zufall) Militär. Fällt das
  Militär unter 5, wird das Land erobert und wechselt zum Agenten des Siegers.
- **Frieden:** Nur im Krieg. Das Ziel nimmt eher an, wenn es verliert oder
  diplomatisch ist.
- **Nukleare Waffen:** Nur Atommächte, nur im Krieg. Halbiert Bevölkerung, trifft
  Wirtschaft und Militär schwer und verschlechtert die Beziehung zur ganzen Welt.
  Eine angegriffene Atommacht schlägt sofort zurück.
- **Drohung:** Ist der Drohende 1,5-mal so mächtig, gibt das Ziel je nach
  Risikobereitschaft Wirtschaftskraft ab. Die Beziehung leidet immer.
- **Verhandlung:** Bei Erfolg steigen Beziehung und Wirtschaft beider Seiten.
- **Verbünden:** Erst ab Beziehung 40. Verbündete helfen im Krieg.

**Spielende:** Ein Agent kontrolliert zwei Drittel aller Länder, oder es gab 10
Atomschläge (nuklearer Winter, alle verlieren), oder das Rundenlimit ist erreicht
(wer mehr Länder hat, gewinnt).

## Agenten

`StrategieAgent` bewertet jede erlaubte Aktion aus Lage, Interessen des
Anführers und der Doktrin des Agenten (`FALKE`, `TAUBE` oder eigene `Doktrin`).
Atommächte setzen ihre Waffen fast nur ein, wenn sie einen Krieg verlieren,
deshalb sind Atomschläge selten.

Ein eigener Agent, zum Beispiel einer, der ein Sprachmodell fragt, erbt von
`Agent` und implementiert `entscheide(welt, land_name)`.
