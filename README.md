# Designer Order Management Bot

Ushbu bot dizaynerlar uchun buyurtmalarni avtomatlashtirilgan holda boshqarishga yordam beradi.

## O'rnatish tartibi:

1.  **Pythonni o'rnating:** Kompyuteringizda Python o'rnatilgan bo'lishi kerak.
2.  **Kutubxonalarni o'rnating:**
    ```bash
    pip install pyrogram tgcrypto apscheduler
    ```
3.  **Config faylini to'ldiring:** `config.py` fayliga o'zingizning ma'lumotlaringizni yozing:
    -   `API_ID` va `API_HASH`: [my.telegram.org](https://my.telegram.org) dan olingan.
    -   `BOT_TOKEN`: @BotFather dan olingan.
    -   `WORK_GROUP_ID`: Bot ishlaydigan guruh ID si. (Buni aniqlash uchun botni guruhga qo'shib `/id` deb yozing).
    -   `TOPIC_ID`lar: Har bir topikning ID sini guruh sozlamalaridan yoki xabar yuborish orqali aniqlang.

4.  **Botni ishga tushiring:**
    ```bash
    python main.py
    ```

## Botning ishlash jarayoni:

1.  **Lidlar:** Siz a'zo bo'lgan barcha guruhlarda "logo", "dizayn" kabi so'zlar yozilsa, bot ularni ushlab "Lidlar" topigiga tashlaydi.
2.  **Tasdiqlash:** "Tasdiqlash" tugmasini bossangiz, buyurtma 2-topikka o'tadi.
3.  **Hisob-kitob:** Ish bitgach, botga summa yuborasiz (masalan: `summa_500000_1`) va u hisobga olinadi.
4.  **Statistika:** Botga `/stats` buyrug'ini yuborib, qancha daromad qilganingizni ko'rishingiz mumkin.
5.  **Eslatmalar:** Har kuni soat 10:00 da bot tugatilmagan buyurtmalar haqida eslatma yuboradi.

## Diqqat:
Bot birinchi marta ishga tushganda, terminalda (qora oynada) telefon raqamingizni so'raydi. Bu sizning profilingizga "User Session" sifatida kirish uchun kerak. Kod kelgandan so'ng uni terminalga kiritasiz. Shundan so'ng `designer_user.session` fayli yaratiladi va bot keyingi safar kod so'ramaydi.
