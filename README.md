# PSX maslahat boti

Telegram boti psixologiya va din mavzularidagi savollarga Groq AI orqali javob beradi.

## Ishga tushirish

Python 3 o'rnating va loyiha papkasida `.env` fayl yarating:

```env
TELEGRAM_BOT_TOKEN=Telegram_BotFather_tokeni
GROQ_API_KEY=Groq_API_kaliti
```

Botni ishga tushiring:

```powershell
python .\bot.py
```

## Render sozlamalari

- Build Command: `pip install -r requirements.txt`
- Start Command: `python bot.py`
- Environment Variables: `TELEGRAM_BOT_TOKEN` va `GROQ_API_KEY`

`.env` maxfiy kalitlarni saqlaydi va Git orqali yuborilmaydi. Serverga joylaganda ham
tokenlarni serverning environment variables/secrets sozlamalarida kiriting; repoga
qo'shmang.
