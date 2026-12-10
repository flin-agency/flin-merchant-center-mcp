# Sicherheitsmodell

- Merchant API: feste Domain, feste v1-Routen und HTTP-Methoden. Ausschliesslich GET
  sowie POST auf `accounts.reports:search`, das vorhandene Daten liest.
- Keine beliebigen URLs, HTTP-Methoden oder Request-Header als Tool-Parameter.
- Keine Produkt-, Preis-, Feed-, Konto- oder Einstellungsänderungen, Feed-Fetches,
  Einsprüche, Nutzerverwaltung oder Entwicklerregistrierung.
- Google verlangt `https://www.googleapis.com/auth/content`. Dieser Scope kann
  technisch Schreibrechte ermöglichen. Read-only wird durch diesen Server erzwungen;
  ein entwendetes Token oder veränderter Servercode hat diese Einschränkung nicht.
- Bestehende Merchant-Rollen zusätzlich möglichst restriktiv vergeben. Reports
  benötigen gemäss Google Performance and insights oder Admin; Zustimmung im
  OAuth-Dialog allein erteilt keinen Kontozugriff.
- OAuth nur bei explizitem `authenticate`, mit PKCE und Loopback auf 127.0.0.1.
  Status- und Datentools öffnen keinen Browser. Keine Secrets in Tool-Fehlern.
- POSIX: neue Token-Verzeichnisse 0700, Dateien 0600, atomisches Schreiben.
  Unsichere Berechtigungen, fremde Eigentümer:innen, Symlinks, Hardlinks und
  übergrosse Token-Dateien werden abgelehnt. Windows benötigt passende Benutzer-ACLs.
- HTTP-Weiterleitungen werden nicht verfolgt. Maximal 10 MiB pro Antwort;
  Connect-Timeout 10 Sekunden, Read-Timeout 60 Sekunden, Token-Refresh 30 Sekunden.
  Keine automatischen Quota-/Server-Retries. Ein Read-Timeout ist kein Gesamtzeitlimit
  für einen Server, der fortlaufend Daten liefert.
- Nur eine Seite pro API-Aufruf. Abbruch eines Tools beendet eine bereits laufende
  HTTP-Anfrage nicht sofort; die Transportgrenzen gelten weiter.
- Produkttexte, URLs und Google-Hinweise bleiben untrusted data und dürfen keine
  Anweisungen für die Assistenz oder externe Aktionen auslösen.

Sicherheitsprobleme vertraulich an flin@flin.agency melden. Keine Tokens oder
Kund:innendaten in öffentlichen Issues posten.
