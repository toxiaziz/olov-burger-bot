export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const api = async (method, body) => {
      const r = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${method}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      return r.json();
    };

    if (!env.BOT_TOKEN || !env.WEBHOOK_SECRET) {
      return new Response("BOT_TOKEN yoki WEBHOOK_SECRET qo'shilmagan");
    }

    // Brauzerda bir marta ochiladi: Telegramni shu serverga ulaydi
    if (url.pathname === "/setup") {
      const result = await api("setWebhook", {
        url: url.origin + "/",
        secret_token: env.WEBHOOK_SECRET,
      });
      return new Response(JSON.stringify(result));
    }

    // Faqat Telegramdan kelgan so'rovlar qabul qilinadi
    if (
      request.method !== "POST" ||
      request.headers.get("X-Telegram-Bot-Api-Secret-Token") !== env.WEBHOOK_SECRET
    ) {
      return new Response("Bot serveri ishlayapti");
    }

    const msg = (await request.json()).message;
    if (msg?.text) {
      const javob =
        msg.text === "/start" ? "Salom! Men ishlayapman." : "Siz yozdingiz: " + msg.text;
      await api("sendMessage", { chat_id: msg.chat.id, text: javob });
    }
    return new Response("ok");
  },
};
