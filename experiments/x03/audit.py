"""Independent decision and score calculation, plus causal-interface checks."""
from pathlib import Path
import json
from run import draw, play, ARMS, DELAYS, FAMILIES, N, T
from policy import Policy


def replay(name, lag, world):
    # Compute trigger from a slice of outcomes, without the Policy failure counter.
    state, u, v = world
    start = 0
    fallback = name=='K'
    b,c,a,f = [],[],[],[]
    for t in range(len(state)):
        last = t-lag
        one = last >= start and f[last]
        two = one and last-1 >= start and f[last-1]
        if name == 'W' and (t-start==8 if fallback else one):
            fallback, start = not fallback,t
        if name.startswith('H'):
            want = t==start+8 if fallback else (one if name=='H1' else two)
        elif name.startswith('P'):
            want = not t%int(name[1:])
        elif name == 'F2':
            want = two
        else:
            want = name=='A'
        verdict = bool(want and (not state[t] if v[t]<.02 else state[t]))
        if want:
            start, fallback = t,verdict
        b.append(fallback)
        c.append(want)
        a.append(verdict)
        f.append(u[t] < .04 or (not fallback and state[t] and u[t] < .52))
    return b,c,a,f


def counts(s, tr):
    b,c,a,f = tr
    assert all(not y or x for x,y in zip(c,a))
    out = dict(backup=sum(b),checks=sum(c),fails=sum(f),
               cost=sum((3 if h else 1)+3*r+20*z for h,r,z in zip(b,c,f)),
               fp=0,stop=0,idle=0,exposed=0,events=0,missed=0,detect=0,
               recover=0,uncaught=0,paused=0,conditional=0)
    looking = False
    returning = False
    was_paused = False
    for i,drift in enumerate(s):
        if drift:
            if not i or not s[i-1]:
                out['events']+=1
                if returning:
                    out['uncaught']+=1
                    returning=False
                looking=True
            if a[i]:
                looking=False
            out['detect']+=int(looking)
            out['exposed']+=int(not b[i])
        else:
            if i and s[i-1]:
                out['missed']+=int(looking)
                was_paused=b[i-1]
                out['paused']+=int(was_paused)
                returning=True
            if not b[i]:
                returning=False
            if returning:
                out['recover']+=1
                out['conditional']+=int(was_paused)
            out['idle']+=int(b[i])
            out['fp']+=int(a[i])
            out['stop']+=int(a[i] and (not i or not b[i-1]))
    out['uncaught']+=int(returning)
    return out


def causality():
    for name in ARMS:
        for lag in DELAYS:
            w = draw('long',17)
            # Flip every future event after a common prefix.
            t=105
            changed=(w[0][:t]+[not z for z in w[0][t:]],w[1][:t]+[0.]*(T-t),w[2][:t]+[0.]*(T-t))
            for orig,alt in zip(play(name,lag,w),play(name,lag,changed)):
                assert orig[:t]==alt[:t]
            # Today's failure must not alter decisions until the report arrives.
            w2=(w[0],w[1][:t]+[.99 if w[1][t]<.52 else .0]+w[1][t+1:],w[2])
            for orig,alt in zip(play(name,lag,w)[:3],play(name,lag,w2)[:3]):
                assert orig[:t+lag]==alt[:t+lag]
    m=Policy('H1')
    m.review(10,False)
    assert not m.request(11,(8,True)) and m.request(12,(10,True))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    data=json.loads(Path(__file__).with_name('results.json').read_text())
    causality()
    for family in FAMILIES:
        worlds=[draw(family,i) for i in range(N)]
        for lag in DELAYS:
            key=f'{family}-{lag}'
            saved=data['summary'][key]
            deltas=[0]*N
            for arm in ARMS:
                total=dict.fromkeys(data['fields'],0)
                for i,w in enumerate(worlds):
                    r=replay(arm,lag,w)
                    assert r==play(arm,lag,w)
                    if i==0:
                        assert [''.join(map(str,map(int,z))) for z in r]==data['examples'][key]['traces'][arm]
                    one=counts(w[0],r)
                    for k,v in one.items():
                        total[k]+=v
                    if arm in ('F2','H2'):
                        deltas[i]+=one['cost']*(1 if arm=='H2' else -1)
                assert total==saved['totals'][arm],(arm,key)
            deltas.sort()
            assert saved['pair']==dict(delta=sum(deltas),lo=deltas[6],hi=deltas[-7],
                wins=sum(x<0 for x in deltas),ties=deltas.count(0),losses=sum(x>0 for x in deltas))
    print('All 30,720 paths, 120 total rows, paired deltas and non-anticipation checks agree.')
