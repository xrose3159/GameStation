// Original native encounter fixtures and read-only conserved physical NPC lineages.
using System;using System.IO;using System.Linq;using System.Collections.Generic;
using Terraria;using Terraria.ID;using Terraria.IO;using Terraria.DataStructures;using Microsoft.Xna.Framework;
public static partial class GamebenchTerraria {
 static bool gradient {get{return Environment.GetEnvironmentVariable("GAMEBENCH_TERRARIA_GRADIENT")=="1";}}
 static string Encounter {get{return Environment.GetEnvironmentVariable("GAMEBENCH_TERRARIA_ENCOUNTER")??"";}}
 static string Tier {get{return Environment.GetEnvironmentVariable("GAMEBENCH_TERRARIA_TIER")??"";}}
 static int Setting(string name,int fallback){string s=Environment.GetEnvironmentVariable("GAMEBENCH_TERRARIA_"+name);return s==null?fallback:int.Parse(s);}
 static int GradientHP {get{return Setting("HP",400);}}
 static int GradientMode {get{return Setting("MODE",2);}}
 static int BudgetTicks {get{return gradient||diverse?Setting("SECONDS",540)*60:32400;}}
 static int[] GradientBossTypes {get{
  switch(Encounter){case "slime":return new[]{50};case "eye":return new[]{4};case "eater":return new[]{13,14,15};case "brain":return new[]{266,267};case "bee":return new[]{222};case "skeletron":return new[]{35};case "twins":return new[]{125,126};case "destroyer":return new[]{134};case "prime":return new[]{127};default:throw new Exception("Unknown native encounter");}
 }}
 static int GradientSummon {get{switch(Encounter){case "slime":return ItemID.SlimeCrown;case "eye":return ItemID.SuspiciousLookingEye;case "eater":return ItemID.WormFood;case "brain":return ItemID.BloodySpine;case "bee":return ItemID.Abeemination;case "skeletron":return 0;case "twins":return ItemID.MechanicalEye;case "destroyer":return ItemID.MechanicalWorm;case "prime":return ItemID.MechanicalSkull;default:return 0;}}}
 static int[] GradientArmor {get{
  if(Tier=="early")return new int[]{ItemID.GoldHelmet,ItemID.GoldChainmail,ItemID.GoldGreaves,ItemID.HermesBoots,ItemID.CloudinaBottle,ItemID.BandofRegeneration};
  if(Tier=="evil")return new int[]{ItemID.GoldHelmet,ItemID.GoldChainmail,ItemID.GoldGreaves,ItemID.HermesBoots,ItemID.CloudinaBottle,ItemID.BandofRegeneration,ItemID.Shackle};
  if(Tier=="jungle")return new int[]{ItemID.ShadowHelmet,ItemID.ShadowScalemail,ItemID.ShadowGreaves,ItemID.SpectreBoots,ItemID.CloudinaBottle,ItemID.BandofRegeneration,ItemID.SharkToothNecklace};
  if(Tier=="dungeon")return new int[]{ItemID.MoltenHelmet,ItemID.MoltenBreastplate,ItemID.MoltenGreaves,ItemID.SpectreBoots,ItemID.CloudinaBottle,ItemID.BandofRegeneration,ItemID.SharkToothNecklace};
  return new int[]{ItemID.AdamantiteMask,ItemID.AdamantiteBreastplate,ItemID.AdamantiteLeggings,ItemID.FrozenWings,ItemID.FrostsparkBoots,ItemID.RangerEmblem,ItemID.ObsidianShield,ItemID.CharmofMyths};
 }}
 static int Healing {get{return Tier=="early"?ItemID.LesserHealingPotion:Tier=="mechanical"?ItemID.GreaterHealingPotion:ItemID.HealingPotion;}}
 static int Weapon {get{return Tier=="early"||Tier=="evil"?ItemID.GoldBow:Tier=="mechanical"?ItemID.ClockworkAssaultRifle:ItemID.Minishark;}}
 static int Ammo {get{return Tier=="early"?ItemID.FlamingArrow:Tier=="evil"?ItemID.JestersArrow:Tier=="mechanical"?ItemID.CrystalBullet:ItemID.MusketBall;}}
 static int AmmoCount {get{return Tier=="early"||Tier=="evil"?2000:3000;}}
 static void GradientPlayer(Player p){
  for(int i=0;i<p.inventory.Length;i++)p.inventory[i]=new Item();for(int i=0;i<p.armor.Length;i++)p.armor[i]=new Item();
  Give(p.inventory[0],Weapon,1);if(GradientSummon!=0)Give(p.inventory[1],GradientSummon,1);
  Give(p.inventory[2],Healing,Tier=="early"?10:8);
  Give(p.inventory[3],ItemID.IronskinPotion,1);Give(p.inventory[4],ItemID.RegenerationPotion,1);Give(p.inventory[5],ItemID.SwiftnessPotion,1);
  Give(p.inventory[54],Ammo,AmmoCount);
  if(Tier=="mechanical"){Give(p.inventory[6],ItemID.AdamantiteRepeater,1);Give(p.inventory[55],ItemID.HolyArrow,2000);}
  var armor=GradientArmor;for(int i=0;i<armor.Length;i++)Give(p.armor[i],armor[i],1);
  p.extraAccessory=false;p.statLife=p.statLifeMax=GradientHP;p.statMana=p.statManaMax=20;
 }
 static void MakeGradientFixture(){
  Main.GameMode=GradientMode;Main.hardMode=Tier=="mechanical";Main.dayTime=false;Main.time=0;Main.moonPhase=0;Main.bloodMoon=false;Main.eclipse=false;Main.StopRain(true);
  NPC.downedBoss1=NPC.downedBoss2=NPC.downedBoss3=NPC.downedSlimeKing=NPC.downedQueenBee=false;
  NPC.downedMechBoss1=NPC.downedMechBoss2=NPC.downedMechBoss3=NPC.downedMechBossAny=false;
  int x=Main.maxTilesX/2,y=Tier=="jungle"?(int)Main.rockLayer+80:(int)Main.worldSurface-20;
  if(Tier=="dungeon")x=Main.dungeonX+(Main.dungeonX<Main.maxTilesX/2?100:-100);
  int width=Tier=="mechanical"?440:Tier=="dungeon"?240:Tier=="evil"?180:160;int half=width/2;
  for(int a=x-half-20;a<=x+half+20;a++)for(int b=y-70;b<=y+24;b++){
   if(Main.tile[a,b]==null)Main.tile[a,b]=new Tile();Main.tile[a,b].ClearEverything();
   if(b==y+20){Main.tile[a,b].active(true);Main.tile[a,b].type=TileID.Dirt;}
  }
  int interval=Tier=="mechanical"?15:12;
  for(int a=x-half;a<=x+half;a++)for(int k=0;k<3;k++){
   var tile=Main.tile[a,y-k*interval];tile.active(true);tile.type=TileID.Platforms;
  }
  // Ordinary terrain supplies the original biome scanner; no Zone flags forced.
  int biomeTile=Encounter=="eater"?TileID.Ebonstone:Encounter=="brain"?TileID.Crimstone:Tier=="jungle"?TileID.JungleGrass:TileID.Dirt;
  for(int a=x-half;a<=x+half;a++)for(int b=y+4;b<=y+18;b++){
   Main.tile[a,b].active(true);Main.tile[a,b].type=(ushort)biomeTile;
  }
  for(int a=x-half-20;a<=x+half+20;a++)for(int b=y-40;b<=y+24;b++)WorldGen.SquareTileFrame(a,b,true);
  for(int a=x-half+5;a<x+half;a+=20)foreach(int b in new[]{y-1,y-interval-1,y-2*interval-1})WorldGen.PlaceTile(a,b,TileID.Torches,true,true);
  foreach(var n in Main.npc)if(n!=null)n.active=false;
  Main.spawnTileX=x;Main.spawnTileY=y;var p=Main.LocalPlayer;GradientPlayer(p);p.position=new Vector2(x*16-10,y*16-p.height);p.velocity=Vector2.Zero;
  if(Encounter=="skeletron"){
   int slot=NPC.NewNPC(new EntitySource_WorldGen(),x*16+40,y*16,37);var old=Main.npc[slot];old.homeless=false;old.homeTileX=x+3;old.homeTileY=y;old.position=new Vector2(x*16+40,y*16-old.height);
  }
  WorldFile.SaveWorld(false,false,false);Player.SavePlayer(Main.ActivePlayerFileData,false);File.Copy(Main.ActivePlayerFileData.Path,Path.Combine(dir,"player.plr"),true);
 }
 static Dictionary<int,int> templateHP=new Dictionary<int,int>();static int expectedBodies,expectedCreepers;
 static void ValidateGradient(){
  var p=Main.LocalPlayer;
  if(Main.ActiveWorldFileData.Seed!=20261014 || Main.GameMode!=GradientMode || Main.hardMode!=(Tier=="mechanical") || Main.dayTime || Main.time>2 || p.dead || p.creativeGodMode || p.difficulty!=0 || p.statLifeMax!=GradientHP || p.statLife!=GradientHP || Main.npc.Any(n=>n!=null&&n.active&&n.boss))throw new Exception("Changed original encounter fixture");
  int[] items={Weapon,GradientSummon,Healing,ItemID.IronskinPotion,ItemID.RegenerationPotion,ItemID.SwiftnessPotion};
  for(int i=0;i<items.Length;i++)if(p.inventory[i].type!=items[i] || items[i]!=0&&p.inventory[i].stack!=(i==2?(Tier=="early"?10:8):1) || p.inventory[i].prefix!=0)throw new Exception("Changed original encounter inventory");
  var armor=GradientArmor;for(int i=0;i<p.armor.Length;i++)if(p.armor[i].type!=(i<armor.Length?armor[i]:0)||p.armor[i].prefix!=0)throw new Exception("Changed original armor/accessories");
  if(p.extraAccessory || p.inventory[54].type!=Ammo || p.inventory[54].stack!=AmmoCount || Tier=="mechanical"&&(p.inventory[6].type!=ItemID.AdamantiteRepeater||p.inventory[55].type!=ItemID.HolyArrow||p.inventory[55].stack!=2000))throw new Exception("Changed native ammo/accessory slots");
  if(NPC.downedBoss1||NPC.downedBoss2||NPC.downedBoss3||NPC.downedSlimeKing||NPC.downedQueenBee||NPC.downedMechBossAny||NPC.downedMechBoss1||NPC.downedMechBoss2||NPC.downedMechBoss3)throw new Exception("Changed native progression flags");
  for(int i=0;i<p.inventory.Length;i++){
   if(i<6||i==54||Tier=="mechanical"&&(i==6||i==55))continue;
   if(p.inventory[i].type!=0)throw new Exception("Unexpected native inventory item");
  }
  if(p.buffType.Where((t,i)=>t!=0&&t!=BuffID.NeutralHunger&&p.buffTime[i]>0).Any())throw new Exception("Unexpected active native buff");
  if(Encounter=="skeletron"&&Main.npc.Count(n=>n!=null&&n.active&&n.type==37)!=1)throw new Exception("Original Old Man missing");
  expectedBodies=NPC.GetEaterOfWorldsSegmentsCount();expectedCreepers=NPC.GetBrainOfCthuluCreepersCount();
  foreach(int type in GradientBossTypes){var n=new NPC();n.SetDefaults(type);templateHP[type]=n.lifeMax;}
  entrySummonItem=p.inventory[1].type;entrySeed=Main.ActiveWorldFileData.Seed;entryValidated=true;
 }
 class Pool {public int id,type,initial,max,hp;public bool killed;public NPC npc;public Pool parent;public bool active;}
 static Dictionary<NPC,Pool> nativePools=new Dictionary<NPC,Pool>();static int nextPool,eventSeq;static bool encounterStarted;static string lineageError;
 static string PoolJSON(Pool p){return "{\"id\":"+p.id+",\"type\":"+p.type+",\"npc_slot\":"+p.npc.whoAmI+",\"initial_hp\":"+p.initial+",\"hp\":"+p.hp+",\"max_hp\":"+p.max+",\"killed\":"+B(p.killed)+",\"active\":"+B(p.active)+",\"parent\":"+(p.parent==null?"null":p.parent.id.ToString())+"}";}
 static void Event(string kind,Pool p){if(dir!=null)File.AppendAllText(Path.Combine(dir,"encounter-events.jsonl"),"{\"seq\":"+(++eventSeq)+",\"tick\":"+ticks+",\"kind\":"+Q(kind)+",\"pool\":"+PoolJSON(p)+"}\n");}
 public static int Spawned(int slot,IEntitySource source){
  if(diverse){DiverseSpawned(slot);return slot;}
  // Original NPC dialogue can spawn a boss from Draw, after AfterUpdate.
  // Capture every native birth once the entry is ready, including UI callbacks.
  if(!gradient||!ready||slot<0||slot>=Main.maxNPCs)return slot;var n=Main.npc[slot];if(!IsBoss(n))return slot;
  Pool parent=null;var src=source as EntitySource_Parent;var parentNPC=src==null?null:src.Entity as NPC;
  if(parentNPC!=null)nativePools.TryGetValue(parentNPC,out parent);
  if(nativePools.ContainsKey(n)){lineageError="Duplicate native NPC birth";return slot;}
  if((Encounter=="eater"&&n.type!=13||Encounter=="brain"&&n.type==267)&&parent==null)lineageError="Missing native child parent";
  var pool=new Pool{id=++nextPool,type=n.type,initial=n.life,max=n.lifeMax,hp=n.life,npc=n,parent=parent,active=n.active};nativePools[n]=pool;encounterStarted=true;Event("birth",pool);return slot;
 }
 public static void BeforeTransform(NPC n){if(gradient&&ready&&running&&nativePools.ContainsKey(n)){ObservePool(nativePools[n]);Event("transform-before",nativePools[n]);}}
 public static void AfterTransform(NPC n){
  if(!gradient||!ready||!running||!nativePools.ContainsKey(n))return;var p=nativePools[n];if(Encounter!="eater"||n.type<13||n.type>15)lineageError="Unbound native encounter transformation";
  p.type=n.type;p.hp=n.life;p.max=n.lifeMax;Event("transform-after",p);
 }
 static void ObservePool(Pool p){
  if(p.killed)return;var n=p.npc;
  // Inactive cleanup/despawn is not damage. Only a native death hook zeroes a
  // defeated pool; a live pool keeps its last valid HP when it disappears.
  if(n.active&&(n.life!=p.hp||n.lifeMax!=p.max)){p.hp=Math.Max(0,n.life);p.max=n.lifeMax;Event("health",p);}
  if(n.active!=p.active){p.active=n.active;Event("activity",p);}
 }
 static void GradientKilled(NPC n){
  if(!ready||!running||n.life>0||n.active)return;Pool p;if(nativePools.TryGetValue(n,out p)&&!p.killed){p.hp=0;p.killed=true;p.active=false;Event("death",p);}
 }
 static void ObserveGradient(){
  foreach(var n in Main.npc)if(n!=null&&n.active&&IsBoss(n)&&!nativePools.ContainsKey(n))lineageError="Unrecorded active native encounter NPC";
  foreach(var p in nativePools.Values)ObservePool(p);
 }
 static bool GradientWon(){
  if(!encounterStarted||lineageError!=null||Main.LocalPlayer.dead)return false;
  if(Encounter=="eater")return nativePools.Count==expectedBodies+2&&nativePools.Values.All(p=>p.killed);
  if(Encounter=="brain")return nativePools.Values.Count(p=>p.type==267)==expectedCreepers&&nativePools.Values.All(p=>p.killed);
  return GradientBossTypes.All(t=>nativePools.Values.Count(p=>p.type==t)==1&&nativePools.Values.Single(p=>p.type==t).killed);
 }
 static bool GradientTerminal(){return ready&&(Main.LocalPlayer.dead||Main.LocalPlayer.statLife<=0||ticks>=BudgetTicks||GradientWon()||encounterStarted&&!nativePools.Values.Any(p=>p.npc.active&&!p.killed));}
 static string GradientTerminationReason(){
  bool allKilled=encounterStarted&&lineageError==null&&
   (Encounter=="eater"?nativePools.Count==expectedBodies+2&&nativePools.Values.All(v=>v.killed):
    Encounter=="brain"?nativePools.Values.Count(v=>v.type==267)==expectedCreepers&&nativePools.Values.All(v=>v.killed):
    GradientBossTypes.All(t=>nativePools.Values.Count(v=>v.type==t)==1&&nativePools.Values.Single(v=>v.type==t).killed));
  bool dead=Main.LocalPlayer.dead||Main.LocalPlayer.statLife<=0;
  return allKilled&&dead?"mutual_defeat":GradientWon()?"victory":dead?"player_death":ticks>=BudgetTicks?"simulation_budget":GradientTerminal()?"boss_despawn":"in_progress";
 }
 static void WriteGradient(){
  var p=Main.LocalPlayer;string inv=string.Join(",",p.inventory.Take(10).Select((i,s)=>"{\"slot\":"+(s+1)+",\"name\":"+Q(i.Name)+",\"type\":"+i.type+",\"stack\":"+i.stack+"}"));
  string buffs=string.Join(",",p.buffType.Select((v,i)=>new {type=v,time=p.buffTime[i]}).Where(v=>v.type>0&&v.time>0).Select(v=>"{\"name\":"+Q(Lang.GetBuffName(v.type))+",\"seconds\":"+N(v.time/60.0)+"}"));
  string templates=string.Join(",",templateHP.Select(k=>Q(k.Key.ToString())+":"+k.Value));string pools=string.Join(",",nativePools.Values.Select(PoolJSON));
  string text="{\"ready\":"+B(ready)+",\"paused\":"+B(remaining==0)+",\"snapshot_id\":"+(++snapshots)+",\"command_id\":"+command+",\"ticks_elapsed\":"+ticks+",\"elapsed_game_seconds\":"+N(ticks/60.0)+",\"presented_ticks\":"+presented+",\"rendered_ticks\":"+rendered+",\"remaining_frames\":"+remaining+",\"terminal\":"+B(GradientTerminal())+",\"termination_reason\":"+Q(GradientTerminationReason())+",\"won\":"+B(GradientWon())+",\"hp\":"+Math.Max(0,p.statLife)+",\"dead\":"+B(p.dead)+",\"deaths\":"+(p.dead?1:0)+",\"selected_slot\":"+(p.selectedItem+1)+",\"hotbar\":["+inv+"],\"ammo\":"+p.inventory[54].stack+",\"buffs\":["+buffs+"],\"day_time\":"+B(Main.dayTime)+",\"x\":"+N(p.position.X)+",\"y\":"+N(p.position.Y)+",\"world_time\":"+N(Main.time)+",\"difficulty\":"+Q(GradientMode==0?"classic":GradientMode==1?"expert":"master")+",\"starting_max_hp\":"+GradientHP+",\"collector_version\":\"terraria-native-lineages-v4\",\"scenario_identity\":{\"scenario\":"+Q(scenario)+",\"encounter\":"+Q(Encounter)+",\"tier\":"+Q(Tier)+",\"mode\":"+GradientMode+",\"world_seed\":"+entrySeed+",\"entry_validated\":"+B(entryValidated)+",\"summoning_item_type\":"+entrySummonItem+"},\"native_contract\":{\"template_hp\":{"+templates+"},\"eater_bodies\":"+expectedBodies+",\"brain_creepers\":"+expectedCreepers+"},\"native_pools\":["+pools+"],\"native_event_seq\":"+eventSeq+",\"lineage_error\":"+(lineageError==null?"null":Q(lineageError))+",\"error\":null}";
  string path=Path.Combine(dir,"state.json");File.WriteAllText(path+".tmp",text);if(File.Exists(path))File.Delete(path);File.Move(path+".tmp",path);dirty=false;
 }
}
