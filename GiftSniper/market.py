import asyncio
import inspect
import logging
import random
import time
from telethon import functions, types, errors

class Stopped(Exception): pass
class UncertainPayment(Exception): pass

class _ScanSlot:
    def __init__(self, client):
        self.client = client
        self.turn_lock = asyncio.Lock()
        self.last_sent = 0.0
        self.cooldown_until = 0.0
        # Telegram 1 ta akkauntga minutiga ~25-30 ta resale so'rov ruxsat beradi (~2.2 s oraliq).
        # Shu me'yorda yursa 6 s va 24 s lik FloodWait blokiga umuman tushmaydi.
        self.gap = 2.20
        self.ok_streak = 0
        self.pending = 0

    def next_free(self):
        return max(self.last_sent + self.gap, self.cooldown_until)

    def eta(self, now):
        return max(now, self.next_free()) + self.pending * self.gap

class Market:
    def __init__(self, client, extra_clients=None):
        self.client = client
        all_clients = [client] + [c for c in (extra_clients or []) if c is not client]
        self.slots = [_ScanSlot(c) for c in all_clients]
        self._has_stars_only = 'stars_only' in inspect.signature(functions.payments.GetResaleStarGiftsRequest).parameters

    def check_schema(self):
        # O‘rnatilgan TL sxemasini tekshirish: mos bo‘lmasa ishni boshlamaymiz.
        for cls, fields in [(functions.payments.GetResaleStarGiftsRequest, ('gift_id','offset','limit','sort_by_price')), (functions.payments.GetStarsStatusRequest, ('peer',)), (types.InputInvoiceStarGiftResale, ('slug','to_id')), (functions.payments.GetPaymentFormRequest, ('invoice',)), (functions.payments.SendStarsFormRequest, ('form_id','invoice'))]:
            if not set(fields) <= set(inspect.signature(cls).parameters): raise RuntimeError(f'TL sxema mos emas: {cls.__name__}')

    async def _wait_until(self, target, stop):
        delay = target - time.monotonic()
        if delay > 0:
            try:
                await asyncio.wait_for(stop.wait(), delay)
                raise Stopped()
            except asyncio.TimeoutError:
                pass

    async def wait_ready(self, stop):
        # Keyingi siklni boshlashdan oldin kamida bitta sessiya tayyor bo'lishini kutish
        while not stop.is_set():
            earliest = min(s.next_free() for s in self.slots)
            if earliest <= time.monotonic():
                return
            await self._wait_until(earliest, stop)
        raise Stopped()

    async def _ensure_connected(self, cli):
        if hasattr(cli, 'is_connected') and not cli.is_connected():
            await cli.connect()

    async def _scan_call(self, request, stop, timeout=5):
        while not stop.is_set():
            now = time.monotonic()
            slot = min(self.slots, key=lambda s: s.eta(now))
            slot.pending += 1
            try:
                async with slot.turn_lock:
                    while True:
                        if stop.is_set(): raise Stopped()
                        target = max(time.monotonic(), slot.last_sent + slot.gap, slot.cooldown_until)
                        if target <= time.monotonic():
                            slot.last_sent = time.monotonic()
                            break
                        await self._wait_until(target, stop)
            finally:
                slot.pending -= 1
            if stop.is_set(): raise Stopped()
            try:
                await self._ensure_connected(slot.client)
                res = await asyncio.wait_for(slot.client(request), timeout)
                slot.ok_streak += 1
                if slot.ok_streak >= 60 and slot.gap > 2.10:
                    slot.gap = max(2.10, round(slot.gap - 0.05, 2))
                    slot.ok_streak = 0
                return res
            except errors.FloodWaitError as e:
                until = time.monotonic() + e.seconds + random.uniform(0.15, 0.35)
                slot.cooldown_until = max(slot.cooldown_until, until)
                step = 0.30 if e.seconds >= 10 else 0.15
                slot.gap = min(3.50, round(slot.gap + step, 2))
                slot.ok_streak = 0
                logging.warning('Telegram cheklovi (%s s): skan oralig‘i %.2f s ga moslashtirildi', e.seconds, slot.gap)
                continue
        raise Stopped()

    async def call(self, request, stop, payment=False, urgent=False, fast=False, timeout=30):
        while not stop.is_set():
            try:
                if not payment and not urgent:
                    await self._wait_until(time.monotonic() + (random.uniform(.08,.18) if fast else random.uniform(.25,.5)), stop)
                if stop.is_set(): raise Stopped()
                await self._ensure_connected(self.client)
                return await asyncio.wait_for(self.client(request), timeout)
            except errors.FloodWaitError as e:
                if payment: raise UncertainPayment(f'FloodWait_{e.seconds}s') from e
                await self._wait_until(time.monotonic() + e.seconds + random.uniform(0.15, 0.35), stop)
            except Stopped:
                raise
            except (OSError, asyncio.TimeoutError, errors.RPCError) as e:
                if payment: raise UncertainPayment(type(e).__name__) from e
                raise
        raise Stopped()

    async def balance(self, stop, fast=False):
        r = await self.call(functions.payments.GetStarsStatusRequest(peer=types.InputPeerSelf()), stop, fast=fast)
        return r.balance.amount

    async def catalog(self, stop):
        r = await self.call(functions.payments.GetStarGiftsRequest(hash=0), stop)
        return r.gifts

    async def page(self, gid, offset, stop):
        cls = functions.payments.GetResaleStarGiftsRequest
        kw = dict(gift_id=int(gid), offset=offset, limit=10, sort_by_price=True)
        if self._has_stars_only: kw['stars_only'] = True
        return await self._scan_call(cls(**kw), stop, timeout=5)

    async def quote(self, gift, stop):
        inv = types.InputInvoiceStarGiftResale(slug=gift.slug, to_id=types.InputPeerSelf())
        form = await self.call(functions.payments.GetPaymentFormRequest(invoice=inv), stop, urgent=True, timeout=10)
        if type(form).__name__ not in ('PaymentFormStarGift','PaymentFormStars') or form.invoice.currency != 'XTR': raise ValueError('Stars to‘lov shakli emas')
        price = sum(p.amount for p in form.invoice.prices)
        if price != gift.price: raise ValueError('Narx o‘zgargan')
        return inv, form.form_id

    async def buy(self, inv, form_id, stop):
        r = await self.call(functions.payments.SendStarsFormRequest(form_id=form_id, invoice=inv), stop, payment=True, timeout=15)
        if type(r).__name__ != 'PaymentResult': raise UncertainPayment('To‘lov natijasi tasdiqlanmadi')
