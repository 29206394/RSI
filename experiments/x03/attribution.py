"""Post-hoc decomposition of paired failure differences, not an extra fitted policy."""
from run import N, draw, play
from collections import Counter


def decompose(family, delay):
    # Common uniform used by all arms, so failure changes only at S vs K switches.
    events=Counter()
    for seed in range(N):
        w=draw(family,seed)
        b1,_,a1,f1=play("F2",delay,w)
        b2,_,a2,f2=play("H2",delay,w)
        phase=0
        seen=[False,False]
        for t,is_bad in enumerate(w[0]):
            if is_bad and (not t or not w[0][t-1]):
                seen=[False,False]
                phase+=1
            seen[0] |= a1[t]
            seen[1] |= a2[t]
            if f1[t]==f2[t]:
                continue
            assert is_bad and b1[t]!=b2[t]
            failed=1 if f2[t] else 0
            assert not (b2 if failed else b1)[t]
            events[(phase, 'after' if seen[failed] else 'before')]+=1 if failed else -1
    return events


if __name__=='__main__':
    for family in ('long','repeat','short'):
        d=decompose(family,1)
        print(family,sorted(d.items()),sum(d.values()))
