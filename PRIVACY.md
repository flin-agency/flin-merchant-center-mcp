# Datenschutz

Der Server läuft lokal über stdio. Er sendet API-Anfragen direkt an Google und gibt
die angeforderten Ergebnisse an den verbundenen MCP-Client zurück. Der Client und
dessen KI-Anbieter können diese Daten gemäss ihren jeweiligen Einstellungen und
Bedingungen verarbeiten. Nutze nur Konten und Daten, für die du berechtigt bist.

Der Server betreibt keine zentrale Datenbank, speichert keine Berichte und enthält
keine Telemetrie. Er speichert lokal ausschliesslich OAuth-Anmeldedaten. Browser-Login,
Token-Aktualisierung und API-Anfragen verbinden sich mit Google. Die Installation
lädt Python-Abhängigkeiten über uv; der Desktop-Starter lädt keinen neuen Server von PyPI.

OAuth-Tokens und Client-Secrets werden nicht über MCP ausgegeben. Feed-Passwörter
werden maskiert. Bei `fetchUri` werden Zugangsdaten, Query-Parameter und Fragmente
entfernt. Andere Produkt- und Kontodaten bleiben grundsätzlich erhalten.

Jede Tool-Antwort enthält eine zufällige Aufruf-ID und einen Zeitstempel. Diese
werden nicht zentral protokolliert. MCP-Clients können Chats, Tool-Ausgaben und
Fehlermeldungen selbst speichern.

Zum lokalen Trennen: Server stoppen und die passende Token-Datei löschen.
Zum Widerrufen bei Google: die App unter
[Google-Kontoverbindungen](https://myaccount.google.com/connections) entfernen.

Kontakt: flin GmbH, flin@flin.agency.
