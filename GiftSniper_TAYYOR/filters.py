from dataclasses import dataclass

@dataclass
class Gift:
    id: int
    slug: str
    title: str
    num: int
    price: int
    attrs: dict

    @property
    def description(self):
        return f'{self.title} #{self.num} — {self.price} Stars\nhttps://t.me/nft/{self.slug}'

def parse(g):
    if type(g).__name__ != 'StarGiftUnique' or getattr(g, 'resale_ton_only', False): return None
    prices = [a.amount for a in (getattr(g, 'resell_amount', None) or []) if type(a).__name__ == 'StarsAmount' and a.nanos == 0 and a.amount > 0]
    if not prices: return None
    attrs = {type(a).__name__.removeprefix('StarGiftAttribute').lower(): getattr(a, 'name', '') for a in g.attributes}
    return Gift(g.id, g.slug, g.title, g.num, min(prices), attrs)

def matches(g, rule):
    if g.price > rule['max_price']: return False
    if rule.get('max_num') is not None and g.num > rule['max_num']: return False
    return all(not rule.get(k) or g.attrs.get(k, '').casefold() in [v.casefold() for v in rule[k]] for k in ('model','backdrop','pattern'))
