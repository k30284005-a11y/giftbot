import asyncio
import config
from telethon import TelegramClient
from telethon.sessions import StringSession

async def main():
    client = TelegramClient(StringSession(), config.API_ID, config.API_HASH)
    await client.start(phone=config.PHONE)
    print("\nSESSION_STRING (Railway Variables ga qo'ying, HECH KIMGA BERMANG):\n")
    print(client.session.save())
    await client.disconnect()

asyncio.run(main())
