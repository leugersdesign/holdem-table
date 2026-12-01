"""Pineapple and Crazy Pineapple: three hole cards, one discard at the right moment, chips conserved, charts from the simulation."""
from harness import engine

def _play(e, game, seats, seed, n):
    return e.run('''seedRNG(%d);__t.table({seats:%d});T.game="%s";
      var late=0,early=0,three=0,orig=endHand,disc=0,wrong=0,flopSeen=0;
      var es=endStreet;endStreet=function(){
        if(H&&!H.done&&H.street===(T.game==="crazy"?1:0)&&!H.pineDone){var before=H.seats.filter(function(i){return H.s[i].three;}).length;
          var r=es.apply(this,arguments);if(H.pineDone&&before)disc++;return r;}
        if(H&&!H.done&&H.street>=(T.game==="crazy"?2:1))H.seats.forEach(function(i){if(H.s[i].three)late++;});
        return es.apply(this,arguments);};
      endHand=function(a){H.seats.forEach(function(i){var s=H.s[i];if(s.three)three++;if(s.cards.length!==2)wrong++;});
        if(H.board.length>=3)flopSeen++;return orig.apply(this,arguments);};
      var out=__t.play(%d);endHand=orig;endStreet=es;out.late=late;out.three=three;out.disc=disc;out.wrong=wrong;out.flopSeen=flopSeen;return out;''' % (seed, seats, game, n))

def _check(r):
    assert r['errors'] == 0 and r['drift'] == 0, r
    assert r['wrong'] == 0, r                      # every player ends the hand holding exactly two cards
    assert r['late'] == 0, r                       # nobody still holds three cards past the discard street
    assert r['disc'] > 0, r                        # the discard step actually ran

def test_pineapple_four_handed_conserves_chips_and_discards_before_the_flop():
    _check(_play(engine(), 'pine', 4, 31, 600))

def test_pineapple_heads_up_and_three_handed():
    _check(_play(engine(), 'pine', 2, 32, 400)); _check(_play(engine(), 'pine', 3, 33, 400))

def test_crazy_pineapple_discards_after_the_flop_betting():
    _check(_play(engine(), 'crazy', 4, 34, 600)); _check(_play(engine(), 'crazy', 2, 35, 400))

def test_three_cards_dealt_and_all_cards_unique():
    e = engine()
    r = e.run('''seedRNG(36);__t.table({seats:4});T.game="pine";var bad=0,dup=0;
      for(var k=0;k<200;k++){H=null;startHand();__t.q.length=0;var seen={};
        H.seats.forEach(function(i){var s=H.s[i];if(!s.three||s.three.length!==3)bad++;else{if(s.three.indexOf(s.cards[0])<0||s.three.indexOf(s.cards[1])<0)bad++;s.three.forEach(function(c){if(seen[c])dup++;seen[c]=1;});}});
        H.deck.forEach(function(c){if(seen[c])dup++;});H.done=true;}
      return {bad:bad,dup:dup};''')
    assert r == {'bad': 0, 'dup': 0}, r

def test_preflop_keep_is_the_best_two_by_equity():
    e = engine()
    r = e.run('''var c=__t.cards;return [codeOf(pineBestPre(c("AhKh2c"))),codeOf(pineBestPre(c("7s7d2c"))),codeOf(pineBestPre(c("AsKd7h")))];''')
    assert r == ['AKs', '77', 'AKo'], r

def test_crazy_flop_keep_prefers_made_hands_and_strong_draws():
    e = engine()
    r = e.run('''var c=__t.cards;return [
      codeOf(pineBestFlop(c("AhKd7c"),c("7d2s9h"))),
      codeOf(pineBestFlop(c("AhKh2c"),c("QhTh3s"))),
      codeOf(pineBestFlop(c("KsKd9c"),c("9h9s2d")))];''')
    assert r[0] in ('A7o', 'K7o'), r                 # keeps the pair (7), never the unpaired AK
    assert r[1] == 'AKs', r                        # nut flush draw plus gutshot over a bare deuce
    assert r[2] == 'K9o', r                        # trip nines (keep the 9) beat kings up on a paired board

def test_pineapple_charts_follow_the_simulation():
    e = engine()
    r = e.run('''seedRNG(37);__t.table({seats:4});T.game="pine";H=null;startHand();__t.q.length=0;
      var four={CO:pineChart("CO"),BTN:pineChart("BTN"),SB:pineChart("SB")};
      var first=inChart("CO","A9s"),btn=inChart("BTN","A9s"),sb=inChart("SB","K9s");H.done=true;
      __t.table({seats:2});T.game="pine";H=null;startHand();__t.q.length=0;var hu=pineChart("BTN"),hu2=inChart("BTN","K8o");H.done=true;
      T.game=undefined;var hold=inChart("CO","A9s");
      return {four:four,first:first,btn:btn,sb:sb,hu:hu,hu2:hu2,hold:hold};''')
    assert r['four'] == {'CO': 'UTG', 'BTN': 'UTG2', 'SB': 'UTG2'}, r
    assert r['first'] is False and r['btn'] is True and r['sb'] is False, r
    assert r['hu'] == 'BTN' and r['hu2'] is True, r
    assert r['hold'] is True, r                    # hold'em tables keep the normal charts

def test_hero_waits_for_the_discard_and_keeps_the_two_left():
    e = engine()
    r = e.run('''seedRNG(38);__t.table({seats:3});T.game="pine";T.players[0].hero=true;H=null;startHand();__t.q.length=0;
      H.seats.forEach(function(i){H.s[i].acted=true;H.s[i].sb=H.cur;});H.street=0;endStreet();__t.q.length=0;
      var waited=!!H.discardWait,board=H.board.length,t=H.s[0].three.slice(),others=H.seats.filter(function(i){return i!==0&&H.s[i].three;}).length;
      pineHeroDiscard(t[1]);__t.q.length=0;
      return {waited:waited,boardBefore:board,others:others,kept:H.s[0].cards.slice().sort(),want:[t[0],t[2]].sort(),three:H.s[0].three,board:H.board.length};''')
    assert r['waited'] and r['boardBefore'] == 0 and r['others'] == 0, r
    assert r['kept'] == r['want'] and r['three'] is None and r['board'] == 3, r
