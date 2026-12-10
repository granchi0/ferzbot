/**
 * Google Apps Script: Webhook Telegram -> GitHub Actions (workflow_dispatch)
 * 100% gratuito, senza PC acceso né server esterni.
 */

const CONFIG = {
  TELEGRAM_BOT_TOKEN: "INCOLLA_QUI_IL_TOKEN_TELEGRAM",
  GITHUB_TOKEN: "INCOLLA_QUI_IL_TUO_GITHUB_PAT",
  GITHUB_REPO: "tuo-utente/shorts-telegram-bot",
  GITHUB_WORKFLOW_ID: "generate_short.yml",
  GITHUB_REF: "main",
  DEFAULT_VOICE: "it-IT-DiegoNeural",
  // Opzionale: inserisci il tuo User ID Telegram (es. [123456789]) per bloccare estranei
  ALLOWED_USER_IDS: [],
  // Incolla qui l'URL della Web App dopo il primo Deploy, poi esegui setTelegramWebhook()
  WEB_APP_URL: "https://script.google.com/macros/s/.../exec",
};

function doPost(e) {
  try {
    if (!e || !e.postData || !e.postData.contents) {
      return ContentService.createTextOutput("OK");
    }

    const update = JSON.parse(e.postData.contents);
    const message = update.message;
    if (!message || !message.text) {
      return ContentService.createTextOutput("OK");
    }

    const chatId = message.chat.id;
    const userId = message.from ? message.from.id : null;
    const text = message.text.trim();

    if (
      CONFIG.ALLOWED_USER_IDS.length > 0 &&
      CONFIG.ALLOWED_USER_IDS.indexOf(userId) === -1
    ) {
      return ContentService.createTextOutput("OK");
    }

    if (text.startsWith("/start") || text.startsWith("/help")) {
      sendTelegramMessage(
        chatId,
        "Ciao! Genero YouTube Shorts (gameplay + voce + sottotitoli) su GitHub Actions.\n\n" +
          "Comandi:\n" +
          "/genera <argomento> - Crea una storia AI e monta il video\n" +
          "/storia <testo> - Usa il tuo testo esatto\n\n" +
          "Esempio: /genera un fatto assurdo sui polpi"
      );
      return ContentService.createTextOutput("OK");
    }

    if (text.startsWith("/genera")) {
      const topic = text.replace(/^\/genera(@\w+)?\s*/i, "").trim();
      if (!topic) {
        sendTelegramMessage(
          chatId,
          "Scrivi un argomento dopo /genera.\nEsempio: /genera curiosità sullo spazio"
        );
        return ContentService.createTextOutput("OK");
      }

      sendTelegramMessage(
        chatId,
        `Avvio il rendering su GitHub Actions per:\n"${topic}"\n\nTi invierò il video qui appena è pronto (1-2 minuti)!`
      );
      triggerGitHubAction(chatId, topic, "");
      return ContentService.createTextOutput("OK");
    }

    if (text.startsWith("/storia")) {
      const customScript = text.replace(/^\/storia(@\w+)?\s*/i, "").trim();
      if (!customScript) {
        sendTelegramMessage(chatId, "Incolla il testo della storia dopo /storia.");
        return ContentService.createTextOutput("OK");
      }

      sendTelegramMessage(
        chatId,
        "Avvio il rendering su GitHub Actions con il tuo testo!\nTi invierò il video qui appena è pronto."
      );
      triggerGitHubAction(chatId, "", customScript);
      return ContentService.createTextOutput("OK");
    }

    sendTelegramMessage(chatId, "Usa /genera <argomento> oppure /storia <testo>.");
  } catch (err) {
    Logger.log("Errore doPost: " + err);
  }

  return ContentService.createTextOutput("OK");
}

function triggerGitHubAction(chatId, topic, customScript) {
  const url =
    `https://api.github.com/repos/${CONFIG.GITHUB_REPO}` +
    `/actions/workflows/${CONFIG.GITHUB_WORKFLOW_ID}/dispatches`;

  const payload = {
    ref: CONFIG.GITHUB_REF,
    inputs: {
      topic: topic || "una curiosità assurda ma vera",
      custom_script: customScript || "",
      voice: CONFIG.DEFAULT_VOICE,
      chat_id: String(chatId),
    },
  };

  const resp = UrlFetchApp.fetch(url, {
    method: "post",
    contentType: "application/json",
    headers: {
      Authorization: "Bearer " + CONFIG.GITHUB_TOKEN,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
    },
    payload: JSON.stringify(payload),
    muteHttpExceptions: true,
  });

  const code = resp.getResponseCode();
  if (code < 200 || code >= 300) {
    sendTelegramMessage(
      chatId,
      `Errore GitHub Actions (${code}): ${resp.getContentText()}`
    );
  }
}

function sendTelegramMessage(chatId, text) {
  const url = `https://api.telegram.org/bot${CONFIG.TELEGRAM_BOT_TOKEN}/sendMessage`;
  UrlFetchApp.fetch(url, {
    method: "post",
    contentType: "application/json",
    payload: JSON.stringify({
      chat_id: chatId,
      text: text,
    }),
    muteHttpExceptions: true,
  });
}

/**
 * Esegui questa funzione UNA VOLTA dall'editor di Google Apps Script
 * dopo aver fatto il Deploy come Web App e aver incollato WEB_APP_URL.
 */
function setTelegramWebhook() {
  const url =
    `https://api.telegram.org/bot${CONFIG.TELEGRAM_BOT_TOKEN}/setWebhook` +
    `?url=${encodeURIComponent(CONFIG.WEB_APP_URL)}`;
  const resp = UrlFetchApp.fetch(url, { muteHttpExceptions: true });
  Logger.log(resp.getContentText());
}
