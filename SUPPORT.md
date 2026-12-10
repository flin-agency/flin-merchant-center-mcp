# Hilfe

1. `connection_status` zeigt Version, lokale Konfiguration und den nächsten Schritt.
   `live_access=not_checked` ist bewusst keine Aussage über funktionierenden API-Zugriff.
2. `authenticate` startet Google-Login auf dem Computer, auf dem der Server läuft.
   Für ein neues Konto `force=true`, für getrennte Logins z.B. `account="work"` verwenden.
3. `list_accounts(page_size=1)` prüft den Kontozugriff mit einer echten Leseanfrage.
4. Bei 401 sowohl Anmeldung als auch die einmalige Entwicklerregistrierung prüfen:
   Google meldet nicht registrierte Cloud-Projekte ebenfalls mit 401.
   Bei 403 Merchant-Berechtigungen, aktivierte Merchant API, Entwicklerregistrierung
   und für Berichte Performance and insights prüfen. Ein leeres Resultat ist kein Fehler.
5. Bei 400 zuerst `describe_report_table` nutzen und Query, IDs sowie Seitentoken prüfen.
   Nicht alle Felder sind miteinander kombinierbar oder für jedes Konto verfügbar.
6. Bei 429 warten und Aufrufe reduzieren. Kein automatischer Retry-Loop.

Issues: https://github.com/flin-agency/flin-merchant-center-mcp/issues

Gib Serverversion, Tool, Aufruf-ID und Prüfzeitpunkt an. Keine Tokens, Secrets oder
vertraulichen Produktdaten posten. Zum Entfernen die Desktop-Erweiterung und das
zugehörige Token-Verzeichnis löschen, danach die App im Google-Konto widerrufen.
