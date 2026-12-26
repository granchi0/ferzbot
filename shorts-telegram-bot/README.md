# FerzVideo

Video verticali illustrati e clip da video lunghi, con rendering su GitHub Actions.

## Regia e narrazione

`/genera <argomento>` crea una storia divulgativa a scene. Gemini progetta per ogni scena una composizione vettoriale specifica, con forme, prospettive, movimento e inquadrature variabili. La direzione visiva cambia tra generazioni. Le illustrazioni sono procedurali e dipendono dallo storyboard.

La narrazione privilegia meccanismi, esempi e dettagli concreti. Quando disponibili, metadati e abstract accademici da Crossref forniscono contesto al modello. La voce e le etichette non contengono URL o bibliografie. Eventuali pensatori vengono menzionati per nome con una parafrasi pertinente. Le affermazioni generate richiedono comunque verifica editoriale.

`/storia <testo>` mantiene le parole dell'utente e genera solo la regia con Gemini. Richiede quindi anche `GEMINI_API_KEY`. I sottotitoli seguono i tempi delle parole restituiti da Edge TTS, con stima sulla durata della scena se assenti.

## Affidabilità

Il workflow prova più modelli Gemini con disponibilità gratuita documentata e gestisce risposte temporanee 503, limiti 429 e storyboard non validi. Se nessun modello risponde, la generazione termina con una notifica Telegram quando possibile. La quota effettiva dipende dal progetto Google.

Il workflow `clip_youtube.yml` rimane disponibile per le clip. Il webhook Google Apps Script già pubblicato può continuare a invocare `generate_short.yml` con gli stessi input. Il codice in `gas` è un esempio e non aggiorna lo script pubblicato.

## Servizi

Servono i secret Actions `GEMINI_API_KEY` e `TELEGRAM_BOT_TOKEN`. Il rendering usa runner Ubuntu standard, Pillow e FFmpeg. Edge TTS è un servizio esterno e può essere temporaneamente indisponibile. La voce predefinita è `it-IT-DiegoNeural`. Il modello può essere preferito con `GEMINI_MODEL` nell'ambiente del workflow.

Le quote gratuite dei servizi dipendono dal piano. Verificare che il progetto Gemini sia sul piano gratuito. I runner standard sono gratuiti per repository pubblici. Gli artefatti rimangono disponibili per tre giorni.

## Verifiche

`test_illustrated.yml` esegue test su GitHub Actions. Su push al ramo di sviluppo indicato nel workflow produce anche un'anteprima illustrata con geometrie dimostrative e voce reale. Lo storyboard completo è incluso nell'artefatto del workflow di generazione.
