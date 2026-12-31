"""X02: finite costed probe worlds. Python 3.10+; no external inputs."""
import json
import sys
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

MODES = ('S','K','B','I')
HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class World:
    size: int = 16
    shift: int = 0
    costly: bool = False
    missing: bool = False
    skew: bool = False
    lookup: int = 1

    @property
    def center(self):
        return self.size // 2 - 1

    @property
    def depth(self):
        return self.size.bit_length()

    @property
    def budget(self):
        return self.depth * 12

    @property
    def table(self):
        return {i: (i+self.shift) % (self.size-1) for i in range(self.size-1)
                if not self.missing or (i+self.shift) % (self.size-1) != self.center}

    def price(self, cutoff):
        return 30 if self.costly and cutoff == self.center else 10

    def weight(self, t):
        return self.size if self.skew and t == 0 else 1


def choose(w, mode, lo, hi, balance, branch):
    """Only public environment, current interval and past answers are visible."""
    spent = 0
    table = w.table
    if mode in ('S','I') and branch is not None:
        if balance < w.lookup:
            return None, 0, 'empty'
        spent += w.lookup
        # branch: 0 = root, -1 = lower half, 1 = upper half.
        wanted = w.center + branch * (w.size//4)
        key = wanted if mode == 'I' else next((i for i,v in table.items() if v == wanted), None)
        if key in table and spent+w.price(table[key]) <= balance:
            return key, spent+w.price(table[key]), 'old'
        why = 'missing' if key not in table else 'price'
    else:
        why = 'live'
    ranks = []
    for i,t in table.items():
        fee = w.price(t)+2
        if not (lo <= t < hi and spent+fee <= balance):
            continue
        if mode == 'K':
            left = sum(w.weight(v) for v in range(lo,t+1))
            right = sum(w.weight(v) for v in range(t+1,hi+1))
            gain = Fraction(left*right, fee)
        else:
            gain = min(t-lo+1, hi-t)
        ranks.append((-gain,t,i,fee))
    if not ranks:
        return None,spent,why
    _,_,i,fee = min(ranks)
    return i,spent+fee,why


def episode(w, mode, truth):
    lo, hi, total, branch, steps = 0,w.size-1,0,0,[]
    for number in range(w.depth):
        i, charge, route = choose(w, mode, lo, hi, w.budget-total, branch)
        total += charge
        assert total <= w.budget
        if i is None:
            if charge:
                steps.append([None,None,None,route,charge,lo,hi])
            break
        t = w.table[i]
        yes = truth <= t
        if yes:
            hi = min(hi,t)
        else:
            lo = max(lo,t+1)
        assert lo <= truth <= hi
        steps.append([i,t,int(yes),route,charge,lo,hi])
        branch = (-1 if yes else 1) if route=='old' and number==0 else None
        if lo == hi:
            break
    return dict(ok=lo==hi,cost=total,steps=steps)


@lru_cache(None)
def trial(w,mode):
    rows = [episode(w,mode,t) for t in range(w.size)]
    return dict(n=len(rows),fail=[t for t,r in enumerate(rows) if not r['ok']],
                weight=sum(w.weight(t) for t in range(w.size)),
                wins=sum(w.weight(t) for t,r in enumerate(rows) if r['ok']),
                cost=sum(w.weight(t)*r['cost'] for t,r in enumerate(rows)),
                misses=sum(s[3]=='missing' for r in rows for s in r['steps']),
                price_exit=sum(s[3]=='price' for r in rows for s in r['steps']))


def fixture(fee):
    yield 'original', World(lookup=fee)
    for k in range(1,15):
        yield f'shift{k}',World(shift=k,lookup=fee)
    yield 'missing',World(missing=True,lookup=fee)
    yield 'price',World(costly=True,lookup=fee)
    yield 'prior',World(skew=True,lookup=fee)


def evaluate(fee):
    result = {}
    for key,w in fixture(fee):
        result[key] = {mode:trial(w,mode) for mode in MODES}
    return result


def select(w):
    fit = replace(w,size=8)
    metrics = {a:trial(fit,a) for a in MODES}
    ranking = sorted(MODES,key=lambda a:(-metrics[a]['wins'],metrics[a]['cost']))
    return ranking, sum(v['cost'] for v in metrics.values()), metrics


def stream(k, fixed_ids, fee):
    a = World(shift=k,lookup=fee)
    b = World(shift=k if fixed_ids else 0,costly=True,lookup=fee)
    phases,locked = [],False
    for w in (a,b,a):
        order,training,practice = select(w)
        selected = {m:m for m in MODES}
        selected['G'] = 'K' if w.price(w.center)>10 else 'S'
        selected['E'] = order[0]
        selected['L'] = next(m for m in order if not (locked and m=='S'))
        locked |= selected['L'] != 'S'
        score = {}
        for policy,mode in selected.items():
            test = trial(w,mode)
            score[policy] = dict(mode=mode,ok=test['wins']*4,run=test['cost']*4,
                                 fit=training if policy in ('E','L') else 0)
        phases.append(dict(shift=w.shift,costly=w.costly,practice=practice,score=score))
    totals = {g:{j:sum(p['score'][g][j] for p in phases) for j in ('ok','run','fit')}
              for g in phases[0]['score']}
    for z in totals.values():
        z['total'] = z['run']+z['fit']
    return dict(phases=phases, totals=totals)


def run():
    stat = evaluate(1)
    assert sum(v['I']['wins'] for name,v in stat.items() if name.startswith('shift'))==200
    for x in stat['missing'].values():
        assert {7,8}.issubset(x['fail'])
    main = stream(5,False,1)
    stress = {fee:dict(static=evaluate(fee),stream=stream(5,False,fee)) for fee in (2,3)}
    runs = {f"{kind}_{k}":stream(k,kind=='fixed',1) for k in range(1,15)
            for kind in ('normal','fixed')}
    traces = {name:{m:[episode(w,m,t) for t in range(w.size)] for m in MODES}
              for name,w in fixture(1)}
    return {'static':stat,'primary':main,'streams':runs,'stress':stress,'traces':traces}


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    data = json.dumps(run(),ensure_ascii=False,separators=(',',':'))+'\n'
    if sys.argv[1:]==['--check']:
        if data!=(HERE/'results.json').read_text():
            raise SystemExit('mismatch')
        print('X02: exact replay OK')
    elif sys.argv[1:]:
        raise SystemExit('Usage: run.py [--check]')
    else:
        sys.stdout.write(data)
