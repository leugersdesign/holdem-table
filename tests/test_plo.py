"""Pot-Limit Omaha mode: the exactly-two-plus-three rule (checked against treys), pot-limit bet math, chip conservation
over many all-bot hands with side pots, the results tracker, the starting-hand score, and bots that differ by type."""
import random
from itertools import combinations
from treys import Card, Evaluator
from harness import engine

RANKS, SUITS = '23456789TJQKA', 'shdc'
def cid(s): return RANKS.index(s[0]) * 4 + SUITS.index(s[1])
def name(i): return RANKS[i >> 2] + SUITS[i & 3]

def plo_best_treys(ev, hole, board):
    return min(ev.evaluate([Card.new(b) for b in b3], [Card.new(h) for h in h2]) for h2 in combinations(hole, 2) for b3 in combinations(board, 3))

def setup(e, stake='pl1', seed=7):
    return e.run('seedRNG(%d);T=null;H=null;S.bankroll=1e9;car().maxLv=Math.max(car().maxLv||0,30);S.plo=null;S.ploStats=null;PL=null;PLH=null;plSit("%s",false);__t.q.length=0;return true;' % (seed, stake))

def test_exactly_two_hole_cards_and_three_board_cards_match_treys():
    e = engine(); setup(e); rng = random.Random(41); ev = Evaluator(); cases = []; want = []
    for _ in range(3000):
        deck = rng.sample(range(52), 13)
        h1, h2, bd = deck[:4], deck[4:8], deck[8:13]
        a = plo_best_treys(ev, [name(c) for c in h1], [name(c) for c in bd]); b = plo_best_treys(ev, [name(c) for c in h2], [name(c) for c in bd])
        cases.append([h1, h2, bd]); want.append(0 if a == b else (1 if a < b else -1))     # treys: lower is better
    got = e.run('var C=%s;return C.map(function(c){var a=plEval(c[0],c[2]),b=plEval(c[1],c[2]);return a===b?0:a>b?1:-1;});' % cases)
    bad = [i for i in range(len(cases)) if got[i] != want[i]]
    assert not bad, (len(bad), cases[bad[0]])

def test_the_rules_people_get_wrong():
    e = engine(); setup(e)
    r = e.run('''var c=__t.cards,f=function(h,b){return catOf(plEval(c(h),c(b)));};return {
      fourHeartsInHand:f("AhKhQhJh","2h7h9c3d5s"),oneSpadeFourOnBoard:f("As2c3d4h","KsQsJs9s8d"),boardQuads:f("2c3d4h5s","AhAdAsAcKd"),
      acesFull:f("AsAd2c3h","AhKcKd7s8s"),needsBothHoleCards:f("9s8d2c2h","7h6c5dKsKd"),twoSpadesFlush:f("As2s3d4h","KsQs9s8d7c")};''')
    assert r == {'fourHeartsInHand': 0, 'oneSpadeFourOnBoard': 0, 'boardQuads': 3, 'acesFull': 6, 'needsBothHoleCards': 4, 'twoSpadesFlush': 5}, r

def test_pot_limit_math():
    e = engine(); setup(e)
    r = e.run('''var u=PLH.toAct,pre=plLegal(u);
      PLH.seats.forEach(function(i){PLH.s[i].tot=0;PLH.s[i].sb=0;PLH.s[i].folded=i>2;PLH.s[i].allin=false;PL.players[i].stack=10000;});
      PLH.street=1;PLH.s[2].tot=100;PLH.s[1].sb=50;PLH.s[1].tot=50;PLH.cur=50;PLH.minR=50;var facing=plLegal(0);
      PLH.s[1].sb=0;PLH.s[1].tot=0;PLH.cur=0;PLH.minR=PL.bb;var open=plLegal(0);
      PLH.s[1].sb=50;PLH.s[1].tot=50;PLH.cur=50;PLH.minR=50;PL.players[0].stack=180;var capped=plLegal(0);
      return {preMax:pre.maxTo,preMin:pre.minTo,facingMax:facing.maxTo,facingMin:facing.minTo,openMax:open.maxTo,openMin:open.minTo,cappedMax:capped.maxTo};''')
    # $1/$2: under the gun can pot to 7 (call 2, pot is then 5, raise 5 more). Pot 100, bet 50: call 50, pot is 200, raise 200 more = 250.
    assert r == {'preMax': 7, 'preMin': 4, 'facingMax': 250, 'facingMin': 100, 'openMax': 100, 'openMin': 2, 'cappedMax': 180}, r

def _play(e, n, stake='pl2', seed=11):
    setup(e, stake, seed)
    return e.run('''PL.auto=true;PL.players[0].st=Object.assign({},ARCH.tag.st);var out={hands:0,errors:0,drift:0,dup:0,sidepots:0,showdowns:0,topup:0,heroNet:0},vp={};
      for(var n=0;n<%d;n++){PL.players.forEach(function(p,i){if(p.stack<PL.bb*20){var add=PL.buy-p.stack;out.topup+=add;if(i===0)out.heroTop=(out.heroTop||0)+add;p.stack=PL.buy;}});
        var before=PL.players.reduce(function(a,p){return a+p.stack;},0),h0=PL.players[0].stack;PLH=null;
        try{plStart();__t.drain(20000);}catch(err){out.errors++;out.err=String(err);continue;}
        if(!PLH||!PLH.done){out.errors++;continue;}out.hands++;
        var after=PL.players.reduce(function(a,p){return a+p.stack;},0);if(after!==before)out.drift++;
        var seen={};PLH.seats.forEach(function(j){PLH.s[j].cards.forEach(function(c){if(seen[c])out.dup++;seen[c]=1;});});PLH.board.forEach(function(c){if(seen[c])out.dup++;seen[c]=1;});
        var tots={};PLH.seats.forEach(function(j){if(PLH.s[j].tot>0)tots[PLH.s[j].tot]=1;});if(PLH.showdown){out.showdowns++;if(Object.keys(tots).length>2)out.sidepots++;}
        out.heroNet+=PL.players[0].stack-h0;
        PLH.seats.forEach(function(j){var k=PL.players[j].arch||"hero",v=PLH.acts.some(function(x){return x.i===j&&x.st===0&&(x.a==="call"||x.a==="raise");});vp[k]=vp[k]||[0,0];vp[k][0]+=v?1:0;vp[k][1]++;});}
      var st=plStats();out.statHands=st.hands;out.statNet=st.net;out.vp={};Object.keys(vp).forEach(function(k){out.vp[k]=vp[k][0]/vp[k][1];});return out;''' % n)

def test_chips_are_conserved_and_cards_unique_over_many_hands():
    e = engine(); r = _play(e, 300)
    assert r['errors'] == 0 and r['drift'] == 0 and r['dup'] == 0 and r['hands'] == 300, r
    assert r['showdowns'] > 30, r

def test_side_pots_and_all_ins_happen_and_still_balance():
    e = engine(); r = _play(e, 250, stake='pl4', seed=23)
    assert r['errors'] == 0 and r['drift'] == 0, r
    assert r['sidepots'] > 0, r

def test_the_results_tracker_matches_the_chips():
    e = engine(); r = _play(e, 200, seed=5)
    assert r['statHands'] == 200 and r['statNet'] == r['heroNet'], r

def test_bots_play_like_their_type():
    e = engine(); r = _play(e, 300, stake='pl2', seed=9)
    vp = r['vp']
    assert vp['station'] > vp['nit'] + 0.1 and vp['maniac'] > vp['nit'] + 0.1, vp
    assert 0.08 <= vp['nit'] <= 0.4 and vp['station'] <= 0.85, vp

def test_starting_hand_score_orders_hands_sensibly():
    e = engine(); setup(e)
    r = e.run('var c=__t.cards;return ["AsAhKsKh","JhTh9c8c","AsKsJdTd","AsAd7c2h","Ks7h4d2c","7s2h2d2c"].map(function(h){return Math.round(plPct(c(h))*1000)/1000;});')
    assert r[0] >= 0.99 and r[1] >= 0.95 and r[2] >= 0.95 and r[3] > 0.5 and r[4] < 0.1 and r[5] < 0.02, r

def test_skip_finishes_the_hand_and_deals_the_next():
    e = engine(); setup(e)
    r = e.run('''S.settings.speed="normal";var out=[];
      for(var k=0;k<6;k++){PLH=null;PL.players.forEach(function(p){if(p.stack<PL.bb*30)p.stack=PL.buy;});plStart();
        for(var g=0;g<4000&&__t.q.length&&!(PLH.toAct===0&&!PLH.done);g++)__t.q.shift()();
        if(PLH.done||PLH.toAct!==0)continue;var hid=PLH.id;plAct(0,"fold");plSkip();
        for(g=0;g<4000&&__t.q.length&&PLH.id===hid;g++)__t.q.shift()();out.push(PLH.id!==hid);}
      return {out:out,speed:S.settings.speed};''')
    assert r['out'] and all(r['out']) and r['speed'] == 'normal', r
