package gamebench;
import com.badlogic.gdx.Gdx;
import com.google.gson.Gson;
import com.megacrit.cardcrawl.dungeons.AbstractDungeon;
import com.megacrit.cardcrawl.core.CardCrawlGame;
import com.megacrit.cardcrawl.core.Settings;
import com.megacrit.cardcrawl.cards.AbstractCard;
import com.megacrit.cardcrawl.cards.CardGroup;
import com.megacrit.cardcrawl.monsters.AbstractMonster;
import com.megacrit.cardcrawl.helpers.Hitbox;
import com.megacrit.cardcrawl.ui.panels.EnergyPanel;
import com.megacrit.cardcrawl.actions.GameActionManager;
import com.megacrit.cardcrawl.events.RoomEventDialog;
import com.megacrit.cardcrawl.events.GenericEventDialog;
import java.util.*; import java.nio.file.*; import java.nio.charset.StandardCharsets; import java.lang.reflect.Field;
/** Player-knowable whitelist. Never serializes game objects or random generators. */
public final class PublicSpire {
 static Object get(Object o,String name) {if(o==null)return null;for(Class<?> c=o.getClass();c!=null;c=c.getSuperclass())try{Field f=c.getDeclaredField(name);f.setAccessible(true);return f.get(o);}catch(NoSuchFieldException e){}catch(Exception e){return null;}return null;}
 static Map<String,Object> map(Object... p){Map<String,Object> m=new LinkedHashMap<>();for(int i=0;i<p.length;i+=2)m.put((String)p[i],p[i+1]);return m;}
 static List<Integer> xy(Object o){Object h=o instanceof Hitbox?o:get(o,"hb");if(!(h instanceof Hitbox))return null;Hitbox b=(Hitbox)h;int x=Math.round(b.cX),y=Math.round(Settings.HEIGHT-b.cY);return x>=0&&y>=0&&x<Settings.WIDTH&&y<Settings.HEIGHT?Arrays.asList(x,y):null;}
 static Map<String,Object> card(AbstractCard c,boolean position){Map<String,Object> m=map("id",c.uuid.toString(),"card_id",c.cardID,"name",c.name,"description",c.rawDescription,"cost",c.cost,"cost_for_turn",c.costForTurn,"damage",c.damage<0?c.baseDamage:c.damage,"block",c.block<0?c.baseBlock:c.block,"magic",c.magicNumber<0?c.baseMagicNumber:c.magicNumber,"upgrades",c.timesUpgraded,"target",String.valueOf(c.target));if(position)m.put("xy",xy(c));return m;}
 static List<Map<String,Object>> cards(CardGroup g,boolean position,boolean unordered){List<Map<String,Object>> l=new ArrayList<>();if(g!=null)for(AbstractCard c:g.group)l.add(card(c,position));if(unordered)Collections.sort(l,Comparator.comparing(x->String.valueOf(x.get("id"))));return l;}
 static List<Map<String,Object>> objects(Iterable<?> list,String... names){List<Map<String,Object>> l=new ArrayList<>();if(list!=null)for(Object o:list){Map<String,Object> m=new LinkedHashMap<>();for(String n:names){Object v=get(o,n);if(v==null||v instanceof String||v instanceof Number||v instanceof Boolean)m.put(n,v);}l.add(m);}return l;}
 static void options(List<Map<String,Object>> out,Object list,String prefix){if(!(list instanceof Iterable))return;int i=0;for(Object o:(Iterable<?>)list){List<Integer> p=xy(o);if(p!=null)out.add(map("id",prefix+":"+(i++),"text",get(o,"msg"),"disabled",get(o,"isDisabled"),"xy",p));}}
 public static void write(Path path) throws Exception {
  Map<String,Object> s=map("schema","spire-player-v1","sampled_at_ms",System.currentTimeMillis(),"screen",String.valueOf(AbstractDungeon.screen));
  if(AbstractDungeon.player!=null&&CardCrawlGame.mode==CardCrawlGame.GameMode.GAMEPLAY){
   s.put("floor",AbstractDungeon.floorNum);s.put("act",AbstractDungeon.actNum);s.put("turn",GameActionManager.turn);
   s.put("hp",AbstractDungeon.player.currentHealth);s.put("max_hp",AbstractDungeon.player.maxHealth);s.put("block",AbstractDungeon.player.currentBlock);s.put("gold",AbstractDungeon.player.gold);s.put("energy",EnergyPanel.totalCount);
   s.put("deck",cards(AbstractDungeon.player.masterDeck,false,true));s.put("hand",cards(AbstractDungeon.player.hand,true,false));
   s.put("draw_pile_unordered",cards(AbstractDungeon.player.drawPile,false,true));s.put("discard",cards(AbstractDungeon.player.discardPile,false,true));s.put("exhaust",cards(AbstractDungeon.player.exhaustPile,false,true));
   s.put("relics",objects(AbstractDungeon.player.relics,"relicId","name","description","counter"));s.put("powers",objects(AbstractDungeon.player.powers,"ID","name","description","amount"));
   List<Map<String,Object>> potions=new ArrayList<>();int pi=0;for(Object p:AbstractDungeon.player.potions)potions.add(map("id","potion:"+(pi++),"name",get(p,"name"),"description",get(p,"description"),"target_required",get(p,"targetRequired"),"xy",xy(p)));s.put("potions",potions);
   List<Map<String,Object>> enemies=new ArrayList<>(),choices=new ArrayList<>();
   if(AbstractDungeon.currMapNode!=null){
    s.put("room",AbstractDungeon.getCurrRoom().getClass().getSimpleName());s.put("phase",String.valueOf(AbstractDungeon.getCurrRoom().phase));
    if(AbstractDungeon.getCurrRoom().monsters!=null){int i=0;for(AbstractMonster m:AbstractDungeon.getCurrRoom().monsters.monsters){int index=i++;if(m.isDead||m.escaped)continue;
     Map<String,Object> e=map("id","enemy:"+index,"name",m.name,"hp",m.currentHealth,"max_hp",m.maxHealth,"block",m.currentBlock,"xy",xy(m),"powers",objects(m.powers,"ID","name","description","amount"));
     if(!AbstractDungeon.player.hasRelic("Runic Dome")&&m.intentAlpha>0){e.put("intent",String.valueOf(m.intent));e.put("intent_damage",m.getIntentDmg());Object tip=get(m,"intentTip");e.put("intent_description",get(tip,"body"));}else e.put("intent",null);
     enemies.add(e);
    }}
    Object event=AbstractDungeon.getCurrRoom().event;
    if("NONE".equals(String.valueOf(AbstractDungeon.screen))&&event!=null){if(RoomEventDialog.waitForInput)options(choices,RoomEventDialog.optionList,"dialog");if(GenericEventDialog.waitForInput)options(choices,get(get(event,"imageEventText"),"optionList"),"image");}
   }
   s.put("enemies",enemies);
   String screen=String.valueOf(AbstractDungeon.screen);
   Iterable<AbstractCard> visible=null;
   if("CARD_REWARD".equals(screen))visible=AbstractDungeon.cardRewardScreen.rewardGroup;
   if("GRID".equals(screen)&&AbstractDungeon.gridSelectScreen.targetGroup!=null)visible=AbstractDungeon.gridSelectScreen.targetGroup.group;
   if("HAND_SELECT".equals(screen))visible=AbstractDungeon.player.hand.group;
   if(visible!=null)for(AbstractCard c:visible)if(xy(c)!=null){Map<String,Object> v=card(c,true);v.put("text",c.name);choices.add(v);}
   if("COMBAT_REWARD".equals(screen))for(Object reward:AbstractDungeon.combatRewardScreen.rewards){if(Boolean.TRUE.equals(get(reward,"isDone")))continue;List<Integer> p=xy(reward);if(p!=null)choices.add(map("id","reward:"+choices.size(),"text",get(reward,"text"),"xy",p));}
   if("MAP".equals(screen)&&AbstractDungeon.map!=null)for(java.util.ArrayList<com.megacrit.cardcrawl.map.MapRoomNode> row:AbstractDungeon.map)for(com.megacrit.cardcrawl.map.MapRoomNode node:row){List<Integer> p=xy(node);if(p!=null&&node.hasEdges())choices.add(map("id","map:"+node.x+":"+node.y,"text",node.room==null?"?":node.room.getClass().getSimpleName(),"xy",p));}
   if("NONE".equals(screen)&&AbstractDungeon.currMapNode!=null){Object ui=get(AbstractDungeon.getCurrRoom(),"campfireUI");Object options=get(ui,"buttons");if(options instanceof Iterable)for(Object option:(Iterable<?>)options){List<Integer> p=xy(option);if(p!=null)choices.add(map("id","rest:"+choices.size(),"text",get(option,"label"),"description",get(option,"description"),"disabled",!Boolean.TRUE.equals(get(option,"usable")),"xy",p));}}
   if("SHOP".equals(screen)){
    for(AbstractCard c:AbstractDungeon.shopScreen.coloredCards)if(xy(c)!=null){Map<String,Object> v=card(c,true);v.put("text",c.name);v.put("price",c.price);choices.add(v);}
    for(AbstractCard c:AbstractDungeon.shopScreen.colorlessCards)if(xy(c)!=null){Map<String,Object> v=card(c,true);v.put("text",c.name);v.put("price",c.price);choices.add(v);}
    for(String kind:Arrays.asList("relics","potions")){Object store=get(AbstractDungeon.shopScreen,kind);if(store instanceof Iterable)for(Object entry:(Iterable<?>)store){Object object=get(entry,kind.equals("relics")?"relic":"potion");List<Integer> p=xy(object);if(p!=null)choices.add(map("id","shop:"+choices.size(),"text",get(object,"name"),"description",get(object,"description"),"price",get(entry,"price"),"xy",p));}}
   }
   s.put("choices",choices);
   s.put("end_turn_enabled",AbstractDungeon.overlayMenu!=null&&AbstractDungeon.overlayMenu.endTurnButton.enabled);
   s.put("end_turn_xy",AbstractDungeon.overlayMenu==null?null:xy(AbstractDungeon.overlayMenu.endTurnButton));
   s.put("potion_use_xy",xy(get(AbstractDungeon.topPanel.potionUi,"hbTop")));
  }
  Path temp=path.resolveSibling(path.getFileName()+".tmp");Files.write(temp,new com.google.gson.GsonBuilder().serializeNulls().create().toJson(s).getBytes(StandardCharsets.UTF_8));Files.move(temp,path,StandardCopyOption.REPLACE_EXISTING,StandardCopyOption.ATOMIC_MOVE);
 }
}
