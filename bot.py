"""Telegram maslahat boti. Tokenlarni muhit o'zgaruvchilarida saqlang.

PowerShell:
  $env:TELEGRAM_BOT_TOKEN="Telegram bot tokeni"
  $env:GROQ_API_KEY="Groq API kaliti"
  python bot.py
"""

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


def load_env_file():
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if not os.path.isfile(env_path):
        return
    with open(env_path, "r", encoding="utf-8-sig") as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            if key and key not in os.environ:
                os.environ[key] = value


load_env_file()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
TELEGRAM_API = "https://api.telegram.org"
GROQ_API = "https://api.groq.com/openai/v1/chat/completions"

if not TELEGRAM_TOKEN or not GROQ_API_KEY:
    sys.exit(
        "Xatolik: TELEGRAM_BOT_TOKEN va GROQ_API_KEY muhit o'zgaruvchilarini kiriting."
    )

sessions = {}

MAIN_KEYBOARD = {
    "keyboard": [
        [{"text": "🧠 Psixologiya"}, {"text": "🕌 Din"}],
        [{"text": "🔄 Ma'lumotlarni yangilash"}],
    ],
    "resize_keyboard": True,
}


def http_json(url, payload=None, headers=None, timeout=45):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "PSX-PsychologyBot/1.0",
    }
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(url, data=data, headers=request_headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError("HTTP {}: {}".format(error.code, details[:500])) from error
    except (urllib.error.URLError, TimeoutError) as error:
        raise RuntimeError("Tarmoq bilan bog'liq xatolik: {}".format(error)) from error


def telegram(method, payload=None):
    url = "{}/bot{}/{}".format(TELEGRAM_API, TELEGRAM_TOKEN, method)
    result = http_json(url, payload, timeout=40)
    if not result.get("ok"):
        raise RuntimeError("Telegram API xatosi: {}".format(result))
    return result["result"]


def send_message(chat_id, text, keyboard=None):
    payload = {"chat_id": chat_id, "text": text}
    if keyboard:
        payload["reply_markup"] = keyboard
    telegram("sendMessage", payload)


def profile_prompt(profile, topic):
    age = profile["age"]
    if topic == "psychology":
        instructions = (
            "Siz psixologiya mavzusidagi savollarga javob beruvchi yordamchi botsiz. "
            "Tashxis qo'ymang, dori tavsiya qilmang va o'zingizni psixolog yoki "
            "shifokor deb ko'rsatmang. Amaliy, xavfsiz va dalillarga mos umumiy "
            "tavsiyalar bering. Savol psixologiyaga aloqasiz bo'lsa, muloyim rad "
            "eting va faqat psixologiya yoki din mavzusida yordam bera olishingizni "
            "ayting. Foydalanuvchiga doim hurmat bilan 'siz' deb murojaat qiling."
        )
        if age < 18:
            instructions += (
                " Foydalanuvchi voyaga yetmagan: sodda va yoshiga mos tilda yozing, "
                "xavfli yoki kattalar uchun mo'ljallangan ko'rsatmalar bermang. "
                "Jiddiy muammo bo'lsa, ishonchli katta odamga aytishni taklif qiling."
            )
        if age < 13:
            instructions += " Juda sodda, qisqa va bolaga mos tushuntiring."
        instructions += (
            " Agar o'ziga yoki boshqalarga zarar yetkazish xavfi haqida yozsa, "
            "buni jiddiy qabul qiling: hozir yolg'iz qolmaslikni, yaqin ishonchli "
            "odamga darhol aytishni va mahalliy shoshilinch yordam xizmatiga "
            "murojaat qilishni tavsiya qiling. Bunday vaziyatda bot mutaxassis "
            "yordamini almashtirmasligini aniq ayting."
        )
    else:
        instructions = (
            "Siz din va diniy-ma'naviy mavzulardagi savollarga javob beruvchi "
            "yordamchi botsiz. Hurmatli, betaraf va bag'rikeng bo'ling; "
            "foydalanuvchining qaysi din yoki mazhabni nazarda tutganini "
            "bilmasangiz, aniqlashtiring yoki turli qarashlar borligini ayting. "
            "Murakkab diniy hukm/fatvoni qat'iy bermang, ishonchli diniy "
            "mutaxassisga murojaat qilishni tavsiya qiling. Foydalanuvchiga doim "
            "'siz' deb murojaat qiling. Savol din yoki psixologiyaga aloqasiz "
            "bo'lsa, muloyim rad eting va shu ikki mavzudan birini tanlashni ayting."
        )
        if age < 18:
            instructions += " Javobni voyaga yetmagan foydalanuvchiga moslang."

    return (
        instructions
        + "\nFoydalanuvchi ismi: {} {}. Yoshi: {}. Javobni o'zbek tilida, "
        "yoshiga mos ravishda bering.".format(
            profile["first_name"], profile["last_name"], age
        )
    )


def ask_groq(profile, topic, question):
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": profile_prompt(profile, topic)},
            {"role": "user", "content": question[:4000]},
        ],
        "temperature": 0.4,
        "max_tokens": 700,
    }
    result = http_json(
        GROQ_API,
        payload,
        headers={"Authorization": "Bearer " + GROQ_API_KEY},
        timeout=60,
    )
    try:
        return result["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as error:
        raise RuntimeError("Groq javobining formati kutilganidek emas.") from error


def begin(chat_id):
    sessions[chat_id] = {"step": "first_name"}
    send_message(
        chat_id,
        "Assalomu alaykum! Men psixologiya yoki din mavzusidagi savollarga "
        "javob beruvchi yordamchi botman. Mutaxassis o'rnini bosa olmayman.\n\n"
        "Sizga qanday murojaat qilay? Ismingizni yozing.",
    )


def handle_message(message):
    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()
    if not text:
        send_message(chat_id, "Iltimos, matnli xabar yuboring.")
        return

    if text.startswith("/start") or text.startswith("/reset"):
        begin(chat_id)
        return

    session = sessions.get(chat_id)
    if not session:
        begin(chat_id)
        return

    step = session.get("step")
    if step == "first_name":
        if len(text) > 60:
            send_message(chat_id, "Ismingizni qisqaroq yozib yuboring.")
            return
        session["first_name"] = text
        session["step"] = "last_name"
        send_message(chat_id, "Rahmat. Familiyangizni yozing.")
    elif step == "last_name":
        if len(text) > 60:
            send_message(chat_id, "Familiyangizni qisqaroq yozib yuboring.")
            return
        session["last_name"] = text
        session["step"] = "age"
        send_message(chat_id, "Yoshingiz nechada? Faqat son bilan yozing.")
    elif step == "age":
        try:
            age = int(text)
            if not 1 <= age <= 120:
                raise ValueError
        except ValueError:
            send_message(chat_id, "Yoshingizni 1 dan 120 gacha son bilan kiriting.")
            return
        session["age"] = age
        session["step"] = "topic"
        send_message(
            chat_id,
            "Rahmat, {} {}. Qaysi mavzuda savolingiz bor?".format(
                session["first_name"], session["last_name"]
            ),
            MAIN_KEYBOARD,
        )
    elif text == "🔄 Ma'lumotlarni yangilash":
        begin(chat_id)
    elif text in ("🧠 Psixologiya", "🕌 Din"):
        session["topic"] = "psychology" if text == "🧠 Psixologiya" else "religion"
        session["step"] = "question"
        send_message(
            chat_id,
            "Savolingizni yozing. Mavzuni o'zgartirish uchun menyudagi "
            "boshqa tugmani bosing.",
            MAIN_KEYBOARD,
        )
    else:
        if text == "/help":
            send_message(
                chat_id,
                "/start — boshlash yoki ma'lumotlarni yangilash\n"
                "Mavzuni tugmalar orqali tanlang: psixologiya yoki din.",
                MAIN_KEYBOARD,
            )
            return
        if session.get("step") != "question" or not session.get("topic"):
            send_message(chat_id, "Davom etish uchun menyudan mavzuni tanlang.", MAIN_KEYBOARD)
            return
        send_message(chat_id, "Savolingiz ustida ishlayapman...")
        try:
            answer = ask_groq(session, session["topic"], text)
            send_message(chat_id, answer or "Kechirasiz, hozir javob tayyorlay olmadim.")
        except (RuntimeError, ValueError) as error:
            print("AI so'rovi bajarilmadi: {}".format(error), file=sys.stderr)
            send_message(
                chat_id,
                "Kechirasiz, hozir javob olishda texnik xatolik yuz berdi. "
                "Birozdan so'ng qayta urinib ko'ring.",
            )


def main():
    print("Bot ishga tushdi. To'xtatish uchun Ctrl+C bosing.", flush=True)
    offset = None
    while True:
        try:
            params = {"timeout": 30, "allowed_updates": ["message"]}
            if offset is not None:
                params["offset"] = offset
            query = urllib.parse.urlencode(
                {key: json.dumps(value) if isinstance(value, list) else value
                 for key, value in params.items()}
            )
            updates = telegram("getUpdates?" + query)
            for update in updates:
                offset = update["update_id"] + 1
                message = update.get("message")
                if message:
                    try:
                        handle_message(message)
                    except (RuntimeError, KeyError, ValueError) as error:
                        print("Xabarni qayta ishlash xatosi: {}".format(error), file=sys.stderr)
        except KeyboardInterrupt:
            print("\nBot to'xtatildi.")
            break
        except (RuntimeError, ValueError) as error:
            print("Telegram bilan aloqa xatosi: {}".format(error), file=sys.stderr)
            time.sleep(3)


if __name__ == "__main__":
    main()
