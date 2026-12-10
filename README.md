# flin Merchant Center MCP

Google Merchant Center in Claude Desktop und anderen lokalen MCP-Clients analysieren:
Produkte, Ablehnungsgründe, Datenquellen, Versand, Retouren und Performance.
**Read-only über die aktuelle Merchant API v1.** Keine Content API for Shopping.

Der Aufbau folgt den flin-MCPs: Python, offizielles MCP-SDK, stdio, expliziter
Google-Login im Browser, getrennte Login-Profile und ein Claude-Desktop-Paket.

## In Claude Desktop starten

Voraussetzung: aktuelle Claude-Desktop-Version mit uv-Erweiterungen auf macOS.
Die erste Installation benötigt Internet. Das Paket enthält den Servercode und
eine gesperrte Abhängigkeitsliste; uv stellt Python 3.12 und die Abhängigkeiten bereit.

1. Ein gebautes `flin-merchant-center-mcp.mcpb` aus dem Artefakt **desktop-bundle**
   eines erfolgreichen [CI-Laufs](https://github.com/flin-agency/flin-merchant-center-mcp/actions/workflows/ci.yml)
   herunterladen. Alternativ gemäss [Build-Anleitung](docs/desktop-extension.md) lokal bauen.
   Das Repository enthält noch keine Behauptung einer PyPI-Veröffentlichung.
2. Das `.mcpb` in Claude Desktop unter Erweiterungen installieren.
3. **Google OAuth Client ID** und **Google OAuth Client Secret** eines
   Google-Clients vom Typ **Desktop-App** in den Erweiterungseinstellungen hinterlegen.
4. `connection_status` ausführen, danach `authenticate` und im Browser anmelden.
5. `list_accounts(page_size=1)` ausführen. Erst eine erfolgreiche API-Abfrage belegt
   aktuellen Zugriff; die lokale Statusanzeige allein tut dies nicht.

Für Google müssen die **Merchant API** (`merchantapi.googleapis.com`) aktiviert,
der Consent Screen konfiguriert und die erforderliche **Entwicklerregistrierung**
vorhanden sein. Google dokumentiert die Registrierung als Voraussetzung für die
Verknüpfung von Cloud-Projekt und Merchant-Konto. Sie ist eine Schreibaktion und
wird ausserhalb dieses Read-only-MCP durchgeführt. Die angemeldete Person benötigt
Zugriff auf das gewünschte Merchant-Konto. Für Reports verlangt Google zusätzlich
**Performance and insights** oder **Admin**. Im OAuth-Testing-Modus muss die Person
als Testnutzer:in hinterlegt sein.

## Was der MCP lesen kann

| Bereich | Daten |
| --- | --- |
| Konten | Erreichbare Merchant-Konten, Unterkonten, Kontodetails und Account-Issues |
| Produkte | Verarbeitete Produkte, Attribute, Status, Item-Issues und sichere Produktnamen |
| Datenquellen | Feeds, Konfiguration und Status/Fehler des letzten Datei-Imports |
| Shop-Einstellungen | Business-Info, Homepage, Versand, Retouren, Regionen, Programme und Autofeed |
| Bestand | Lokale und regionale Inventare eines Produkts |
| Performance | Klicks, Impressionen und CTR nach Datum, Produkt und Marketing-Methode |
| Markt und Preise | Preisbenchmarks, Preisvorschläge mit Prognosen, Bestseller nach Markt |
| Eigene Auswertungen | MCQL-SELECT-Abfragen und lokale Metadaten zu verfügbaren Report-Feldern |

**33 Tools**, davon 28 für Google-Daten. Alle Datentools sind als read-only,
nicht destruktiv und idempotent markiert. `authenticate` ist separat als
nicht read-only markiert, weil es lokale Anmeldedaten speichert.

[Alle Tools und Beispiele](docs/tools.md) · [Desktop-Paket](docs/desktop-extension.md)
· [Datenschutz](PRIVACY.md) · [Sicherheit](SECURITY.md) · [Hilfe](SUPPORT.md)

## Read-only trotz breitem Google-Scope

Google verlangt auch für diese Lesezugriffe
`https://www.googleapis.com/auth/content`. Der Berechtigungsdialog kann deshalb
auch Schreibmöglichkeiten nennen. Der Server erlaubt nur fest definierte
GET-Endpunkte und `POST reports:search`. Letzteres liest einen Bericht und legt
keine gespeicherte Berichtsressource an. Alle anderen Endpunkte sind gesperrt.

Es gibt keine Tools zum Anlegen, Ändern, Löschen, Feed-Abrufen, Einreichen von
Einsprüchen oder Registrieren eines Cloud-Projekts. Diese Garantie gilt für den
unveränderten Server, nicht für die allgemeine Berechtigung des Google-Tokens.

## Installation aus dem Repository

Python 3.10+ und [uv](https://docs.astral.sh/uv/) sind erforderlich.

```bash
git clone https://github.com/flin-agency/flin-merchant-center-mcp.git
cd flin-merchant-center-mcp
uv sync --locked
```

MCP-Konfiguration mit einem **absoluten Pfad** zum Checkout:

```json
{
  "mcpServers": {
    "flin-merchant-center-mcp": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/flin-merchant-center-mcp", "--locked", "flin-merchant-center-mcp"],
      "env": {
        "GOOGLE_CLIENT_ID": "your-desktop-client-id",
        "GOOGLE_CLIENT_SECRET": "your-desktop-client-secret"
      }
    }
  }
}
```

Der Server läuft lokal über stdio. Er ist kein gehosteter HTTP-Connector;
ChatGPT-Remote-Connector-OAuth und eine Integration in flin Ad Master gehören
nicht zu dieser ersten Version. Der Client muss lokale stdio-MCPs unterstützen.

## Konfiguration und mehrere Logins

| Variable | Bedeutung |
| --- | --- |
| `GOOGLE_CLIENT_ID` | Erforderliche Desktop-OAuth-Client-ID |
| `GOOGLE_CLIENT_SECRET` | Secret desselben Clients |
| `GOOGLE_MERCHANT_TOKEN_DIR` | Optionales absolutes, privates Token-Verzeichnis |
| `GOOGLE_MERCHANT_OAUTH_PORT` | Loopback-Port, Standard `0` für einen freien Port |
| `GOOGLE_MERCHANT_QUOTA_PROJECT` | Optionales Google-Quota-Projekt |

`.env.example` ist eine Vorlage. `.env`-Dateien werden nicht automatisch geladen.
Tokens bleiben standardmässig unter `~/Library/Application Support/flin-merchant-center-mcp/`
auf macOS, `$XDG_CONFIG_HOME/flin-merchant-center-mcp/` bzw.
`~/.config/flin-merchant-center-mcp/` auf Linux und
`%APPDATA%\flin-merchant-center-mcp\` auf Windows.

`account="work"` wählt ein separates lokales **Google-Login-Profil**.
`merchant_id="123456"` wählt dagegen das **Merchant-Center-Konto** innerhalb dieses
Logins. Ein Google-Login kann mehrere Merchant-Konten lesen. Profilnamen verwenden
Kleinbuchstaben, Zahlen, `_` und `-`, beginnen mit Buchstabe/Zahl und haben maximal
64 Zeichen. `default` ist reserviert; für das Standardprofil `account` weglassen.

## Ergebnisse korrekt interpretieren

- Jede Antwort enthält `call_id` und `retrieved_at` in UTC. Die Aufruf-ID wird lokal
  generiert und ist **keine Google-Request-ID**. Der Abrufzeitpunkt beschreibt nicht
  die Aktualität der zugrunde liegenden Google-Daten.
- Datentools erhalten Googles Feldnamen und `nextPageToken` unter `data`.
  `pagination.has_more` kennzeichnet weitere Seiten. Pro Aufruf genau eine Seite;
  bei Folgeseiten Query, Filter, Zeitraum und Seitengrösse unverändert lassen.
- Auch eine kurze oder leere Seite kann einen nächsten Token enthalten. Keine
  Gesamtsumme aus einer einzelnen Seite ableiten. Ein gültiges leeres Resultat
  beweist nicht, dass Zugriff auf das gewünschte Kund:innenkonto besteht.
- Berichtszeiträume sind inklusive und verwenden die Zeitzone des Merchant-Kontos.
  Währungen und `amountMicros` bleiben unverändert. CTR ist ein Verhältniswert.
  Unterschiedliche Währungen nicht ungeprüft zusammenzählen.
- Preisprognosen sind Schätzungen. Markt-Bestseller sind keine Verkäufe des eigenen
  Shops. Für Kosten/ROAS sind separate Google-Ads-Daten erforderlich.
- Feed-Passwörter werden maskiert; Zugangsdaten, Query und Fragment in `fetchUri`
  werden entfernt. Andere API-Daten bleiben grundsätzlich erhalten.

Maximal 1000 Report-/Produkt-/Inventarzeilen pro lokalem Aufruf, Konten 500,
Account-Issues und Retouren 100. Antworten sind auf 10 MiB begrenzt. OAuth benötigt
bis zu 180 Sekunden; Client-Timeout entsprechend setzen. Datentools öffnen niemals
von sich aus ein Login-Fenster.

## Entwicklung und Prüfung

```bash
uv sync --locked --extra dev
uv run ruff check .
uv run ruff format --check .
uv run pytest
uv build
uv run python scripts/build_mcpb.py
uv run python scripts/check_mcpb.py dist/mcpb/flin-merchant-center-mcp.mcpb
```

Die Tests prüfen OAuth und Token-Schutz, HTTP-Allowlist, Schreibsperren,
URL-Manipulationen, Pagination, Report-Felder, Fehlerredaktion sowie einen echten
lokalen MCP-Handshake. API-Verträge stammen aus Googles Discovery-Dokumenten,
Revision `20261209`, abgerufen am **10.12.2026**. Google-Datenantworten werden in
Tests simuliert; ein Live-Test mit einem echten Merchant-Konto ist separat nötig.

## Quellen

- [Merchant API Übersicht](https://developers.google.com/merchant/api/overview)
- [Authentifizierung](https://developers.google.com/merchant/api/guides/quickstart/authentication)
- [Entwicklerregistrierung](https://developers.google.com/merchant/api/guides/quickstart/registration)
- [Konten](https://developers.google.com/merchant/api/reference/rest/accounts_v1/accounts/list)
- [Produkte und ID-Encoding](https://developers.google.com/merchant/api/reference/rest/products_v1/accounts.products/get)
- [Reports](https://developers.google.com/merchant/api/reference/rest/reports_v1/accounts.reports/search)
- [Desktop OAuth](https://developers.google.com/identity/protocols/oauth2/native-app)
- [flin GMP MCP als Konventionsvorlage](https://github.com/flin-agency/flin-gmp-mcp)

MIT © flin GmbH. Google-Schemametadaten sind Google-Dokumentation unter CC BY 4.0;
siehe [Hinweise](NOTICE.md).
