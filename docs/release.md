# Release

Die Ablage auf GitHub und ein erfolgreicher Build sind noch keine PyPI-Veröffentlichung.

Vor einem öffentlichen Paket-Release:

1. Projektname `flin-merchant-center-mcp` auf PyPI unter flin kontrollieren und einen
   Trusted Publisher für dieses GitHub-Repository, Workflow `release.yml`,
   Environment `pypi` konfigurieren. Keine API-Tokens ins Repository schreiben.
2. Versionsnummer in `pyproject.toml` und `src/flin_merchant_center_mcp/__init__.py`
   synchron erhöhen und `uv lock` ausführen.
3. Die in README genannten Checks und einen echten Read-only-Kontotest ausführen.
4. Einen passenden Git-Tag `vX.Y.Z` setzen und pushen. Der vorbereitete Release-Workflow
   baut Python-Pakete und MCPB, publiziert über Trusted Publishing auf PyPI und
   erstellt danach den GitHub-Release mit Paket und Prüfsummen.
5. Die veröffentlichten Pakete und den Desktop-Start prüfen, bevor der Release als
   vollständig bezeichnet wird. Ein erster Release benötigt die externe PyPI-Einrichtung.

Keine Google-Registrierung, Schreibtests oder Produktänderungen für den Read-only-Test.
Für den Live-Test genügen `list_accounts(page_size=1)`, `get_account`,
`list_products(page_size=1)`, `list_data_sources(page_size=1)` und eine kleine
Reports-Abfrage auf einem autorisierten Konto. Fehler und leere Daten ehrlich dokumentieren.
