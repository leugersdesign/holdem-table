"""Big-field turbo freerolls: your table is real, the rest of the field is simulated. Chips are conserved between your
table and the field's pool, seats plus players elsewhere always equal the players left, finishing places are exact and
unique, the blinds follow the clock, and a run reaches the money, the final table and a winner."""
from harness import engine

RUN = '''function frRun(id,seed,extra,maxHands){seedRNG(seed);var ev=EV(id);S.tour=makeFr(ev);T=S.tour;
  T.players[0].hero=false;T.players[0].arch="tag";T.players[0].skill="regular";T.players[0].st=Object.assign({},ARCH.tag.st);T.players[0].name="HeroBot";
  if(extra){T.players[0].stack+=extra;T.fr.total+=extra;}
  var out={hands:0,drift:0,count:0,errors:0,places:{},dupPlace:0,maxLevel:0,ft:false,itm:false,blindsOk:true,place:0,left:ev.field,minField:ev.field};
  for(var h=0;h<(maxHands||4000);h++){
    var tbl=T.players.reduce(function(a,p){return a+p.stack;},0);if(tbl+T.fr.pool!==T.fr.total)out.drift++;
    H=null;try{startHand();__t.drain();}catch(e){out.errors++;out.err=String(e&&e.stack||e);break;}
    var bl=frLevel(Math.floor((T.fr.clock-(T.over?0:EV(id).handSec))/EV(id).lvlSec));
    if(!H||!H.done){out.errors++;break;}
    out.hands++;out.maxLevel=Math.max(out.maxLevel,T.level);if(T.sb!==frLevel(T.level)[0]||T.bb!==frLevel(T.level)[1])out.blindsOk=false;
    T.players.forEach(function(p){if(p.out&&p.place&&!p._seen){p._seen=1;if(out.places[p.place])out.dupPlace++;out.places[p.place]=1;}});
    var cnt=T.players.filter(function(p){return !p.out;}).length;if(cnt+T.fr.others!==T.fr.left)out.count++;
    if(T.fr.ft)out.ft=true;if(T.fr.itm)out.itm=true;out.minField=Math.min(out.minField,T.fr.left);
    if(T.players[0].out){out.place=T.players[0].place;break;}
    if(T.fr.left===1){out.place=1;break;}
  }
  out.left=T.fr.left;out.places=Object.keys(out.places).length;return out;}'''

def test_chips_and_players_balance_through_a_whole_freeroll():
    e = engine(fresh=True)
    for seed in (11, 12, 13):
        r = e.run(RUN + 'return frRun("hyper",%d,0);' % seed)
        assert r['errors'] == 0 and r['drift'] == 0 and r['count'] == 0 and r['dupPlace'] == 0, r
        assert 1 <= r['place'] <= 180 and r['blindsOk'], r

def test_a_deep_run_reaches_the_bubble_the_final_table_and_a_winner():
    e = engine(fresh=True)
    r = e.run(RUN + 'return frRun("hyper",21,150000);')
    assert r['errors'] == 0 and r['drift'] == 0 and r['count'] == 0 and r['dupPlace'] == 0, r
    assert r['itm'] and r['ft'] and r['place'] <= 6, r
    assert r['maxLevel'] >= 8, r                          # a turbo field busts on the clock, not in a handful of hands

def test_the_big_field_thins_out_at_a_believable_pace():
    e = engine(fresh=True)
    r = e.run(RUN + 'return frRun("turbo",31,60000,60);')   # first 60 hands, about 35 minutes of a 500-player turbo
    assert r['errors'] == 0 and r['drift'] == 0 and r['count'] == 0, r
    assert 150 <= r['minField'] <= 420, r                 # freerolls lose a big share of the field early, but not all of it

def test_payouts_and_the_lobby_entries():
    r = engine().run('''var t=EV("turbo"),h=EV("hyper");return {tp:t.pay.length,hp:h.pay.length,t1:t.pay[0],tmin:t.pay[t.pay.length-1],
      desc:t.pay.every(function(x,i,a){return i===0||x<=a[i-1];}),sum:t.pay.reduce(function(a,b){return a+b;},0),mtt:!!(t.mtt&&h.mtt),buy:t.buy+h.buy};''')
    assert r['tp'] == 60 and r['hp'] == 22 and r['desc'] and r['mtt'] and r['buy'] == 0, r
    assert 950 <= r['sum'] <= 1050 and r['tmin'] >= 1 and r['t1'] > 100, r
