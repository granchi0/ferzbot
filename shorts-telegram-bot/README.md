# FerzVideo

Bot Telegram per video verticali con filmati di repertorio e clip da video lunghi. Il rendering avviene su GitHub Actions.

## Generazione

`/genera <argomento>` crea una sceneggiatura divulgativa e ricerche visive specifiche per ogni scena. Il montaggio cerca filmati reali in Wikimedia Commons, filtra i metadati per CC0 o pubblico dominio e seleziona i candidati pertinenti al parlato. Le clip sono mute e vengono alternate durante la narrazione. Non vengono aggiunti loghi o watermark FerzVideo.

`/storia <testo>` mantiene le parole dell'utente e genera le ricerche per le scene. Richiede Gemini anche per la ricerca visiva.

La voce usa Edge TTS e i sottotitoli seguono i confini delle parole. I filmati orizzontali sono conservati su uno sfondo sfocato per mantenere visibile il soggetto. Le clip verticali sono ritagliate al formato 9:16.

Se l'archivio non contiene materiale pertinente con licenza compatibile, il workflow si interrompe e avvisa la chat quando possibile. La verifica automatica usa metadati e può richiedere controllo umano prima della pubblicazione. `credits.json` conserva provenienza e licenza dei filmati nell'artefatto. Il video non contiene crediti sovrapposti.

## Configurazione

Servono i secret Actions `GEMINI_API_KEY` e `TELEGRAM_BOT_TOKEN`. Il webhook Google Apps Script già pubblicato può continuare a usare `generate_short.yml`. I runner Ubuntu standard eseguono FFmpeg e Python nel cloud. Le quote gratuite dipendono dai piani attivi.

Il workflow `clip_youtube.yml` rimane disponibile per le clip di video lunghi. Usa solo contenuti per cui hai i diritti necessari.

## Verifiche

Il workflow di test verifica la gestione delle licenze e delle scene. Sul ramo di sviluppo dedicato esegue anche una ricerca nell'archivio e un rendering completo.

## Controllo qualità delle riprese

Il montaggio usa un ritaglio 9:16 a pieno schermo. Gemini esamina due fotogrammi
per ripresa, valuta la pertinenza e segnala loghi, titoli o watermark visibili.
Il ritaglio segue il soggetto indicato dalla verifica. Se non ci sono riprese
approvate, la generazione si interrompe con una notifica quando possibile.
Il controllo a campione può non rilevare ogni sovrimpressione.

La voce varia ritmo e intonazione per frase. Le pause e i sottotitoli sono
calcolati sulla durata effettiva dell'audio.

È possibile aggiungere il secret Actions facoltativo `PEXELS_API_KEY` per
includere la ricerca Pexels. Senza chiave restano disponibili gli archivi
pubblici. Pexels usa la propria licenza e i dati dell'autore sono in `credits.json`.
