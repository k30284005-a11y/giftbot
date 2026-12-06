import asyncio
import logging
from aiogram import Bot, Dispatcher
from telethon import TelegramClient
from telethon.sessions import StringSession
from filelock import FileLock
import config
from market import Market
from history import History
from notifier import Notifier
from sniper import Sniper
from panel import build

async def main():
    if not all((config.API_ID,config.API_HASH,config.PHONE,config.BOT_TOKEN,config.OWNER_ID)):
        raise RuntimeError('.env faylini to‘ldiring')
    config.load()
    client=TelegramClient(StringSession(config.SESSION_STRING) if config.SESSION_STRING else config.SESSION,config.API_ID,config.API_HASH,flood_sleep_threshold=0,request_retries=0,raise_last_call_error=True)
    bot=Bot(config.BOT_TOKEN)
    sniper=None; history=None
    try:
        await client.start(phone=config.PHONE)
        market=Market(client); market.check_schema()
        history=History(); notify=Notifier(bot); sniper=Sniper(market,history,notify)
        stop=asyncio.Event(); timer=asyncio.get_running_loop().call_later(60,stop.set)
        try: sniper.balance=await market.balance(stop)
        except Exception: logging.exception('Boshlang‘ich balans olinmadi')
        finally: timer.cancel()
        dp=Dispatcher(); dp.include_router(build(sniper,history))
        await notify.send('Panel tayyor. /start yuboring.\n'+sniper.status())
        await dp.start_polling(bot,close_bot_session=False,allowed_updates=dp.resolve_used_update_types())
    finally:
        if sniper: await sniper.stop()
        if history: history.db.close()
        await client.disconnect(); await bot.session.close()

if __name__=='__main__':
    logging.basicConfig(level=logging.INFO,format='%(asctime)s %(levelname)s %(message)s',handlers=[logging.StreamHandler(),logging.FileHandler(config.DATA/'bot.log',encoding='utf-8')])
    try:
        with FileLock(str(config.DATA/'app.lock'),timeout=0): asyncio.run(main())
    except KeyboardInterrupt: pass
