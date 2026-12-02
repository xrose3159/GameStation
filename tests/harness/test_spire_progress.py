"""Exercise the actual private Java collector across non-monotone encounters.

Minimal engine objects make revival/summon transitions deterministic. Native
card-play validation separately checks that the production hooks feed this class.
"""
import os
from pathlib import Path
import shutil
import subprocess
import pytest


@pytest.mark.parametrize('net_hp',[False,True])
def test_native_collector_healing_summons_revival_and_distinct_a20_bosses(tmp_path,net_hp):
    root=Path(__file__).resolve().parents[2]
    sources={
        'com/megacrit/cardcrawl/core/CardCrawlGame.java': '''package com.megacrit.cardcrawl.core;
public class CardCrawlGame {public enum GameMode {GAMEPLAY};public static GameMode mode=GameMode.GAMEPLAY;}''',
        'com/megacrit/cardcrawl/monsters/AbstractMonster.java': '''package com.megacrit.cardcrawl.monsters;
public class AbstractMonster {public int maxHealth=100,currentHealth=100;public String id="normal";public boolean halfDead;}''',
        'com/megacrit/cardcrawl/actions/common/SuicideAction.java': '''package com.megacrit.cardcrawl.actions.common;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
public class SuicideAction {private AbstractMonster m;public SuicideAction(AbstractMonster monster){m=monster;}}''',
        'com/megacrit/cardcrawl/actions/common/SpawnMonsterAction.java': '''package com.megacrit.cardcrawl.actions.common;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
public class SpawnMonsterAction {private AbstractMonster m;public SpawnMonsterAction(AbstractMonster monster){m=monster;}}''',
        'com/megacrit/cardcrawl/rooms/AbstractRoom.java': '''package com.megacrit.cardcrawl.rooms;
import java.util.*;import com.megacrit.cardcrawl.monsters.AbstractMonster;
public class AbstractRoom {public enum RoomPhase {COMBAT,COMPLETE};public RoomPhase phase=RoomPhase.COMBAT;
 public static class Group {public List<AbstractMonster> monsters=new ArrayList<>();}public Group monsters=new Group();}''',
        'com/megacrit/cardcrawl/dungeons/AbstractDungeon.java': '''package com.megacrit.cardcrawl.dungeons;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
public class AbstractDungeon {public static class Player {public int currentHealth=80;public boolean isDead;}
 public static class Manager {public java.util.List<Object> actions=new java.util.ArrayList<>();}public static Manager actionManager=new Manager();
 public static class Node {public int y=0;}public static Player player=new Player();public static Node currMapNode=new Node();
 public static int actNum=1;public static AbstractRoom room;public static AbstractRoom getCurrRoom(){return room;}}''',
        'gamebench/ProgressCheck.java': '''package gamebench;
import com.megacrit.cardcrawl.monsters.AbstractMonster;import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.actions.common.*;
public class ProgressCheck {
 static class MonsterRoomBoss extends AbstractRoom {}
 static void eq(double got,double want){if(Math.abs(got-want)>1e-9)throw new AssertionError(got+" != "+want);}
 static AbstractMonster slime(String id,int hp){AbstractMonster m=new AbstractMonster();m.id=id;m.currentHealth=hp;m.maxHealth=hp;return m;}
 static void split(AbstractMonster parent,AbstractMonster a,AbstractMonster b){
  Progress.beforeTurn(parent);AbstractDungeon.actionManager.actions.add(new SuicideAction(parent));
  AbstractDungeon.actionManager.actions.add(new SpawnMonsterAction(a));AbstractDungeon.actionManager.actions.add(new SpawnMonsterAction(b));
  Progress.afterTurn(parent);parent.currentHealth=0;Progress.collect();
 }
 public static void main(String[] args){
  AbstractMonster m=new AbstractMonster();AbstractRoom r=new AbstractRoom();r.monsters.monsters.add(m);AbstractDungeon.room=r;
  Progress.collect();m.currentHealth=40;Progress.collect();eq(Progress.rooms.get("1:0").damage(),.6);
  m.currentHealth=90;r.monsters.monsters.add(new AbstractMonster());Progress.collect();eq(Progress.rooms.get("1:0").damage(),.6);
  if(Progress.rooms.get("1:0").pools.size()!=1)throw new AssertionError("Summon expanded denominator");
  m.currentHealth=30;Progress.collect();eq(Progress.rooms.get("1:0").damage(),.7);
  r.phase=AbstractRoom.RoomPhase.COMPLETE;Progress.collect();eq(Progress.rooms.get("1:0").damage(),1);
  AbstractMonster a=new AbstractMonster();a.id="AwakenedOne";Progress.Pool pool=new Progress.Pool(a);
  a.currentHealth=0;a.halfDead=true;pool.update();eq(pool.damage(),.5);
  pool.update();eq(pool.damage(),.5);a.currentHealth=100;a.halfDead=false;pool.update();eq(pool.damage(),.5);
  a.currentHealth=40;pool.update();eq(pool.damage(),.8);a.currentHealth=80;pool.update();eq(pool.damage(),.8);
  AbstractDungeon.currMapNode.y=1;AbstractRoom slimeRoom=new AbstractRoom();AbstractDungeon.room=slimeRoom;
  AbstractMonster boss=slime("SlimeBoss",100);slimeRoom.monsters.monsters.add(boss);Progress.collect();boss.currentHealth=40;Progress.collect();
  // Old queued summons, including identical families, must never be adopted.
  AbstractDungeon.actionManager.actions.add(new SpawnMonsterAction(slime("AcidSlime_L",999)));
  AbstractMonster acid=slime("AcidSlime_L",40),spike=slime("SpikeSlime_L",40);
  split(boss,spike,acid);Progress.Room sr=Progress.rooms.get("1:1");eq(sr.damage(),.6);
  spike.currentHealth=0;acid.currentHealth=20;Progress.collect();eq(sr.damage(),.9);
  AbstractMonster a1=slime("AcidSlime_M",20),a2=slime("AcidSlime_M",20);
  split(acid,a1,a2);eq(sr.damage(),.9);a1.currentHealth=0;Progress.collect();eq(sr.damage(),.95);
  a1.currentHealth=20;Progress.collect();eq(sr.damage(),.95);a2.currentHealth=0;Progress.collect();eq(sr.damage(),1);
  if(sr.pools.size()!=1 || sr.pools.get(0).children.size()!=2)throw new AssertionError("Split grew root denominator");
  // Two large slimes queue their turns before either suicide executes.
  AbstractDungeon.currMapNode.y=2;AbstractRoom pair=new AbstractRoom();AbstractDungeon.room=pair;
  AbstractMonster p=slime("AcidSlime_L",100),q=slime("AcidSlime_L",100);pair.monsters.monsters.add(p);pair.monsters.monsters.add(q);Progress.collect();
  p.currentHealth=40;q.currentHealth=30;
  AbstractMonster p1=slime("AcidSlime_M",40),p2=slime("AcidSlime_M",40),q1=slime("AcidSlime_M",30),q2=slime("AcidSlime_M",30);
  split(p,p1,p2);split(q,q1,q2);eq(Progress.rooms.get("1:2").damage(),.65);
  p1.currentHealth=0;p2.currentHealth=0;Progress.collect();eq(Progress.rooms.get("1:2").damage(),.85);
  q1.currentHealth=0;q2.currentHealth=0;Progress.collect();eq(Progress.rooms.get("1:2").damage(),1);
  AbstractDungeon.actNum=3;AbstractDungeon.currMapNode.y=15;MonsterRoomBoss first=new MonsterRoomBoss();
  first.monsters.monsters.add(new AbstractMonster());AbstractDungeon.room=first;Progress.collect();
  first.phase=AbstractRoom.RoomPhase.COMPLETE;Progress.collect();Progress.collect();
  if(Progress.bosses.size()!=1)throw new AssertionError("Repeated sampling fabricated second boss");
  MonsterRoomBoss second=new MonsterRoomBoss();second.monsters.monsters.add(new AbstractMonster());AbstractDungeon.room=second;Progress.collect();
  if(Progress.bosses.size()!=2 || Progress.bosses.get("act3b").complete)throw new AssertionError("Second boss inherited completion");
  AbstractDungeon.player.currentHealth=0;AbstractDungeon.player.isDead=true;second.phase=AbstractRoom.RoomPhase.COMPLETE;Progress.collect();
  if(Progress.bosses.get("act3b").complete)throw new AssertionError("Player death became victory");
  if(Progress.NET_HP){
   AbstractDungeon.player.currentHealth=1;AbstractDungeon.player.isDead=false;AbstractDungeon.actNum=4;
   AbstractDungeon.currMapNode.y=0;AbstractRoom rest=new AbstractRoom();rest.phase=AbstractRoom.RoomPhase.COMPLETE;
   AbstractDungeon.room=rest;Progress.collect();
   AbstractDungeon.currMapNode.y=2;AbstractRoom elite=new AbstractRoom();
   AbstractMonster shield=slime("SpireShield",100),spear=slime("SpireSpear",200);
   elite.monsters.monsters.add(shield);elite.monsters.monsters.add(spear);AbstractDungeon.room=elite;Progress.collect();
   shield.currentHealth=0;Progress.collect();eq(Progress.rooms.get("4:2").damage(),1./3);
   spear.currentHealth=0;elite.phase=AbstractRoom.RoomPhase.COMPLETE;Progress.collect();
   AbstractDungeon.currMapNode.y=3;MonsterRoomBoss heart=new MonsterRoomBoss();
   AbstractMonster h=slime("CorruptHeart",800);heart.monsters.monsters.add(h);AbstractDungeon.room=heart;Progress.collect();
   h.currentHealth=400;Progress.collect();eq(Progress.bosses.get("heart").damage(),.5);
   java.util.Map<String,Object> state=new java.util.LinkedHashMap<>();Progress.write(state);
   if(!Boolean.FALSE.equals(state.get("heart_defeated")))throw new AssertionError("Partial heart counted as victory");
   h.currentHealth=0;Progress.collect();Progress.write(state);
   if(!Boolean.FALSE.equals(state.get("heart_defeated")))throw new AssertionError("HP zero without settlement counted as victory");
   heart.phase=AbstractRoom.RoomPhase.COMPLETE;Progress.collect();Progress.write(state);
   if(!Boolean.TRUE.equals(state.get("heart_defeated")))throw new AssertionError("Native heart victory lost");
   if(!"spire-room-net-hp-v4".equals(state.get("progress_collector")))throw new AssertionError("Wrong collector version");
   AbstractDungeon.currMapNode.y=4;AbstractDungeon.room=new AbstractRoom();Progress.collect();
   if(Progress.rooms.containsKey("4:4"))throw new AssertionError("True victory screen earned another floor");
  }

 }
}''',
        'gamebench/Progress.java':(root/'integrations/native_spire/judge/Progress.java').read_text(),
    }
    if net_hp:
        sources['gamebench/ProgressCheck.java']=sources['gamebench/ProgressCheck.java'].replace(
            'eq(Progress.rooms.get("1:0").damage(),.6);\n  if',
            'eq(Progress.rooms.get("1:0").damage(),.1);\n  if').replace(
            'a.currentHealth=80;pool.update();eq(pool.damage(),.8);',
            'a.currentHealth=80;pool.update();eq(pool.damage(),.6);').replace(
            'a1.currentHealth=20;Progress.collect();eq(sr.damage(),.95);a2.currentHealth=0;Progress.collect();eq(sr.damage(),1);',
            'a1.currentHealth=20;Progress.collect();eq(sr.damage(),.9);a2.currentHealth=0;Progress.collect();eq(sr.damage(),.95);a1.currentHealth=0;Progress.collect();eq(sr.damage(),1);')
    for name,text in sources.items():
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
    classes=tmp_path/'classes';classes.mkdir()
    subprocess.run([os.getenv('JAVAC') or shutil.which('javac'),'-source','8','-target','8','-d',str(classes),
                    *[str(tmp_path/p) for p in sources]],check=True,capture_output=True)
    subprocess.run([shutil.which('java'),'-Dgamebench.spire.netHp='+str(net_hp).lower(),'-cp',str(classes),'gamebench.ProgressCheck'],check=True,capture_output=True)
