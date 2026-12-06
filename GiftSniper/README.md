# GiftSniper PRO
Python 3.10+ (3.11/3.12 tavsiya). Windows/Linux. Telegram userbot va panel bitta jarayonda.

## O‘rnatish
1. https://my.telegram.org/apps orqali API_ID va API_HASH oling.
2. Telegram @BotFather orqali /newbot bilan BOT_TOKEN oling. Panel botiga /start yuboring.
3. OWNER_ID — o‘zingizning raqamli Telegram user ID. Uni o‘zingiz ishonadigan ID vositasidan oling.
4. Windows PowerShell: `py -3.12 -m venv .venv`, `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`, `Copy-Item .env.example .env`.
   Linux: `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt`, `cp .env.example .env`.
5. .env faylini to‘ldiring. Windows: `.\.venv\Scripts\python.exe main.py`; Linux: `.venv/bin/python main.py`.
6. Birinchi kirishda Telegram kodi va 2FA paroli so‘ralishi mumkin. Ularni faqat mahalliy terminalga kiriting.
7. Panelda /start → Sozlamalar → Gift ID katalogi. ID, maksimal narx, nom orqali kolleksiya qo‘shing. Katalogda nom berilmasa ID ni Telegram API ma’lumotlari bilan aniqlang; taxminiy ID ishlatmang.
8. TEST rejimida Yoqish. Xabarlarni tekshiring. O‘chirish → TEST/HAQIQIY → Tasdiqlayman → Yoqish haqiqiy xaridni boshlaydi.

## Eslatmalar
- Sozlamalar faqat sniper o‘chirilganda o‘zgaradi. Har seans limitlari qayta boshlanadi. TEST standart; tanlangan rejim saqlanadi.
- Har kolleksiya uchun eng ko‘pi bilan 150 listing ko‘riladi. Interval har kolleksiyadan keyin qo‘llanadi. Stars narxi kasrli yoki noma’lum bo‘lsa o‘tkaziladi. TON ishlatilmaydi.
- Tarixda pending/unknown bo‘lsa yangi haqiqiy seans bloklanadi. Telegram xarid tarixini tekshirmasdan DB ni o‘chirmang yoki statusni almashtirmang.
- Sessiya, token va .env faylini hech kimga yubormang. Bot akkaunt cheklovlaridan to‘liq himoya kafolatlanmaydi. FloodWait bajariladi. Kompyuter o‘chiq bo‘lsa panel ishlamaydi.
- Rasmiy sxema: https://core.telegram.org/method/payments.getResaleStarGifts ; https://core.telegram.org/constructor/inputInvoiceStarGiftResale ; https://core.telegram.org/method/payments.sendStarsForm . Mahalliy TL imzolari startup vaqtida tekshiriladi.
- Jonli Telegram sinovi o‘tkazilmagan; haqiqiy xaridga o‘tishdan oldin TEST ishlating. Xato chiqsa bot.log dan maxfiy ma’lumotlarni olib tashlab, xato matnini yuboring.


## V2
Tugmalar rangli: success, danger, primary. Telegram yangilangan klienti kerak. max_num chegarasi ham kiradi. To‘lov va quote oldidagi jitter qisqartirildi, FloodWait saqlandi. Narx o‘zgarganda qayta kuzatish mumkin, takroriy bekor xabari cheklangan. Kolleksiyalar orasidagi interval va noaniq yoki bazaga yozilgan xaridlarni takrorlamaslik saqlandi. Jonli Telegram sinovi o‘tkazilmagan.


## V3 tezlik diagnostikasi
TEST rejimida har bir kolleksiya uchun 3 sahifagacha barcha yangi mos giftlar birlashtirib yuboriladi. Terminalda so‘rovlar va ishlov davomiyligi, ko‘rilgan eng arzon narx va listing soni chiqadi. Haqiqiy rejimda birinchi mos gift bo‘yicha xarid oqimi va xavfsizlik limitlari o‘zgarishsiz. So‘rov intervali va FloodWait saqlangan. Tezlik tarmoq va sahifalar soniga bog‘liq.

## V4
Xarid oldidagi balans va marketplace sahifasi so‘rovlarida jitter 0.05–0.15 soniya. Balans tekshiruvi, narx tasdiqlash, kamida 2 soniyalik kolleksiya intervali, FloodWait va xarajat limitlari saqlandi. Seans boshidagi va xariddan keyingi balans so‘rovi o‘zgarmadi. Panel nomi V4. Jonli xarid sinovi o‘tkazilmagan.
