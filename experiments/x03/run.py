"""X03 synthetic paired experiment. No network or external model."""
from pathlib import Path
from random import Random
import json
import sys
from policy import Policy, ARMS

ROOT = Path(__file__).resolve().parent
N, T = 256, 240
FAMILIES = ('stable', 'long', 'repeat', 'short')
DELAYS = (1, 4, 9)
FIELDS = ('backup', 'checks', 'fails', 'cost', 'fp', 'stop', 'idle', 'exposed',
          'events', 'missed', 'detect', 'recover', 'uncaught', 'paused', 'conditional')


def draw(family, replica):
    seed = 3100000 + 10000*FAMILIES.index(family) + replica
    env = Random(seed)
    segments = []
    if family == 'long':
        segments = [(env.randint(40,79),80)]
    if family == 'repeat':
        segments = [(start+env.randint(12,31),24) for start in range(0,T,80)]
    if family == 'short':
        segments = [(start+env.randint(6,23),4) for start in range(0,T,40)]
    states = [False]*T
    for a,n in segments:
        states[a:a+n] = [True]*n
    task, review = Random(seed+100000), Random(seed+200000)
    return (states, [task.random() for _ in states], [review.random() for _ in states])


def play(arm, delay, world):
    state, difficulty, noise = world
    player = Policy(arm)
    failures, actions, checks, alerts = [], [], [], []
    for t in range(T):
        feedback = (t-delay,failures[t-delay]) if t >= delay else None
        check = player.request(t,feedback)
        alert = False
        if check:
            alert = state[t] != (noise[t] < .02)
            player.review(t,alert)
        backup = player.backup
        actions.append(backup)
        checks.append(check)
        alerts.append(alert)
        failures.append(difficulty[t] < (.52 if state[t] and not backup else .04))
    return actions,checks,alerts,failures


def score(state, trace):
    actions,checks,alerts,failures = trace
    bad = act_bad = fp = stop = 0
    events = missed = detect = recover = uncaught = paused = conditional = 0
    for t,drift in enumerate(state):
        if drift:
            bad += 1
            act_bad += actions[t]
            if t == 0 or not state[t-1]:
                events += 1
                end = state.index(False,t)
                up = state.index(True,end) if True in state[end:] else T
                hit = alerts[t:end]
                missed += not any(hit)
                detect += hit.index(True) if any(hit) else end-t
                normal = actions[end:up]
                uncaught += all(normal)
                wait = len(normal) if all(normal) else normal.index(False)
                recover += wait
                paused += actions[end-1]
                conditional += wait if actions[end-1] else 0
        elif alerts[t]:
            fp += 1
            stop += t==0 or not actions[t-1]
    k,c,f = sum(actions),sum(checks),sum(failures)
    return [k,c,f,T+2*k+3*c+20*f,fp,stop,k-act_bad,bad-act_bad,
            events,missed,detect,recover,uncaught,paused,conditional]


def bits(row):
    return ''.join('1' if flag else '0' for flag in row)


def metrics(rows):
    return dict(zip(FIELDS,map(sum,zip(*rows))))


def paired(rows):
    # Order statistics on the observed replicate grid.
    diff = sorted((h[3]-f[3]) for h,f in zip(rows['H2'],rows['F2']))
    return dict(delta=sum(diff),lo=diff[round(.025*(N-1))],hi=diff[round(.975*(N-1))],
                wins=sum(d<0 for d in diff),ties=diff.count(0),losses=sum(d>0 for d in diff))


def simulate():
    ret = dict(n=N,t=T,fields=FIELDS,summary={},examples={})
    for family in FAMILIES:
        inputs = [draw(family,r) for r in range(N)]
        for delay in DELAYS:
            key = f'{family}-{delay}'
            rows = {a:[] for a in ARMS}
            example = {'state':bits(inputs[0][0]),'traces':{}}
            for r,world in enumerate(inputs):
                for a in ARMS:
                    tr = play(a,delay,world)
                    rows[a].append(score(world[0],tr))
                    if not r:
                        example['traces'][a] = [bits(x) for x in tr]
            ret['examples'][key] = example
            ret['summary'][key] = dict(totals={a:metrics(x) for a,x in rows.items()},
                                      pair=paired(rows))
    return ret


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    data=json.dumps(simulate(),separators=(',',':'))+'\n'
    if sys.argv[1:]==['--check']:
        if data != (ROOT/'results.json').read_text():
            raise SystemExit('Replay differs')
        print('X03: byte-exact replay OK')
    elif len(sys.argv)==1:
        sys.stdout.write(data)
    else:
        raise SystemExit('run.py [--check]')
