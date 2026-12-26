# PropGuard App

Installierbare Web-App (PWA) fürs Handy plus kleiner Server auf Cloudflare Workers mit D1-Datenbank.
Bot und App tauschen alle 5 Sekunden Status und Befehle aus. MT5-Zugangsdaten werden nie übertragen, vom Konto nur die letzten 4 Ziffern der Nummer.

## Veröffentlichen
Braucht Node.js und ein Cloudflare-Konto.
```
cd app
npm install
npx wrangler login
npx wrangler d1 create propguard        # nur beim ersten Mal: database_id in wrangler.jsonc ersetzen
npx wrangler secret put SETUP_CODE      # nur beim ersten Mal: langes, zufälliges Passwort ausdenken
npm run deploy
```
Den Einrichtungscode brauchst du einmal in der App, um den Bot zu verbinden.

## Lokal testen
```
echo SETUP_CODE=test > .dev.vars
npm run dev
npm test        # Server, Rechte und Bot-Code zusammen (vorher einmal tests/run.sh)
```

## Sicherheit
- App und Bot haben getrennte Schlüssel. Der Server speichert nur deren Hash.
- Die App kann pausieren, schließen und das Risiko senken. Trades eröffnen, den Echtbetrieb einschalten oder mehr Risiko als in MT5 einstellen kann sie nicht.
- Ein Schließbefehl verfällt nach 2 Minuten, wenn der Bot offline ist.
