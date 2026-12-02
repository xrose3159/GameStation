package gamebench;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.rooms.AbstractRoom;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import java.util.*;

/** Private read-only progress. Splits conserve root HP mass; adds add none. */
public final class Progress {
    static final boolean NET_HP=Boolean.getBoolean("gamebench.spire.netHp");
    static final Map<String,Room> rooms=new LinkedHashMap<>(),bosses=new LinkedHashMap<>();
    static final Map<AbstractRoom,String> bossIdentity=new IdentityHashMap<>();
    static final Map<AbstractMonster,Set<Object>> turnQueues=new IdentityHashMap<>();
    // takeTurn constructs native children before the queued SuicideAction zeroes
    // the parent. Observe only actions added by this exact parent's turn.
    public static void beforeTurn(AbstractMonster parent){
        collect();Set<Object> old=Collections.newSetFromMap(new IdentityHashMap<Object,Boolean>());
        old.addAll(AbstractDungeon.actionManager.actions);turnQueues.put(parent,old);
    }
    public static void afterTurn(AbstractMonster parent){
        Set<Object> old=turnQueues.remove(parent);if(old==null)return;
        List<AbstractMonster> children=new ArrayList<>();boolean suicide=false;
        try {
            for(Object action:AbstractDungeon.actionManager.actions){
                if(old.contains(action))continue;
                String name=action.getClass().getName();
                if(!name.equals("com.megacrit.cardcrawl.actions.common.SuicideAction")
                    && !name.equals("com.megacrit.cardcrawl.actions.common.SpawnMonsterAction"))continue;
                java.lang.reflect.Field field=action.getClass().getDeclaredField("m");field.setAccessible(true);
                AbstractMonster target=(AbstractMonster)field.get(action);
                if(name.endsWith(".SuicideAction")){if(target==parent)suicide=true;}
                else if(suicide)children.add(target);
            }
        } catch(ReflectiveOperationException e){throw new IllegalStateException("Cannot verify native slime split provenance",e);}
        if(!suicide)return;
        if(children.size()!=2 || !validChildren(parent,children))throw new IllegalStateException("Unexpected native slime split sequence");
        Pool pool=null;
        for(Map<String,Room> ledger:Arrays.asList(rooms,bosses))for(Room room:ledger.values())
            for(Pool root:room.pools){Pool found=root.find(parent);if(found!=null)pool=found;}
        if(pool!=null)pool.split(children);
    }
    static boolean validChildren(AbstractMonster parent,List<AbstractMonster> children){
        String a=children.get(0).id,b=children.get(1).id;
        if("SlimeBoss".equals(parent.id))return ("SpikeSlime_L".equals(a)&&"AcidSlime_L".equals(b)) || ("AcidSlime_L".equals(a)&&"SpikeSlime_L".equals(b));
        String child="AcidSlime_L".equals(parent.id)?"AcidSlime_M":"SpikeSlime_L".equals(parent.id)?"SpikeSlime_M":"";
        return !child.isEmpty()&&child.equals(a)&&child.equals(b);
    }
    static class Pool {
        final AbstractMonster monster;final int maximum,phases;int phase=0;boolean awaitingRevive;
        final int[] minimum;
        final List<Pool> children=new ArrayList<>();
        Pool(AbstractMonster m){monster=m;maximum=Math.max(1,m.maxHealth);phases="AwakenedOne".equals(m.id)?2:1;minimum=new int[phases];Arrays.fill(minimum,maximum);}
        void update(){
            if(!children.isEmpty()){for(Pool child:children)child.update();return;}
            if(phases==2 && phase==0 && awaitingRevive && !monster.halfDead && monster.currentHealth>0)phase=1;
            int hp=Math.min(maximum,Math.max(0,monster.currentHealth));
            minimum[phase]=NET_HP?hp:Math.min(minimum[phase],hp);
            if(phases==2 && phase==0 && monster.halfDead){minimum[0]=0;awaitingRevive=true;}
        }
        Pool find(AbstractMonster target){if(monster==target)return this;for(Pool child:children){Pool found=child.find(target);if(found!=null)return found;}return null;}
        void split(List<AbstractMonster> descendants){
            if(!children.isEmpty())return;
            update();for(AbstractMonster child:descendants)children.add(new Pool(child));
        }
        double damage(){
            int remaining=0;for(int value:minimum)remaining+=value;
            double residual=remaining/(double)(maximum*phases);
            if(!children.isEmpty()){
                double size=0,damage=0;for(Pool child:children){size+=child.maximum;damage+=child.maximum*child.damage();}
                residual*=1-damage/size;
            }
            return 1.0-residual;
        }
    }
    static class Room {
        int act,row;boolean complete,combat;final List<Pool> pools=new ArrayList<>();
        void update(AbstractRoom room){
            if(room.phase==AbstractRoom.RoomPhase.COMBAT){combat=true;
                if(pools.isEmpty() && room.monsters!=null)for(AbstractMonster m:room.monsters.monsters)pools.add(new Pool(m));
            }
            for(Pool pool:pools)pool.update();
            if(room.phase==AbstractRoom.RoomPhase.COMPLETE && AbstractDungeon.player.currentHealth>0 && !AbstractDungeon.player.isDead)complete=true;
        }
        double damage(){
            if(complete && combat)return 1;
            double weighted=0,total=0;for(Pool p:pools){double size=p.maximum*p.phases;total+=size;weighted+=size*p.damage();}
            return total>0?weighted/total:0;
        }
    }
    public static void collect(){
        if(CardCrawlGame.mode!=CardCrawlGame.GameMode.GAMEPLAY || AbstractDungeon.player==null || AbstractDungeon.currMapNode==null)return;
        int act=AbstractDungeon.actNum,row=AbstractDungeon.currMapNode.y;
        if(act<1 || act>(NET_HP?4:3))return;
        AbstractRoom room=AbstractDungeon.getCurrRoom();if(room==null)return;
        boolean boss=room.getClass().getSimpleName().equals("MonsterRoomBoss");
        if(!boss && (row<0 || row>14))return;
        if(act==4 && !boss && row>2)return; // TrueVictoryRoom is not another map row.
        String key=act+":"+row;
        if(boss){
            key=bossIdentity.get(room);
            if(key==null){
                key=act==4?"heart":act<3?"act"+act:(bosses.containsKey("act3a")?"act3b":"act3a");
                if(act==4 && (room.monsters==null || room.monsters.monsters.size()!=1 || !"CorruptHeart".equals(room.monsters.monsters.get(0).id)))
                    throw new IllegalStateException("Act IV boss is not the native Corrupt Heart");
                bossIdentity.put(room,key);
            }
        }
        Map<String,Room> ledger=boss?bosses:rooms;
        Room value=ledger.get(key);if(value==null){value=new Room();value.act=act;value.row=row;ledger.put(key,value);}
        value.update(room);
    }
    public static void write(Map<String,Object> state){
        collect();List<Map<String,Object>> rows=new ArrayList<>(),bossRows=new ArrayList<>();
        for(Room room:rooms.values()){
            Map<String,Object> r=new LinkedHashMap<>();r.put("act",room.act);r.put("row",room.row);r.put("complete",room.complete);r.put("combat",room.combat);r.put("effective_damage_fraction",room.damage());rows.add(r);
        }
        for(String id:NET_HP?Arrays.asList("act1","act2","act3a","act3b","heart"):Arrays.asList("act1","act2","act3a","act3b")){
            Room room=bosses.get(id);Map<String,Object> r=new LinkedHashMap<>();r.put("id",id);r.put("entered",room!=null);r.put("killed",room!=null&&room.complete);r.put("effective_damage_fraction",room==null?0:room.damage());bossRows.add(r);
        }
        state.put("heart_defeated",NET_HP&&bosses.containsKey("heart")&&bosses.get("heart").complete);
        state.put("progress_collector",NET_HP?"spire-room-net-hp-v4":"spire-room-hp-v2");state.put("rooms",rows);state.put("bosses",bossRows);
    }
}
