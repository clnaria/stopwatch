# clna-stopwatch

[English](README.md) | **Deutsch**

Mehrere Stoppuhren nebeneinander, für Windows, macOS und Linux. Geschrieben in Python mit Qt (PySide6).

> **Stand.** Entwickelt und getestet unter Linux mit KDE Plasma. Die Build-Skripte für Windows und macOS liegen bei, sind aber noch nicht ausprobiert.

> **Mit KI geschrieben.** Code, Skripte, Dokumentation und Übersetzung dieses Projekts wurden von einem KI-Modell geschrieben (Claude von Anthropic). Siehe [KI-Hinweis](#ki-hinweis).

Laufende Stoppuhren zählen weiter, während die App geschlossen ist: Jede merkt sich, wann sie gestartet wurde,
und zeigt beim nächsten Öffnen wieder die richtige Zeit.

## Bedienung

- **Neu** legt eine Stoppuhr an. Ein Klick auf den Namen benennt sie um, das ✕ entfernt sie.
- Jede Stoppuhr hat drei Knöpfe: Starten/Anhalten, Runde und Zurücksetzen. Die Runden stehen darunter,
  die schnellste und die langsamste sind markiert.
- **Alle starten** und **Alle anhalten** wirken auf alle Stoppuhren im selben Moment, sodass sie synchron bleiben.
- Der Pin-Knopf rechts hält das Fenster über allen anderen Fenstern.

Die App folgt dem hellen oder dunklen Design des Desktops. Auf einem deutschen System erscheint sie auf Deutsch,
sonst auf Englisch.

## Tastenkürzel

Die Tastenkürzel wirken auf die ausgewählte Stoppuhr, also die mit dem hervorgehobenen Rahmen.

| Taste | Aktion |
|---|---|
| N | Neue Stoppuhr |
| Leertaste | Starten / Anhalten |
| L | Runde |
| R | Zurücksetzen |
| Entf (Rücktaste auf dem Mac) | Entfernen |

## Installation unter Linux

`./install.sh` installiert die App nur für deinen Benutzer, ohne Root-Rechte:

| Was | Wo |
|---|---|
| Befehl `clna-stopwatch` | `~/.local/bin/clna-stopwatch` |
| Programmdateien | `~/.local/lib/clna-stopwatch` |
| Eintrag im Startmenü | `~/.local/share/applications/clna-stopwatch.desktop` |
| Icon | `~/.local/share/icons/hicolor/256x256/apps/clna-stopwatch.png` |

Danach erscheint die App im Startmenü und in der Suche des Desktops.

Ist PySide6 im System installiert, wird die App aus dem Quelltext installiert und läuft mit dem Qt des Systems;
so sieht sie aus wie der Rest des Desktops. Andernfalls installiert das Skript die eigenständige Datei aus `dist`,
die du vorher mit `./build.sh` bauen musst.

Führe `./install.sh` nach Änderungen am Code erneut aus. `./uninstall.sh` entfernt alles außer deinen Stoppuhren.

## Gut zu wissen

- Die Stoppuhren stehen in `state.json` im Datenordner der App:

  | System | Ordner |
  |---|---|
  | Windows | `%APPDATA%\clna-stopwatch` |
  | macOS | `~/Library/Application Support/clna-stopwatch` |
  | Linux | `~/.local/share/clna-stopwatch` |

- Linux mit Wayland: Ein Wayland-Fenster kann sich nicht selbst im Vordergrund halten, deshalb läuft die App dort
  über XWayland. Mit `QT_QPA_PLATFORM=wayland` erzwingst du natives Wayland; der Pin-Knopf ist dann ausgeblendet,
  und du kannst stattdessen die Fensteraktion „Immer im Vordergrund“ deines Desktops nutzen.

## Bauen

Das eigenständige Programm muss auf dem System gebaut werden, auf dem es laufen soll.

- **Windows**: `build.bat` ausführen. Es legt `.venv` an, installiert die Abhängigkeiten und baut `dist\clna-stopwatch.exe`.
  `run.bat` startet die App mit dieser `.venv` aus dem Quelltext.
- **Linux und macOS**: `./build.sh` ausführen. Es legt `.venv-linux` oder `.venv-darwin` an, installiert die
  Abhängigkeiten und baut `dist/clna-stopwatch` (Linux) oder `dist/clna-stopwatch.app` (macOS).
  `./run.sh` startet die App aus dem Quelltext, mit dieser Umgebung oder, falls es keine gibt, mit dem Python
  und PySide6 des Systems.

## KI-Hinweis

Dieses Projekt wurde mit KI geschrieben, und das soll klar sein, bevor du dich darauf verlässt.

- **Was die KI gemacht hat:** Claude, ein KI-Modell von Anthropic, hat über Claude Code den Code, die Skripte, die Dokumentation und die deutsche Übersetzung geschrieben. Die Commits nennen es als Mitautor.
- **Was der Maintainer gemacht hat:** Festgelegt, was die App können soll, die Arbeit gesteuert und die App unter Linux genutzt.
- **Was nicht passiert ist:** Keine unabhängige Code-Durchsicht. Die Builds für Windows und macOS sind nicht ausprobiert.

## Lizenz

MIT – jeder darf die Software frei benutzen, kopieren, verändern und weitergeben, auch kommerziell. Einzige Bedingung: Der Lizenztext aus `LICENSE` bleibt bei Kopien dabei. Es gibt keine Gewährleistung.
