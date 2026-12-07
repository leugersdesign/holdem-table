"""Mutation check: break the engine on purpose and confirm the suite notices. Each mutation must make at least one test fail.
Usage: python3 tests/mutation_check.py"""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SRC = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
MUTS = [
 ('illegal actions accepted', 'if(!actLegal(i,a,to))return false;   /* illegal actions change nothing */', '', 'test_reliability'),
 ('a refresh mid-hand loses the pot', 'if(sn&&sn.players&&sn.players.length===T.players.length)swaps.push([T.players,', 'if(false)swaps.push([T.players,', 'test_reliability'),
 ('stale bot action allowed to fire', 'H.sn!==tok||H.done||(H.hist||[]).length!==hl)return;', 'H.sn!==tok||H.done)return;', 'test_reliability'),
 ('sampler ignores the importance weight (biased joint)', 'W*=A;used[r.c1[pick]]', 'used[r.c1[pick]]', 'test_equity'),
 ('flush ranked below a straight in the evaluator', 'return score(5,topBits(sm[i],5,[]));', 'return score(3,topBits(sm[i],5,[]));', 'test_evaluator'),
 ('rake not removed from the pot', 'var cut=Math.min(rkLeft,amt);amt-=cut;rkLeft-=cut;', 'var cut=0;', 'test_engine'),
 ('three-way tie scored as a half share', 'me===best?1/(1+tied):0', 'me===best?0.5:0', 'test_equity'),
 ('a bot peeks at the hero hole cards', 'var d=liveDecide(P,hcInfo(s.cards,H.board),c,RNG),S=d[2];', 'var d=liveDecide(P,hcInfo(s.cards,H.board),Object.assign(c,{memAdj:(H.s[0].cards[0]>>2)*0.05-0.3}),RNG),S=d[2];', 'test_opponents'),
 ('no call cap: everything folds to a shove', 'need=Math.min(need,P.cap||99);', '', 'test_opponents'),
 ('adaptation without evidence', 'function beliefWt(p,k){var t=beliefTrials(p,k);return t/(t+20);}', 'function beliefWt(p,k){return 1;}', 'test_opponents'),
 ('observed mode secretly uses the true type', 'function modelKeyP(p){if(FORCE_KEY&&p&&!p.hero&&!p.human)return FORCE_KEY;if(!p||oppMode()==="revealed"||p.hero||p.human)return liveKey(p);', 'function modelKeyP(p){return liveKey(p);', 'test_opponents'),
 ('attention ignored', 'var a=trOf(p).attn,foldIdx=', 'var a=1,foldIdx=', 'test_opponents'),
 ('players decide with a hard threshold again', 'S=hi.S+THRESH_S*Math.log(u/(1-u))', 'S=hi.S+(u*0.4-0.2)', 'test_opponents'),
 ('posterior ignores bet size', 'n+=sized?sizeProbs(P,d[2],d[1])[bk]:1;', 'n+=1;', 'test_ranges'),
 ('small ball open size: a big raise graded best', 'g.best=["r25"];g.ok.r35=', 'g.best=["r35"];g.ok.r35=', 'test_smallball'),
 ('flowchart ignores the paired board', 'function(f){return f.pr?0:1;})],', 'function(f){return 1;})],', 'test_smallball'),
 ('the 10% rule removed', 'd10=c.d10,vi=c.vi', 'd10=true,vi=c.vi', 'test_smallball'),
 ('hero decisions are not graded', 'stopClock();try{SB.judge(d);}catch(e){}', 'stopClock();', 'test_smallball'),
 ('value reraise vs casual players removed', 'if(prem&&cas){g.best=["3b3","3b4"];', 'if(false){g.best=["3b3","3b4"];', 'test_smallball'),
 ('dry boards get a big flop bet again', 'function smallBest(g){g.best=["b33"];', 'function smallBest(g){g.best=["b50","b75"];', 'test_smallball'),
 ('no bigger value vs stations on the turn', 'else if(X.c==="strong"&&cas){g.best=["b75"];', 'else if(X.c==="strong"&&cas){g.best=["check"];', 'test_smallball'),
 ('one pair raised is called down', 'else{g.best=["fold"];if(X.c==="strong")g.ok.call=', 'else{g.best=["call"];if(X.c==="strong")g.ok.call=', 'test_smallball'),
]
bad = 0
for name, old, new, mod in MUTS:
    if SRC.count(old) != 1: print('SKIP (pattern not found once):', name); bad += 1; continue
    p = os.path.join(tempfile.gettempdir(), 'mut_index.html'); open(p, 'w', encoding='utf-8').write(SRC.replace(old, new))
    r = subprocess.run([sys.executable, os.path.join(HERE, 'run_all.py'), mod], env=dict(os.environ, HOLDEM_INDEX=p), capture_output=True, text=True)
    caught = r.returncode != 0
    fails = [l.split()[1] for l in r.stdout.splitlines() if l.startswith('FAIL')]
    print('%-55s %s %s' % (name, 'CAUGHT' if caught else 'MISSED', ', '.join(f.split('.')[1] for f in fails)[:90]))
    if not caught: bad += 1
sys.exit(1 if bad else 0)
