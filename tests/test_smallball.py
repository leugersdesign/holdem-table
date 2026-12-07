"""Small ball: the grading follows the rules from Negreanu's small-ball chapter, the flowchart and the grade always agree,
and live hands are read correctly (which spot, which answer the hero's action was)."""
from harness import engine

RAND = '''var RK="23456789TJQKA",SU="shdc";function deck(){var d=[];for(var r=0;r<13;r++)for(var s=0;s<4;s++)d.push(RK[r]+SU[s]);return d;}
function deal(n){var d=deck(),o=[];for(var i=0;i<n;i++)o.push(d.splice(Math.floor(RNG()*d.length),1)[0]);return o;}
function pick(a){return a[Math.floor(RNG()*a.length)];}
var X=SB._t,TABS={open:"pre",face:"pre",flop:"flop",turn:"turn",bet:"bet",river:"river"};
function agree(r){var p=SB.auto(SB.FC[TABS[r.d]],r.f);return !!(p.leaf.k&&p.leaf.k.some(function(k){return r.g.best.indexOf(k)>=0;}));}'''

def test_the_flowchart_and_the_grade_always_agree():
    r = engine().run(RAND + '''seedRNG(7);var bad=[],n=0;
      for(var i=0;i<4000;i++){var c=deal(7),h=c.slice(0,2),pos=pick(["UTG","UTG1","MP","HJ","CO","BTN","SB","BB"]),opp=pick(["casual","tight"]),list=[
        X.openG({h:h,pos:pos,st:pick([8,18,40,100])}),
        X.limpG({h:h,pos:pos,limpers:1+Math.floor(RNG()*3),st:100}),
        X.faceRG({h:h,opp:opp,ip:RNG()<0.5,bb:pos==="BB",sb:pos==="SB",d10:RNG()<0.6,vi:Math.floor(RNG()*3),vp:"CO",st:100,pct:3}),
        X.vs3G({h:h,ip:RNG()<0.5,d10:RNG()<0.5,minr:RNG()<0.2,pct:8}),
        X.coldG({h:h}),
        X.cbetG({h:h,b:c.slice(2,5),ip:RNG()<0.5,mu:RNG()<0.3,opp:opp,pot:7}),
        X.turnG({h:h,b:c.slice(2,6),ip:RNG()<0.5,opp:opp,pot:14,float:RNG()<0.3}),
        X.faceG({h:h,b:c.slice(2,2+pick([3,4,5])),opp:opp,raised:RNG()<0.2,ip:RNG()<0.5,mu:false,pot:20,call:pick([3,5,8,10])}),
        X.riverG({h:h,b:c.slice(2,7),ip:RNG()<0.5,opp:opp,sl:RNG()<0.5,pot:26})];
        list.forEach(function(r){n++;if(!agree(r)&&bad.length<5)bad.push([r.d,JSON.stringify(r.f),r.g.best]);});}
      return {n:n,bad:bad};''')
    assert r['n'] == 36000 and r['bad'] == [], r

def test_preflop_rules_from_the_book():
    r = engine().run(RAND + '''function b(r){return r.g.best.join("/");}return {
      openAKo:b(X.openG({h:["As","Kd"],pos:"UTG",st:100})),
      openK7s:b(X.openG({h:["Ks","7s"],pos:"BTN",st:100})),
      open65sShort:b(X.openG({h:["6s","5s"],pos:"CO",st:18})),
      openQQshove:b(X.openG({h:["Qs","Qd"],pos:"MP",st:8})),
      kjoVsRaise:b(X.faceRG({h:["Ks","Jd"],ip:true,bb:false,sb:false,d10:true,vi:1,vp:"MP",st:100,pct:3})),
      kjsVsRaise:b(X.faceRG({h:["Ks","Js"],ip:true,bb:false,sb:false,d10:true,vi:1,vp:"MP",st:100,pct:3})),
      sevensDeep:b(X.faceRG({h:["7s","7d"],ip:true,bb:false,sb:false,d10:true,vi:0,vp:"UTG",st:100,pct:3})),
      sevensShallow:b(X.faceRG({h:["7s","7d"],ip:true,bb:false,sb:false,d10:false,vi:0,vp:"UTG",st:20,pct:15})),
      acesVsRaise:b(X.faceRG({h:["As","Ad"],opp:"tight",ip:true,bb:false,sb:false,d10:true,vi:1,vp:"MP",st:100,pct:3})),
      queensVsCasual:b(X.faceRG({h:["Qs","Qd"],opp:"casual",ip:true,bb:false,sb:false,d10:true,vi:1,vp:"MP",st:100,pct:3})),
      akVsCasual:b(X.faceRG({h:["As","Kd"],opp:"casual",ip:false,bb:true,sb:false,d10:true,vi:0,vp:"UTG",st:100,pct:3})),
      akVsTight:b(X.faceRG({h:["As","Kd"],opp:"tight",ip:true,bb:false,sb:false,d10:true,vi:0,vp:"UTG",st:100,pct:3})),
      jacksVsCasual:b(X.faceRG({h:["Js","Jd"],opp:"casual",ip:true,bb:false,sb:false,d10:true,vi:1,vp:"MP",st:100,pct:3})),
      qjVs3bet:b(X.vs3G({h:["Qs","Jd"],ip:true,d10:true,minr:false,pct:8})),
      minReraise:b(X.vs3G({h:["Qs","Jd"],ip:false,d10:true,minr:true,pct:3})),
      kqragFirstIn:b(X.openG({h:["Ks","5s"],pos:"BTN",st:100})),
      limpersAKo:b(X.limpG({h:["As","Kd"],pos:"MP",limpers:2,st:100})),
      limpers55:b(X.limpG({h:["5s","5d"],pos:"MP",limpers:2,st:100}))};''')
    assert r['openAKo'] == 'r25' and r['openK7s'] == 'fold'
    assert r['open65sShort'] == 'limp' and r['openQQshove'] == 'allin'
    assert r['kjoVsRaise'] == 'fold' and r['kjsVsRaise'] == 'call'          # offsuit paints fold to a raise unless suited
    assert r['sevensDeep'] == 'call' and r['sevensShallow'] == 'fold'       # the 10% rule
    assert r['acesVsRaise'] == 'call'                                        # vs a tight opener: seldom reraise, even with aces
    assert r['queensVsCasual'] == '3b3/3b4' and r['akVsCasual'] == '3b3/3b4'  # value reraise vs casual players
    assert r['akVsTight'] == 'call' and r['jacksVsCasual'] == 'call'
    assert r['qjVs3bet'] == 'fold' and r['minReraise'] == 'call'
    assert r['kqragFirstIn'] == 'fold' and r['limpersAKo'] == 'r35' and r['limpers55'] == 'limp'

def test_postflop_rules_from_the_book():
    r = engine().run(RAND + '''function b(r){return r.g.best.join("/");}return {
      cbetAir:b(X.cbetG({h:["7s","6s"],b:["Kd","4c","2h"],ip:true,mu:false,opp:"tight",pot:7})),
      cbetAirHigh:b(X.cbetG({h:["7s","6s"],b:["Kd","Qc","Jh"],ip:true,mu:false,opp:"tight",pot:7})),
      cbetOop:b(X.cbetG({h:["7s","6s"],b:["Kd","4c","2h"],ip:false,mu:false,opp:"tight",pot:7})),
      overpairPaired:b(X.cbetG({h:["Qs","Qd"],b:["Kd","Kc","4h"],ip:true,mu:false,opp:"tight",pot:7})),
      overpairTurn:b(X.turnG({h:["Js","Jd"],b:["8d","6c","4h","8s"],ip:true,opp:"tight",pot:14})),
      overpairTurnCasual:b(X.turnG({h:["Js","Jd"],b:["8d","6c","4h","8s"],ip:true,opp:"casual",pot:14})),
      setTurnCasual:b(X.turnG({h:["8h","8c"],b:["8d","6c","4h","Ks"],ip:true,opp:"casual",pot:14})),
      cbetWetAir:b(X.cbetG({h:["As","Qd"],b:["5h","6h","2c"],ip:true,mu:false,opp:"tight",pot:7})),
      cbetDryTptk:b(X.cbetG({h:["As","Kd"],b:["Kc","7d","2h"],ip:true,mu:false,opp:"casual",pot:7})),
      riverNutsCasual:b(X.riverG({h:["Ah","Kh"],b:["Qh","Jh","Th","2s","3d"],ip:true,opp:"casual",sl:false,pot:26})),
      riverPairCasual:b(X.riverG({h:["As","Kd"],b:["Kh","8c","3s","2d","5c"],ip:true,opp:"casual",sl:false,pot:26})),
      riverPairTight:b(X.riverG({h:["As","Kd"],b:["Kh","8c","3s","2d","5c"],ip:true,opp:"tight",sl:false,pot:26})),
      floatTurn:b(X.turnG({h:["Ts","Js"],b:["Ad","9c","2h","3d"],ip:true,opp:"casual",pot:14,float:true})),
      tptkPotBet:b(X.faceG({h:["As","Kd"],b:["Kh","8c","3s","2d"],opp:"casual",pot:40,call:20,ip:true})),
      tptkSmallBet:b(X.faceG({h:["As","Kd"],b:["Kh","8c","3s","2d"],opp:"casual",pot:26,call:6,ip:true})),
      onePairRaised:b(X.faceG({h:["8s","8d"],b:["Jh","6c","4s"],opp:"casual",raised:true,pot:40,call:12,ip:true})),
      riverBluff:b(X.riverG({h:["7s","6s"],b:["Kd","4c","2h","Js","9d"],ip:true,opp:"casual",sl:false,pot:26}))};''')
    assert r['cbetAir'] == 'b33' and r['cbetAirHigh'] == 'check' and r['cbetOop'] == 'check'   # a third of the pot on dry boards
    assert r['cbetWetAir'] == 'b50/b75' and r['cbetDryTptk'] == 'b33'
    assert r['overpairTurnCasual'] == 'b75' and r['setTurnCasual'] == 'b75/b100'             # bigger value vs stations
    assert r['riverNutsCasual'] == 'b75/b100' and r['riverPairCasual'] == 'b50/b75' and r['riverPairTight'] == 'check'
    assert r['overpairPaired'] == 'check' and r['overpairTurn'] == 'check' and r['floatTurn'] == 'b50'
    assert r['tptkPotBet'] == 'fold' and r['tptkSmallBet'] == 'call'
    assert r['onePairRaised'] == 'fold' and r['riverBluff'] == 'check'

def test_live_spots_are_read_from_the_table():
    r = engine().run('''var out={};
      __t.preSpot({hero:"AsKd",pos:"CO",opps:[{arch:"station",pos:"UTG"},{arch:"tag",pos:"BTN"},{arch:"nit",pos:"SB"},{arch:"limper",pos:"BB"}],actions:[{i:1,a:"call"}]});H.button=2;
      out.limp=SB.spot().f.k;
      __t.preSpot({hero:"AsKd",pos:"CO",opps:[{arch:"station",pos:"UTG"},{arch:"tag",pos:"BTN"},{arch:"nit",pos:"SB"},{arch:"limper",pos:"BB"}],actions:[{i:1,a:"fold"}]});H.button=2;H.s[1].folded=true;
      out.open=SB.spot().f.k;out.openKey=SB._t.keyOf(["raise",5],SB.spot());
      __t.preSpot({hero:"7s7d",pos:"BTN",opps:[{arch:"station",pos:"UTG"},{arch:"tag",pos:"CO"},{arch:"nit",pos:"SB"},{arch:"limper",pos:"BB"}],actions:[{i:1,a:"raise",to:3}]});H.button=0;
      var f=SB.spot();out.face=f.f.k;out.faceIp=f.f.stay;out.faceBest=f.g.best.join("/");
      __t.preSpot({hero:"7s7d",pos:"CO",opps:[{arch:"station",pos:"UTG"},{arch:"tag",pos:"BTN"},{arch:"nit",pos:"SB"},{arch:"limper",pos:"BB"}],actions:[{i:0,a:"raise",to:2.5},{i:2,a:"raise",to:5}]});H.button=2;
      out.vs3=SB.spot().f.k;out.minr=SB.spot().f.minr;
      __t.spot({hero:"AsKd",board:"Kh8c3s",opps:[{arch:"station"}],pot:20,toCall:10});out.bet=SB.spot().f.k;out.raiseKey=SB._t.keyOf(["raise",30],SB.spot());
      __t.spot({hero:"AsKd",board:"Kh8c3s",opps:[{arch:"station"}],pot:20,toCall:0});out.flop=SB.spot().f.k;out.betKey=SB._t.keyOf(["raise",10],SB.spot());
      return out;''')
    assert r['limp'] == 'limp' and r['open'] == 'open' and r['openKey'] == 'r25', r
    assert r['face'] == 'face' and r['faceIp'] is True and r['faceBest'] == 'call', r
    assert r['vs3'] == 'vs3' and r['minr'] is True, r
    assert r['bet'] == 'bet' and r['raiseKey'] == 'rz' and r['flop'] == 'flop' and r['betKey'] == 'b50', r

def test_every_hero_decision_in_a_session_is_graded_and_counted():
    r = engine().run('''seedRNG(31);__t.table({seats:6});T.players[0].hero=true;S.sb=null;var dec=0,hands=0;
      for(var k=0;k<120;k++){T.players.forEach(function(p){if(p.stack<T.bb*20)p.stack=T.buy;});H=null;startHand();var g=0;
        while(!H.done&&g<400){g++;if(H.toAct===0&&canAct(0)&&H.seats.indexOf(0)>=0&&legal(0)&&!__t.q.length){}
          var f=__t.q.shift();if(f)f();else if(H.toAct===0&&canAct(0)){var L=legal(0),sp=SB.spot();if(sp){var k2=sp.g.best[0];
              var d=k2==="fold"?(L.toCall>0?["fold"]:["check"]):k2==="check"||k2==="limp"||k2==="call"?(L.toCall>0?["call"]:["check"]):["raise",Math.max(L.minTo,Math.min(L.maxTo,Math.round(H.cur>0?H.cur*2.5:potTotal()*0.6)))];
              heroDo(d);dec++;}else break;}else break;}
        hands++;}
      var st=S.sb||{};return {dec:dec,n:st.n,best:st.best,hands:hands};''')
    assert r['dec'] > 50 and r['n'] == r['dec'], r


def test_range_charts_grade_every_starting_hand_in_the_spot():
    r = engine().run('''var X=SB._t,L=function(rg,lab){var c=rg.cells.filter(function(x){return x.lab===lab;})[0];return c&&c.k;};
      var pre=X.rangeOf("openG",{pos:"BTN",st:100}),post=X.rangeOf("cbetG",{b:["Kc","7d","2h"],ip:true,mu:false,opp:"casual",pot:7}),
          blocked=X.rangeOf("riverG",{b:["As","Ah","Ad","Kc","Kd"],ip:true,opp:"tight",sl:false,pot:20});
      var me=__t.preSpot({hero:"7s7d",pos:"CO",opps:[{arch:"station",pos:"BTN"},{arch:"nit",pos:"SB"},{arch:"tag",pos:"BB"}],actions:[]});var sp=SB.spot();
      return {n:pre.cells.length,AA:L(pre,"AA"),o72:L(pre,"72o"),AKo:L(post,"AKo"),keys:post.keys,aa:L(blocked,"AA"),live:!!(sp.gn&&sp.gc&&X.rangeOf(sp.gn,sp.gc).cells.length===169)};''')
    assert r['n'] == 169 and r['AA'] in ('r25', 'r35', 'r25/r35') and r['o72'] == 'fold', r
    assert r['AKo'] == 'b33' and len(r['keys']) >= 2, r          # top pair good kicker, dry board: a third of the pot
    assert r['aa'] is None and r['live'], r                       # no aces left: the AA cell is empty


def test_opponents_show_at_showdown_and_when_you_win():
    r = engine().run('''seedRNG(5);__t.table({seats:6});T.players[0].hero=true;H=null;startHand();
      H.seats.forEach(function(i){if(i)H.s[i].folded=true;});H.s[0].folded=false;
      H.hist=[{i:2,st:0,a:"call"},{i:3,st:0,a:"fold"},{i:4,st:1,a:"check"},{i:4,st:1,a:"fold"}];
      H.winners={0:10};H.showdown=false;var won=revealList();
      H.winners={2:10};var lost=revealList();
      H.s[2].folded=false;H.showdown=true;var sd=revealList();
      return {won:won,lost:lost,sd:sd};''')
    assert r['won'] == {'2': 'forced', '4': 'forced'}, r     # put chips in or saw the flop: forced to show
    assert r['lost'] == {} and r['sd'] == {'2': 'show'}, r
