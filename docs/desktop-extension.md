# Claude-Desktop-Paket

Das Paket ist eine reproduzierbare MCPB-ZIP-Datei mit Manifest 0.4, flin-Icon,
Servercode, Dokumentation und `uv.lock`. Der Starter verwendet den enthaltenen
Server in Version 0.1.0. Google-Client-ID und Secret werden in den
Erweiterungseinstellungen gesetzt; das Secret ist als sensibel markiert.

```bash
uv sync --locked --extra dev
uv run python scripts/build_mcpb.py
uv run python scripts/check_mcpb.py dist/mcpb/flin-merchant-center-mcp.mcpb
```

Ergebnisse unter `dist/mcpb/`:

- `flin-merchant-center-mcp-0.1.0.mcpb`
- `flin-merchant-center-mcp.mcpb`
- `SHA256SUMS`

Die CI erstellt dieselben Dateien und prüft den Start zusätzlich auf macOS.
Das Artefakt `desktop-bundle` eines erfolgreichen CI-Laufs herunterladen,
entpacken und die `.mcpb` in Claude Desktop importieren. Der allgemeine
stdio-Server ist auch unter Linux/Windows verwendbar; das Desktop-Manifest
deklariert aktuell macOS und Python 3.12.

## Updates

Diese erste Version lädt den enthaltenen Server. Es ist noch kein kontrollierter
PyPI-Release für dieses neue Projekt bestätigt. Deshalb wird kein Paket unter
einem möglicherweise fremden PyPI-Namen automatisch nachgeladen. Nach bestätigtem
PyPI-Publishing können automatische kompatible Updates nach dem Muster der anderen
flin-MCPs ergänzt werden. Bis dahin neues Desktop-Paket importieren oder den
Git-Checkout aktualisieren und `uv sync --locked` ausführen.

## Grenzen des Tests

`check_mcpb.py` entpackt das Paket in ein temporäres Verzeichnis, startet exakt den
enthaltenen Python-Server über uv und prüft Handshake, Tool-Liste, Version und
das erwartete Verhalten ohne Zugangsdaten. Dies ersetzt weder einen manuellen
Import in Claude Desktop noch den Google-Login mit einem echten Merchant-Konto.
