"""PLO hand guide: the best hands a board allows, whether the hero holds the nuts, and the hero's draws.
Every answer is checked against treys by brute force over all two-card holdings, so the guide shares no code with the check."""
import random
from itertools import combinations
from treys import Card, Evaluator
from harness import engine

RANKS, SUITS = '23456789TJQKA', 'shdc'
def name(i): return RANKS[i >> 2] + SUITS[i & 3]
EV = Evaluator()

def best2(a, b, board):
    """treys score (lower is better) for two hole cards plus exactly three board cards"""
    h = [Card.new(name(a)), Card.new(name(b))]
    return min(EV.evaluate([Card.new(name(c)) for c in t], h) for t in combinations(board, 3))

def plo(hole, board):
    return min(best2(a, b, board) for a, b in combinations(hole, 2))

def cat(score):
    return 9 - EV.get_rank_class(score)     # app numbering: 0 high card ... 8 straight flush

def setup(e):
    return e.run('seedRNG(5);S.bankroll=1e9;car().maxLv=Math.max(car().maxLv||0,30);S.plo=null;S.ploStats=null;PL=null;PLH=null;plSit("pl1",false);__t.q.length=0;return true;')

def test_top_hand_matches_brute_force_nuts():
    e = engine(); setup(e); rng = random.Random(3); boards = []
    for n in [3] * 20 + [4] * 20 + [5] * 20:
        boards.append(rng.sample(range(52), n))
    got = e.run('var B=%s;return B.map(function(bd){var t=plTiers(bd,[])[0];return t.cs.filter(function(p){return plCombo(p[0],p[1],bd)===t.v;}).map(function(p){return [Math.min(p[0],p[1]),Math.max(p[0],p[1])];});});' % boards)
    for bd, combos in zip(boards, got):
        rest = [c for c in range(52) if c not in bd]
        scores = {(a, b): best2(a, b, bd) for a, b in combinations(rest, 2)}
        top = min(scores.values())
        want = sorted([list(k) for k, v in scores.items() if v == top])
        assert sorted(combos) == want, ([name(c) for c in bd], combos[:4], want[:4])

def test_tiers_are_ordered_and_cover_every_holding():
    e = engine(); setup(e); rng = random.Random(9)
    boards = [rng.sample(range(52), n) for n in (3, 4, 5) for _ in range(6)]
    r = e.run('var B=%s;return B.map(function(bd){var T=plTiers(bd,[]),n=0,ok=true;T.forEach(function(t,i){n+=t.cs.length;if(i&&T[i-1].v<=t.v)ok=false;});return [n,ok,T.length];});' % boards)
    for bd, (n, ok, k) in zip(boards, r):
        rest = 52 - len(bd)
        assert n == rest * (rest - 1) // 2 and ok and k >= 3, (bd, n, ok, k)

def test_nuts_flag_matches_brute_force():
    e = engine(); setup(e); rng = random.Random(17); cases = []
    for n in [3] * 40 + [4] * 40 + [5] * 40:
        d = rng.sample(range(52), 4 + n); cases.append([d[:4], d[4:]])
    got = e.run('var C=%s;return C.map(function(c){return !plBeatable(plEval(c[0],c[1]),c[1],c[0]);});' % cases)
    nuts_seen = 0
    for (h, bd), g in zip(cases, got):
        mine = plo(h, bd); rest = [c for c in range(52) if c not in h and c not in bd]
        want = all(best2(a, b, bd) >= mine for a, b in combinations(rest, 2))
        nuts_seen += want
        assert g == want, ([name(c) for c in h], [name(c) for c in bd], g, want)
    assert nuts_seen >= 3     # the sample must include some nut hands or the test proves little

def test_draws_match_brute_force():
    e = engine(); setup(e); rng = random.Random(23); cases = []
    while len(cases) < 30:
        n = 3 if len(cases) < 18 else 4
        d = rng.sample(range(52), 4 + n); cases.append([d[:4], d[4:]])
    got = e.run('var C=%s;return C.map(function(c){var d=plDraws(c[0],c[1]);return {outs:d.outs,nuts:d.nuts,g:d.groups.map(function(x){return [x.cat,x.n,x.nut];}),p:d.p,u:d.unseen};});' % cases)
    with_outs = 0
    for (h, bd), g in zip(cases, got):
        c0 = cat(plo(h, bd)); groups = {}; outs = nuts = 0
        unseen = [c for c in range(52) if c not in h and c not in bd]
        for c in unseen:
            nb = bd + [c]; mine = plo(h, nb); c1 = cat(mine)
            ranks = [x >> 2 for x in nb]; most = max(ranks.count(x) for x in ranks)
            floor = 3 if most >= 3 else 1 if most == 2 else 0     # what every hand gets from the board alone
            if c1 > c0 and c1 >= 3 and c1 > floor:
                rest = [x for x in unseen if x != c]
                nut = all(best2(a, b, nb) >= mine for a, b in combinations(rest, 2))
                outs += 1; nuts += nut; gg = groups.setdefault(c1, [0, 0]); gg[0] += 1; gg[1] += nut
        want_g = sorted([[k, v[0], v[1]] for k, v in groups.items()], reverse=True)
        u = len(unseen)
        want_p = (1 - (u - outs) * (u - outs - 1) / (u * (u - 1))) if len(bd) == 3 else outs / u
        with_outs += outs > 0
        assert (g['outs'], g['nuts'], g['g'], g['u']) == (outs, nuts, want_g, u), ([name(c) for c in h], [name(c) for c in bd], g, want_g)
        assert abs(g['p'] - want_p) < 1e-9
    assert with_outs >= 8

def test_known_spots():
    e = engine(); setup(e)
    r = e.run('''var c=__t.cards;function g(h,b){return plGuideData(c(h),c(b),false);}
      var wrap=g("JsTs8d7c","9h6c2d"),flush=g("AhKh4c4d","Qh7h2c"),river=g("AsKs2c3d","QsJs9s4h8c"),pre=g("AsAhKsKh",""),aces=g("AsAhKsKh","");
      return {wrapOuts:wrap.draws.outs,wrapNuts:wrap.draws.nuts,flushNut:flush.draws.groups.filter(function(x){return x.cat===5;})[0],
        riverNuts:river.nutNow,riverDraws:river.draws,riverTop:river.tiers[0].name,preTop:pre.top,preShape:pre.shape};''')
    assert (r['wrapOuts'], r['wrapNuts']) == (13, 13), r     # J-10-8-7 on 9-6-2: the classic 13-card wrap, every out makes the nut straight
    assert r['flushNut'] == {'cat': 5, 'name': 'flush', 'n': 9, 'nut': 8}, r   # nut flush draw: 9 flush cards, but the 2 of hearts pairs the board
    assert r['riverNuts'] is False and r['riverDraws'] is None and r['riverTop'] == 'a straight flush, king high', r   # K-10 of spades, which you block
    assert r['preTop'] <= 2 and r['preShape'].startswith('Double-suited'), r

def test_board_trips_are_not_outs():
    e = engine(); setup(e)
    r = e.run('var c=__t.cards;return plDraws(c("AcJs9s4s"),c("QhQs5h")).groups.map(function(x){return [x.name,x.n];});')
    assert ['trips', 2] not in r, r     # a third queen on the board gives everyone trips, so it is not an out for a hand with no queen

def test_guide_renders_every_street_and_toggles():
    e = engine(); setup(e)
    r = e.run('''var n=0,err=null,seen={pre:0,flop:0,turn:0,river:0};S.settings.plGuide=true;
      for(var k=0;k<40;k++){PLH=null;PL.players.forEach(function(p){if(p.stack<PL.bb*30)p.stack=PL.buy;});
        try{plStart();for(var g=0;g<4000&&__t.q.length;g++){if(!PLH.done&&PLH.toAct===0&&!PLH.s[0].folded){plGuideRender();var t=$("po-guide").textContent;
            if(PLH.board.length===0&&t.indexOf("Before the flop")>=0)seen.pre++;if(PLH.board.length===3&&t.indexOf("Best hands possible")>=0)seen.flop++;
            if(PLH.board.length===4&&t.indexOf("Best hands possible")>=0)seen.turn++;if(PLH.board.length===5&&t.indexOf("You:")>=0)seen.river++;plAct(0,"call");}
          var f=__t.q.shift();f();}n++;}catch(x){err=String(x)+" "+x.stack;break;}}
      plGuideRender();var on=$("plo").classList.contains("gon");S.settings.plGuide=false;plGuideRender();var off=!$("plo").classList.contains("gon")&&$("po-guide").textContent.indexOf("Show hand guide")>=0;
      S.settings.plGuide=true;plGuideRender();return {n:n,err:err,seen:seen,on:on,off:off,back:$("plo").classList.contains("gon")};''')
    assert r['err'] is None, r['err']
    assert r['n'] == 40 and r['on'] and r['off'] and r['back'], r
    assert all(v > 0 for v in r['seen'].values()), r['seen']
    assert not e.errors, e.errors
