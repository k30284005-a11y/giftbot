from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import config
import asyncio
import json

class Edit(StatesGroup):
    value = State()

def kb(rows):
    # Telegram Bot API ranglari: yashil, qizil va ko‘k.
    def button(t, d):
        if d in ('on', 'confirm_live', 'edit:add'):
            style = 'success'
        elif d in ('off', 'edit:remove') or t == 'Bekor':
            style = 'danger'
        else:
            style = 'primary'
        return InlineKeyboardButton(text=t, callback_data=d, style=style)
    return InlineKeyboardMarkup(inline_keyboard=[[button(t,d) for t,d in row] for row in rows])

HOME=kb([[('▶️ Yoqish','on'),('⏹ O‘chirish','off')],[('⚙️ Sozlamalar','settings')],[('📊 Holat','status'),('🧾 Tarix','history')]])
BACK=kb([[('⬅️ Menyu','home')]])
LABELS={'interval':'Tekshirish oralig‘i (soniya)','hours':'Ish vaqti (soat)','budget':'MAX_SARF','limit':'MAX_SOTIB_OLISH_SONI','add':'Kolleksiya qo‘shish','remove':'Kolleksiya o‘chirish','price':'Maksimal narx','filter':'Model/fon/pattern/raqam filtri'}
PROMPTS={'hours':'Ish vaqti soatda (0 — cheksiz 24/7 ishlash, masalan: 0 yoki 12)','add':'Gift ID, narx va nomni | bilan ajrating. Masalan: 123456789 | 500 | Lol Pop','remove':'Kolleksiya ID sini yuboring','price':'ID va narx: 123456789 | 500','filter':'ID | JSON. Masalan: 123456789 | {"model": ["Blue"], "max_num": 1000}. Bo‘sh ro‘yxat — filtr yo‘q.'}

def build(sniper, history):
    router=Router()
    # Faqat egasi va faqat shaxsiy chat: FSM ham shu filtr ostida.
    router.message.filter(F.from_user.id == config.OWNER_ID, F.chat.type == 'private')
    router.callback_query.filter(F.from_user.id == config.OWNER_ID, F.message.chat.type == 'private')
    lock=asyncio.Lock()
    def settings_text(s):
        cols='\n'.join(f'{k}: {v.get("name",k)} — {v["max_price"]} Stars' for k,v in s['collections'].items()) or 'Kolleksiya yo‘q'
        hrs='Cheksiz (24/7)' if s['hours']==0 else f'{s["hours"]} soat'
        return f'⚙️ Sozlamalar\nRejim: {"TEST" if s["test"] else "HAQIQIY"}\nInterval: {s["interval"]} s\nVaqt: {hrs}\nSarf: {s["budget"]}\nXarid soni: {s["limit"]}\n\n{cols}'
    def settings_kb():
        return kb([[(v,'edit:'+k)] for k,v in LABELS.items()]+[[('🔎 Gift ID katalogi','catalog')],[('🧪 TEST / HAQIQIY','mode')],[('⬅️ Orqaga','home')]])
    @router.message(CommandStart())
    async def start(m,state:FSMContext):
        await state.clear(); await m.answer('🎁 GiftSniper PRO V5\n'+sniper.status(),reply_markup=HOME)
    @router.message(Command('cancel'))
    async def cancel(m,state:FSMContext):
        await state.clear(); await m.answer('Bekor qilindi',reply_markup=HOME)
    @router.callback_query(F.data != "confirm_live")
    async def callback(q,state:FSMContext):
        await q.answer()
        await state.clear()
        d=q.data
        async with lock:
            s=config.load()
            if d=='home': await q.message.answer('Asosiy menyu',reply_markup=HOME)
            elif d=='on': await q.message.answer(sniper.start(s),reply_markup=HOME)
            elif d=='off':
                await sniper.stop(); await q.message.answer('O‘chirildi',reply_markup=HOME)
            elif d=='status': await q.message.answer(sniper.status(),reply_markup=BACK)
            elif d=='history':
                rows=history.recent(); txt='\n'.join(f'{date} | {g} | {p} ⭐ | {st}' for g,p,st,date in rows)
                await q.message.answer(txt or 'Tarix bo‘sh',reply_markup=BACK)
            elif d=='settings': await q.message.answer(settings_text(s)[:4000],reply_markup=settings_kb())
            elif d=='catalog':
                if sniper.running: return await q.message.answer('Avval sniperni o‘chiring',reply_markup=BACK)
                stop=asyncio.Event(); timer=asyncio.get_running_loop().call_later(60,stop.set)
                try:
                    gifts=await sniper.market.catalog(stop)
                    txt='\n'.join(f'{g.id} — {getattr(g,"title",None) or "nomi yo‘q"}' for g in gifts if getattr(g,'availability_resale',None)) or 'Katalogda resale mavjud emas'
                    for i in range(0,len(txt),3500): await q.message.answer(txt[i:i+3500])
                except Exception as e: await q.message.answer(f'Katalog xatosi: {type(e).__name__}')
                finally: timer.cancel()
            elif d=='mode':
                if sniper.running: return await q.message.answer('Avval sniperni o‘chiring',reply_markup=BACK)
                if s['test']:
                    await q.message.answer('Ishonchingiz komilmi? Haqiqiy Stars sarflanadi.',reply_markup=kb([[('Tasdiqlayman','confirm_live'),('Bekor','settings')]]))
                    await state.update_data(confirm=True)
                    # Tasdiq faqat joriy menyu so‘rovi orqali beriladi.
                    await state.set_state(Edit.value)
                else:
                    s['test']=True; config.save(s); await q.message.answer('TEST yoqildi',reply_markup=settings_kb())
            elif d.startswith('edit:'):
                if sniper.running: return await q.message.answer('Avval sniperni o‘chiring',reply_markup=BACK)
                k=d.split(':',1)[1]
                if k not in LABELS: return
                await state.set_state(Edit.value); await state.update_data(key=k)
                await q.message.answer(PROMPTS.get(k,LABELS[k]+' qiymatini yuboring')+'\n/cancel — bekor qilish')
    # Alohida tasdiq handleri umumiy callbackdan oldin ro‘yxatdan o‘tadi.
    async def confirm(q,state:FSMContext):
        await q.answer()
        async with lock:
            data=await state.get_data(); await state.clear()
            if sniper.running or not data.get('confirm'): return await q.message.answer('Tasdiq eskirgan. Menyudan qayta tanlang.',reply_markup=HOME)
            s=config.load(); s['test']=False; config.save(s)
            await q.message.answer('HAQIQIY rejim yoqildi. Yoqish bosilmaguncha xarid qilinmaydi.',reply_markup=HOME)
    router.callback_query.register(confirm,F.data=='confirm_live')
    @router.message(Edit.value,F.text)
    async def edit(m,state:FSMContext):
        async with lock:
            if sniper.running: await state.clear(); return await m.answer('Avval o‘chiring',reply_markup=HOME)
            k=(await state.get_data()).get('key'); s=config.load(); t=m.text.strip()
            try:
                if k in ('interval','hours'): s[k]=float(t)
                elif k in ('budget','limit'): s[k]=int(t)
                elif k=='add':
                    gid,price,name=[x.strip() for x in t.split('|',2)]; s['collections'][gid]={'name':name,'max_price':int(price)}
                elif k=='remove': del s['collections'][t]
                elif k=='price':
                    gid,p=[x.strip() for x in t.split('|',1)]; s['collections'][gid]['max_price']=int(p)
                elif k=='filter':
                    gid,raw=[x.strip() for x in t.split('|',1)]; obj=json.loads(raw)
                    if not isinstance(obj,dict) or set(obj)-{'model','backdrop','pattern','max_num'}: raise ValueError('Filtr noto‘g‘ri')
                    for a,v in obj.items():
                        if a=='max_num':
                            if v is not None and (type(v) is not int or v<=0): raise ValueError('Raqam noto‘g‘ri')
                        elif not isinstance(v,list) or not all(isinstance(x,str) for x in v): raise ValueError('Nomlar ro‘yxati kerak')
                    s['collections'][gid].update(obj)
                else: raise ValueError('Menyudan sozlamani tanlang')
                config.save(s)
            except (ValueError,KeyError,TypeError) as e: return await m.answer(f'Qiymat noto‘g‘ri: {e}\nQayta yuboring yoki /cancel')
            await state.clear(); await m.answer(settings_text(s)[:4000],reply_markup=settings_kb())
    return router
