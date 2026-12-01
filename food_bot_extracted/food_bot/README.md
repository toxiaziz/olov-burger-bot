# Food Delivery Telegram bot

Loyiha asosiy papkasidan `python bot.py` buyrug‘i to‘liq Telegram buyurtma botini
ishga tushiradi. Token `food_bot_extracted/food_bot/.env` faylidan olinadi.
Yoki quyidagi ko‘rsatma bo‘yicha `food_bot` papkasidan bevosita ishga tushiring.

## Ishga tushirish (Windows)
1. python.org dan Python 3.11 yoki yangisini o'rnating ("Add python.exe to PATH").
2. ZIP faylni oching, `food_bot` papkasiga kiring, manzil qatoriga `cmd` yozib Enter bosing.
3. `python -m pip install -r requirements.txt`
4. `notepad .env` -> BOT_TOKEN ga @BotFather tokenini yozing va saqlang.
5. `python main.py`
6. Botga `/id` yuboring, chiqqan raqamni `.env` dagi ADMIN_ID ga yozing.
7. Botni to'xtatib (Ctrl+C), qayta `python main.py`. Admin panel: `/admin`.

Linux/Mac: `python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && python main.py`

## Eslatma
- Narxlar namunaviy. Menyu uchun mos mahsulot rasmlari `images/` papkasida; mos rasm topilmagan mahsulot rasm o‘rniga matn bilan ko‘rsatiladi. Admin paneldan rasm yuklab almashtirish mumkin.
- Operator, telefon, filial va ish vaqti `.env` faylida.
- Ma'lumotlar `food.db` faylida: uni o'chirmang, nusxasini saqlab turing.
- Bot qayta ishga tushsa, faqat yarim qolgan buyurtma anketasi bekor bo'ladi.
- Doimiy ishlashi uchun VPS kerak. `worker.js` faqat webhook namuna-kodi, to‘liq buyurtma botini ishga tushirmaydi. Python polling botini Worker webhook’i bilan bir vaqtda ishlatmang.
- Online to'lov (Click/Payme) qo'shilmagan: to'lov kuryerga qilinadi.
