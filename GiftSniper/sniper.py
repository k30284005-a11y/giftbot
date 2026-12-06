import asyncio
import copy
import logging
import time
from filters import parse, matches
from market import Stopped, UncertainPayment

class Sniper:
    def __init__(self, market, history, notify):
        self.market, self.history, self.notify = market, history, notify
        self.task = None
        self.stop_event = asyncio.Event()
        self.balance = None
        self.found = self.bought = self.spent = 0
        self.deadline = None
        self.mode = True
    @property
    def running(self): return self.task is not None and not self.task.done()
    def status(self):
        if not self.running:
            rem = '0 soniya'
        elif self.deadline is None:
            rem = 'Cheksiz (24/7)'
        else:
            rem = f'{max(0,int(self.deadline-time.monotonic()))} soniya'
        return f'Holat: {"Ishlamoqda" if self.running else "O‘chirilgan"}\nBalans: {self.balance if self.balance is not None else "Noma’lum"}\nQolgan vaqt: {rem}\nTopildi: {self.found}\nXarid: {self.bought}\nSarf: {self.spent} Stars\nRejim: {"TEST" if self.mode else "HAQIQIY"}'
    def start(self,s):
        if self.running: return 'Allaqachon ishlamoqda'
        if not s['collections']: return 'Avval kolleksiya qo‘shing'
        if not s['test'] and self.history.uncertain(): return 'Noaniq xarid mavjud. SQLite tarixini Telegram bilan tekshiring.'
        self.stop_event = asyncio.Event()
        self.mode = s['test']; self.found = self.bought = self.spent = 0
        self.deadline = (time.monotonic()+s['hours']*3600) if s['hours'] > 0 else None
        self.task = asyncio.create_task(self.run(copy.deepcopy(s)))
        return 'Sniper yoqildi'
    async def stop(self):
        self.stop_event.set()
        if self.running: await self.task
    async def pause(self,t):
        if t <= 0: return
        try: await asyncio.wait_for(self.stop_event.wait(),t)
        except asyncio.TimeoutError: pass
    async def scan(self,gid,rule,seen,sem,test):
        async with sem:
            started=time.monotonic(); offset=''; found=[]; scanned=0; prices=[]; pages=0
            deep=any(rule.get(k) is not None and rule.get(k)!=[] for k in ('model','backdrop','pattern','max_num'))
            for _ in range(3 if deep else 1):
                page=await self.market.page(gid,offset,self.stop_event); pages+=1
                for raw in page.gifts:
                    scanned+=1; g=parse(raw)
                    if g: prices.append(g.price)
                    if g and g.id not in seen and not self.history.seen(g.id) and matches(g,rule): found.append(g)
                if (found and not test) or not getattr(page,'next_offset',None): break
                offset=page.next_offset
            return rule.get('name',gid),found,pages,scanned,prices,time.monotonic()-started
    async def run(self,s):
        timer = asyncio.get_running_loop().call_later(s['hours']*3600,self.stop_event.set) if s['hours'] > 0 else None
        seen=set(); cancelled_notified=set(); failures=0; cycle_idx=0; reason='Vaqt tugadi yoki o‘chirildi'
        try:
            self.balance=await self.market.balance(self.stop_event)
            await self.notify.send('Sniper boshlandi\n'+self.status()+f'\nLimit: {s["budget"]} Stars / {s["limit"]} dona')
            sem=asyncio.Semaphore(max(1,min(30,int(s.get('parallel',10)))))
            base_items=list(s['collections'].items())
            while not self.stop_event.is_set():
                try:
                    await self.market.wait_ready(self.stop_event)
                    cycle=time.monotonic(); batch=[]; selected=None; errs=[]; ok=0; listings=0; cheapest=[]
                    shift=cycle_idx % len(base_items)
                    ordered=base_items[shift:]+base_items[:shift]
                    cycle_idx+=1
                    tasks=[asyncio.create_task(self.scan(gid,rule,seen,sem,s['test'])) for gid,rule in ordered]
                    try:
                        for fut in asyncio.as_completed(tasks):
                            try: name,found,pages,scanned,prices,dt=await fut
                            except Stopped: raise
                            except Exception as e:
                                errs.append(e); logging.warning('Skan xatosi: %s',type(e).__name__); continue
                            ok+=1; listings+=scanned
                            if prices: cheapest.append(min(prices))
                            logging.debug('SCAN %s: %s sahifa, %s listing, %.2f s',name,pages,scanned,dt)
                            if found:
                                if s['test']: batch.extend(found)
                                else: selected=min(found,key=lambda x:x.price); break
                    finally:
                        for t_ in tasks:
                            if not t_.done(): t_.cancel()
                        await asyncio.gather(*tasks,return_exceptions=True)
                    if errs and not ok: raise errs[0]
                    logging.info('CYCLE: %s/%s kolleksiya, %s listing, eng arzon: %s, yangi mos: %s, %.2f s',ok,len(tasks),listings,min(cheapest) if cheapest else 'yo‘q',len(batch) if s['test'] else int(selected is not None),time.monotonic()-cycle)
                    if s['test'] and batch:
                        for g in batch: seen.add(g.id)
                        self.found+=len(batch)
                        chunk='TEST: '+str(len(batch))+' yangi mos NFT\n'
                        for g in batch:
                            line=g.description+'\n'
                            if len(chunk)+len(line)>3900:
                                await self.notify.send(chunk); chunk='TEST (davomi)\n'
                            chunk+=line
                        await self.notify.send(chunk)
                    if selected:
                        g=selected; seen.add(g.id); self.found+=1
                        # Xarid oldidan qo‘shimcha balans so‘rovi yo‘q: tezlik uchun saqlangan balans ishlatiladi.
                        if self.balance is None or self.balance <= 0: reason='Stars tugadi'; return
                        if g.price <= min(self.balance,s['budget']-self.spent):
                            try: inv, fid=await self.market.quote(g,self.stop_event)
                            except ValueError as e:
                                if g.id not in cancelled_notified:
                                    cancelled_notified.add(g.id)
                                    await self.notify.send(f'Xarid bekor: {g.description}\n{e}')
                                seen.discard(g.id)
                                continue
                            if self.stop_event.is_set(): break
                            self.history.reserve(g)
                            try: await self.market.buy(inv,fid,self.stop_event)
                            except Stopped:
                                self.history.mark(g,'cancelled'); raise
                            except Exception as e:
                                self.history.mark(g,'unknown'); raise UncertainPayment(str(e)) from e
                            self.history.mark(g,'success'); self.spent+=g.price; self.bought+=1
                            self.balance-=g.price
                            await self.notify.send('Xarid muvaffaqiyatli: '+g.description+f'\nTaxminiy qolgan balans: {self.balance}')
                            self.balance=await self.market.balance(self.stop_event)
                            if self.bought>=s['limit'] or self.spent>=s['budget'] or self.balance<=0: reason='Xarid yoki sarf limiti / balans tugadi'; return
                    failures=0
                    await self.pause(max(0.0,s['interval']-(time.monotonic()-cycle)))
                except Stopped: break
                except UncertainPayment as e: reason=f'To‘lov noaniq, qayta yuborilmaydi: {e}'; break
                except Exception as e:
                    failures+=1; logging.exception('Kuzatuv xatosi (%s/15)',failures)
                    if failures>=15: reason='Ketma-ket 15 xato'; break
                    await self.pause(min(30,max(3,s['interval'])*min(failures,5)))
        except Stopped: pass
        except Exception as e: reason=f'Ishga tushirish xatosi: {type(e).__name__}'; logging.exception(reason)
        finally:
            if timer: timer.cancel()
            self.stop_event.set()
            await self.notify.send(f'Sniper to‘xtadi: {reason}\nTopildi: {self.found}; Xarid: {self.bought}; Sarf: {self.spent} Stars')
