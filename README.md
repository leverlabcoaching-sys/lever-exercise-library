# Lever — Exercise Library

Libreria video di esecuzione degli esercizi riservata ai clienti di **Lever Lab Coaching**.
Un unico file `index.html`, pubblicato con GitHub Pages: nessuna installazione, nessun processo di build.

## Aggiungere un video
1. Carica il video su YouTube con visibilità **Non in elenco**.
2. Incolla il link nella colonna `videoUrl` del Google Sheet (oppure in `videoUrl` dell'esercizio dentro `index.html`).
3. Per un video verticale girato col telefono aggiungi `aspect: "9:16"` (nel foglio: colonna `aspect`).

## Cambiare il codice di accesso
In `index.html` modifica `const ACCESS_CODES = ["LEVER2026"];` e salva (Commit changes).
Maiuscole e minuscole non contano; puoi tenere più codici validi insieme durante un passaggio.

## Collegare il Google Sheet
Pubblica il foglio "Esercizi" in formato CSV (File → Condividi → Pubblica sul web) e incolla il link in
`const GOOGLE_SHEET_CSV_URL = "";` in cima a `index.html`.

## Video di prova
`videos/BIC-01.mp4` è un video di prova ospitato direttamente nel repository. Quando carichi la versione
definitiva su YouTube, sostituisci `videoUrl` del BIC-01 con il link e cancella la cartella `videos/`.
GitHub Pages ha un limite di circa 1 GB: per tutti gli esercizi usa YouTube ("Non in elenco").
