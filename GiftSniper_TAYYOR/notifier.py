import logging
from config import OWNER_ID

class Notifier:
    def __init__(self, bot): self.bot = bot
    async def send(self, text):
        logging.info('%s', text)
        try: await self.bot.send_message(OWNER_ID, text[:4000])
        except Exception: logging.exception('Panelga xabar yuborilmadi')
