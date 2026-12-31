"""Reimplement with explicit sets and an answer tree, no imports from run.py."""
import json
from fractions import Fraction
from pathlib import Path

D = json.loads(Path(__file__).with_name("results.json").read_text())
priority = "SKBI"


def solve(n, shift, price, missing, skew, lookup, mode):
    # A question is represented by its yes set. Branches are traversed only once.
    ids = {x:(x-shift)%(n-1) for x in range(n-1)}
    mid = n//2-1
    if missing:
        del ids[mid]
    values = {a:frozenset(range(a+1)) for a in ids}
    fees = {a:30 if price and a==mid else 10 for a in ids}
    weight = lambda s: len(s)+(n-1 if skew and 0 in s else 0)
    outcomes = {}
    history = {():mid,(1,):n*1//4-1,(0,):n*3//4-1}
    maxq = {8:4,16:5}[n]

    def descend(space, path, remaining, use_old, log):
        cutoff = None
        route, debit = 'live', 0
        if len(space)>1 and len(path)<maxq:
            if use_old and path in history and remaining>=lookup:
                debit = lookup
                want = history[path]
                candidate = want if mode=='S' else (want+shift)%(n-1)
                if candidate not in values:
                    route='missing'
                elif fees[candidate]+debit > remaining:
                    route='price'
                else:
                    route='old'
                    cutoff=candidate
            if cutoff is None:
                rankings = []
                for x,yes in values.items():
                    a,b = space & yes, space-yes
                    if not (a and b) or debit+fees[x]+2>remaining:
                        continue
                    if mode == 'K':
                        score = Fraction(weight(a)*weight(b), 2+fees[x])
                    else:
                        score = -abs(len(a)-len(b))
                    rankings.append((score,-x))
                if rankings:
                    cutoff=-max(rankings)[1]
                    debit+=2
        if cutoff is None:
            for t in space:
                outcomes[t]=dict(ok=len(space)==1,cost=maxq*12-remaining+debit,
                    steps=log+([[None,None,None,route,debit,min(space),max(space)]] if debit else []))
            return
        debit += fees[cutoff]
        assert debit <= remaining
        for yes,s in enumerate((space-values[cutoff],space & values[cutoff])):
            if s:
                row=[ids[cutoff],cutoff,yes,route,debit,min(s),max(s)]
                descend(s,path+(yes,),remaining-debit,route=='old',log+[row])

    descend(set(range(n)),(),maxq*12,mode in 'IS',[])
    rows=[outcomes[t] for t in range(n)]
    fail=[t for t,r in outcomes.items() if not r['ok']]
    report = dict(n=n,fail=sorted(fail),weight=weight(outcomes),
        wins=weight(set(outcomes)-set(fail)),
        cost=sum(weight([t])*o['cost'] for t,o in outcomes.items()),
        misses=sum(s[3]=='missing' for r in rows for s in r['steps']),
        price_exit=sum(s[3]=='price' for r in rows for s in r['steps']))
    return report,rows


def audit_stream(record, k, fixed, lookup):
    lock=False
    sums={x:[0,0,0] for x in 'BIKSGEL'}
    for i,p in enumerate(record['phases']):
        raised = i==1
        shift = k if fixed or not raised else 0
        assert p['shift']==shift and p['costly']==raised
        def suite(n):
            return {m:solve(n,shift,raised,False,False,lookup,m)[0] for m in priority}
        practice, target = suite(8),suite(16)
        assert practice==p['practice']
        train=sum(v['cost'] for v in practice.values())
        def best(allowed):
            return min(allowed,key=lambda m:(len(practice[m]['fail']),practice[m]['cost']))
        chosen={m:m for m in priority}
        chosen.update(E=best(priority),L=best(priority[1:] if lock else priority),G='K' if raised else 'S')
        lock |= chosen['L']!='S'
        for m,arm in chosen.items():
            cost = target[arm]['cost']*4
            fit = train if m in 'EL' else 0
            ok = target[arm]['wins']*4
            assert p['score'][m]==dict(mode=arm,run=cost,ok=ok,fit=fit)
            sums[m]=[a+b for a,b in zip(sums[m],[cost,fit,ok])]
    assert record['totals']=={m:dict(run=x,fit=y,ok=z,total=x+y) for m,(x,y,z) in sums.items()}


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    assert len(D['streams'])==28
    for f in (1,2,3):
        raw=D if f==1 else D['stress'][str(f)]
        assert len(raw['static'])==18
        for key,suite in raw['static'].items():
            k=int(key[5:]) if key.startswith('shift') else 0
            for m in priority:
                rep,rows=solve(16,k,key=='price',key=='missing',key=='prior',f,m)
                assert rep==suite[m]
                if f==1:
                    assert D['traces'][key][m]==rows
        audit_stream(raw['primary' if f==1 else 'stream'],5,False,f)
    for k in range(1,15):
        for kind in ('fixed','normal'):
            audit_stream(D['streams'][f'{kind}_{k}'],k,kind=='fixed',1)
    print('OK: 216 static policies, 1152 primary traces, 28 environment sequences and lookup-cost controls.')
