# Telegram barber bot

Oddiy Telegram bot: foydalanuvchi zapis qoldiradi, bot esa zakazni guruhga yuboradi.

## Sozlash

1. `requirements.txt` dagi kutubxonalarni o'rnating.
2. `.env.example` nusxasidan `.env` yarating.
3. `.env` ichiga bot token va guruh ID yozing.
4. Botni guruhga qo'shing va unga xabar yuborish huquqini bering.
5. `python main.py` bilan ishga tushiring.

## Env

- `BOT_TOKEN` - BotFather bergan token
- `GROUP_CHAT_ID` - zakaz tushadigan guruh ID si

## Ishlash tartibi

- User `/start` bosadi
- Bot ism, telefon, xizmat, vaqt va izohni oladi
- User tasdiqlaydi
- Zakaz guruhga yuboriladi
