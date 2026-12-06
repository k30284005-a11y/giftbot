import asyncio
import inspect
import random
from telethon import functions, types, errors

class Stopped(Exception): pass
class UncertainPayment(Exception): pass

class Market:
    def __init__(self, client): self.client = client

    def check_schema(self):
        # O‘rnatilgan TL sxemasini tekshirish: mos bo‘lmasa ishni boshlamaymiz.
        for cls, fields in [(functions.payments.GetResaleStarGiftsRequest, ('gift_id','offset','limit','sort_by_price')), (functions.payments.GetStarsStatusRequest, ('peer',)), (types.InputInvoiceStarGiftResale, ('slug','to_id')), (functions.payments.GetPaymentFormRequest, ('invoice',)), (functions.payments.SendStarsFormRequest, ('form_id','invoice'))]:
            if not set(fields) <= set(inspect.signature(cls).parameters): raise RuntimeError(f'TL sxema mos emas: {cls.__name__}')

    async def call(self, request, stop, payment=False, fast=False, timeout=30):
        while not stop.is_set():
            try:
                await asyncio.sleep(random.uniform(.05,.15) if payment or fast else random.uniform(.3,.8))
                if stop.is_set(): raise Stopped()
                return await asyncio.wait_for(self.client(request), timeout)
            except errors.FloodWaitError as e:
                try: await asyncio.wait_for(stop.wait(), e.seconds + random.uniform(1,2))
                except asyncio.TimeoutError: continue
                raise Stopped()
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
        if 'stars_only' in inspect.signature(cls).parameters: kw['stars_only'] = True
        return await self.call(cls(**kw), stop, fast=True, timeout=4)

    async def quote(self, gift, stop):
        inv = types.InputInvoiceStarGiftResale(slug=gift.slug, to_id=types.InputPeerSelf())
        form = await self.call(functions.payments.GetPaymentFormRequest(invoice=inv), stop, fast=True)
        if type(form).__name__ not in ('PaymentFormStarGift','PaymentFormStars') or form.invoice.currency != 'XTR': raise ValueError('Stars to‘lov shakli emas')
        price = sum(p.amount for p in form.invoice.prices)
        if price != gift.price: raise ValueError('Narx o‘zgargan')
        return inv, form.form_id

    async def buy(self, inv, form_id, stop):
        r = await self.call(functions.payments.SendStarsFormRequest(form_id=form_id, invoice=inv), stop, payment=True)
        if type(r).__name__ != 'PaymentResult': raise UncertainPayment('To‘lov natijasi tasdiqlanmadi')
