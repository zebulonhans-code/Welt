# Welt

Eine Simulation mit 195 Ländern. Jedes Land wird von einem der beiden Agenten
geleitet. Jedes Land hat einen eigenen Anführer mit eigenen Interessen, und die
Agenten haben sechs Werkzeuge: **Krieg, Frieden, nukleare Waffen, Drohung,
Verhandlung und Verbünden**.

## Schnellstart

Benötigt Python 3.10 oder neuer.

**Claude gegen DeepSeek** (Standard):

```bash
pip install -e '.[llm]'                  # anthropic und openai (Client für DeepSeek)
ant auth login                           # oder: export ANTHROPIC_API_KEY=...
export DEEPSEEK_API_KEY=...
python -m welt --seed 1 --runden 10
```

Claude leitet die eine Hälfte der Länder, DeepSeek die andere. Jedes Modell wird
einmal pro Runde gefragt und entscheidet für alle seine Länder zugleich. Eine
Runde kostet grob 10 bis 25 Cent bei Claude Opus 5.5 und deutlich weniger bei
DeepSeek, deshalb lieber erst mit wenigen Runden anfangen.

Optionen: `--claude-modell` (Standard `claude-opus-5-5`), `--claude-effort`
(Standard `medium`), `--deepseek-modell` (`deepseek-v4-pro` oder `deepseek-flash`).

**Ohne Sprachmodelle** (keine Schlüssel, keine Kosten):

```bash
python -m welt --seed 1 --agent-a falke --agent-b taube -v
python -m welt --agent-a claude --agent-b falke   # Claude gegen einen Regelagenten
python -m pytest                                  # Tests, rufen keine API auf
```

Mit `--seed` ist die Startwelt reproduzierbar. Läufe mit Sprachmodellen sind es nicht.

## Aufbau

| Datei | Inhalt |
| --- | --- |
| `welt/countries.py` | Die 195 Länder nach Region, Atommächte und Großmächte |
| `welt/models.py` | `Land` und `Anfuehrer` (Aggression, Diplomatie, Risiko, Atombereitschaft, Ehrgeiz, Wohlstand) |
| `welt/aktionen.py` | Die sechs Werkzeuge und `Aktion(akteur, werkzeug, ziel)` |
| `welt/welt.py` | Weltzustand (Beziehungen, Bündnisse, Kriege) und die Regeln |
| `welt/agenten.py` | `Agent` (Basisklasse), `StrategieAgent` mit Doktrin, `ZufallsAgent` |
| `welt/llm.py` | `LLMAgent`, `ClaudeModell`, `DeepSeekModell` und der Prompt |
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

**Claude und DeepSeek** (`LLMAgent`): Zu Beginn jeder Runde bekommt das Modell die
Lage als Text: alle 195 Länder mit Besitzer und Macht, die eigenen Länder mit den
Interessen ihrer Anführer, Kriegen, Bündnissen und wichtigen Zielen, und die
Ereignisse der letzten Runde. Es antwortet mit JSON, einer Entscheidung pro Land.
Der Prompt verlangt, dass das Modell nicht gegen den Charakter eines Anführers
handelt. Entscheidungen, die nicht erlaubt sind, werden zu Abwarten. Schlägt ein
Aufruf fehl, übernimmt für diese Runde ein `StrategieAgent`.

Claude nutzt strukturierte Ausgabe (JSON-Schema) und, falls das Modell ablehnt,
die serverseitige Ausweichlösung auf ein anderes Claude-Modell. DeepSeek nutzt den
JSON-Modus seiner OpenAI-kompatiblen API.

**Regelagenten** (`StrategieAgent`, `ZufallsAgent`): bewerten jede erlaubte Aktion
aus Lage, Interessen des Anführers und Doktrin (`FALKE`, `TAUBE` oder eigene
`Doktrin`). Sie sind der Ersatz, wenn ein Sprachmodell ausfällt, und laufen ohne Schlüssel.

Ein weiteres Modell bindet man an, indem man eine Klasse mit `name` und
`frage(system, nutzer) -> str` schreibt und sie an `LLMAgent` übergibt.
