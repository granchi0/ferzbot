# FerzVideo

Bot Telegram per video verticali illustrati e clip da video lunghi. Il rendering avviene sui runner GitHub Actions. Il PC può rimanere spento.

## Video illustrati

Il workflow `.github/workflows/generate_short.yml` genera una sceneggiatura a scene con Gemini, recupera quando disponibili brevi estratti da Wikipedia in italiano e prepara uno storyboard. Le illustrazioni vettoriali sono disegnate dal programma con Pillow, animate con movimenti di camera, elementi in movimento e transizioni, poi montate con FFmpeg. Il formato finale è 720 × 1280 a 24 fps.

La voce usa Edge TTS con ritmo leggermente rallentato. I sottotitoli seguono i confini delle parole restituiti dal servizio. Se i confini mancano, i tempi sono stimati sulla durata della scena. Le etichette delle scene e le immagini sono illustrative. Il file `storyboard.json` nell'artefatto contiene testo, motivi e riferimenti consultati. Gli estratti sono contesto per il modello e richiedono comunque verifica editoriale.

## Uso

- `/genera <argomento>` crea una storia divulgativa illustrata.
- `/storia <testo>` mantiene le parole fornite e le divide in scene. Il limite è 180 parole.
- Il workflow `clip_youtube.yml` continua a produrre clip da video lunghi tramite dispatch manuale o integrazione esistente.

Il bot può continuare a usare il webhook Google Apps Script già configurato. La cartella `gas` è un esempio e non aggiorna automaticamente lo script pubblicato. Il workflow accetta gli stessi input di prima, inclusi `voice` e `chat_id`. La voce predefinita è `it-IT-DiegoNeural`. È possibile scegliere un'altra voce supportata tramite l'input del workflow.

## Servizi e costi

- GitHub Actions usa runner standard Ubuntu. I repository pubblici hanno uso gratuito dei runner standard. Per quelli privati valgono le quote del piano e i limiti di fatturazione. Gli artefatti sono conservati per tre giorni e consumano spazio.
- Gemini usa `gemini-3.5-flash-lite` per impostazione predefinita. Il piano gratuito ha quote per progetto. Si può cambiare modello tramite la variabile d'ambiente `GEMINI_MODEL` nel workflow. Verificare che il progetto AI Studio sia sul livello gratuito.
- Edge TTS dipende da un servizio online esterno e può subire interruzioni o cambiamenti. Non è garantita una voce indistinguibile da una registrazione umana.
- Non sono richiesti servizi di generazione video a pagamento. Le illustrazioni hanno uno stile grafico vettoriale, con un insieme finito di soggetti.

## Configurazione esistente

I secret Actions necessari sono `GEMINI_API_KEY` e `TELEGRAM_BOT_TOKEN`. Il primo non serve per `/storia`. Il workflow nella radice del repository è quello attivo su GitHub. La copia annidata in `shorts-telegram-bot/.github` non viene eseguita da GitHub.

I test della pipeline illustrata sono eseguiti dal workflow `test_illustrated.yml`, su runner cloud. Per generare clip da video di terzi, usare contenuti per cui si dispone dei diritti necessari.
