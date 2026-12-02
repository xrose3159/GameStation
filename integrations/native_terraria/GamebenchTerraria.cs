using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Globalization;
using Terraria;using Terraria.IO;using Terraria.ID;using Microsoft.Xna.Framework;
public static partial class GamebenchTerraria {
 static bool gui;
 static string scenario=Environment.GetEnvironmentVariable("GAMEBENCH_TERRARIA_SCENARIO")??"twins";
 static readonly int[] bossTypes=gradient?GradientBossTypes:scenario=="twins"?new int[]{NPCID.Retinazer,NPCID.Spazmatism}:scenario=="destroyer"?new int[]{NPCID.TheDestroyer}:scenario=="prime"?new int[]{NPCID.SkeletronPrime}:new int[0];
 static int SummonItem {get{return gradient?GradientSummon:scenario=="twins"?ItemID.MechanicalEye:scenario=="destroyer"?ItemID.MechanicalWorm:scenario=="prime"?ItemID.MechanicalSkull:0;}}
 static bool IsBoss(NPC n){return n!=null && bossTypes.Contains(n.type);}
 static string BossName(int type){switch(type){case NPCID.Retinazer:return "Retinazer";case NPCID.Spazmatism:return "Spazmatism";case NPCID.TheDestroyer:return "TheDestroyer";case NPCID.SkeletronPrime:return "SkeletronPrime";default:throw new Exception("Unknown core boss");}}
 static int entrySummonItem,entrySeed;static bool entryValidated;

 static string dir=Environment.GetEnvironmentVariable("GAMEBENCH_TERRARIA_DIR");
 static bool build=Environment.GetEnvironmentVariable("GAMEBENCH_TERRARIA_BUILD")=="1";
 // Fixed render-only entry warmup lets native lighting converge at tick zero.
 // Never use elapsed wall time: idle decisions must not consume gameplay RNG.
 const int EntryRenderFrames=12;static int entryDraws;static int draws,snapshots;static int phase,wait,remaining,ticks,command,rendered=-1,presented=-1;static bool running,ready,dirty=true;
 static int move,slot=1,aimX=640,aimY=300;static bool jump,down,use,heal,hook;
 static HashSet<int> killed=new HashSet<int>();static bool summoned;
 static Dictionary<int,int> minimumHP=new Dictionary<int,int>(),maximumHP=new Dictionary<int,int>();
 static void ObserveBoss(NPC n,bool kill=false){
  if(!IsBoss(n))return;
  if(!maximumHP.ContainsKey(n.type)){maximumHP[n.type]=n.lifeMax;minimumHP[n.type]=n.lifeMax;}
  minimumHP[n.type]=Math.Min(minimumHP[n.type],kill?0:Math.Max(0,n.life));
 }
 static string error;
 static string Q(string s){return "\""+(s??"").Replace("\\","\\\\").Replace("\"","\\\"").Replace("\n","\\n").Replace("\r","\\r")+"\"";}
 static string N(double x){return x.ToString(CultureInfo.InvariantCulture);}
 static string B(bool x){return x?"true":"false";}
 public static bool BeforeUpdate(){
  if(dir==null)return true;
  try{
   if(error!=null)return false;
   if(!diverse && bossTypes.Length==0)throw new Exception("Unknown Terraria scenario");
   if(phase==0){
    if(Main.showSplash || ++wait<120)return true;
    Main.autoPause=false;Main.autoSave=false;Main.netMode=0;
    if(build){Console.WriteLine("GB_BUILD player");var p=new Player();p.name="Gamebench"+scenario;p.statLife=p.statLifeMax=gradient?GradientHP:400;p.statMana=p.statManaMax=200;p.difficulty=0;
     for(int i=0;i<p.inventory.Length;i++)p.inventory[i]=new Item();
     Give(p.inventory[0],ItemID.ClockworkAssaultRifle,1);Give(p.inventory[1],SummonItem,1);
     Give(p.inventory[2],ItemID.GreaterHealingPotion,5);Give(p.inventory[3],ItemID.IronskinPotion,1);Give(p.inventory[4],ItemID.RegenerationPotion,1);Give(p.inventory[5],ItemID.SwiftnessPotion,1);Give(p.inventory[6],ItemID.EndurancePotion,1);
     Give(p.inventory[54],ItemID.CrystalBullet,3000);
     int[] armor={ItemID.AdamantiteMask,ItemID.AdamantiteBreastplate,ItemID.AdamantiteLeggings,ItemID.FrozenWings,ItemID.FrostsparkBoots,ItemID.RangerEmblem,ItemID.ObsidianShield,ItemID.CharmofMyths,ItemID.StarVeil,ItemID.WormScarf};
     for(int i=0;i<armor.Length;i++)Give(p.armor[i],armor[i],1);
     p.extraAccessory=true;if(gradient)GradientPlayer(p);if(diverse)DiversePlayer(p);Console.WriteLine("GB_BUILD save player "+Main.PlayerPath);Directory.CreateDirectory(Main.PlayerPath);var file=PlayerFileData.CreateAndSave(p);Player.LoadPlayer(file.Path,false).SetAsActive();Console.WriteLine("GB_BUILD saved player");
    }else Player.LoadPlayer(Path.Combine(dir,"player.plr"),false).SetAsActive();
    Console.WriteLine("GB_BOOT load world");Main.ActiveWorldFileData=WorldFile.GetAllMetadata(Path.Combine(dir,"world.wld"),false);
    if(Main.ActiveWorldFileData==null)throw new Exception("Native world metadata could not load");
    Main.menuMode=10;phase=1;Console.WriteLine("GB_BOOT play world");WorldGen.playWorld();return true;
   }
   if(phase==1){if(Main.gameMenu)return true;
    if(build)MakeFixture();
    Validate();ready=true;phase=2;dirty=true;return false;
   }
   if(remaining==0)ReadCommand();
   if(Terminal()){remaining=0;running=false;return false;}
   running=remaining>0;return running;
  }catch(Exception e){error=e.ToString();Console.WriteLine("GAMEBENCH_FATAL "+error);dirty=true;Write();return false;}
 }
 static void Give(Item i,int type,int stack){i.SetDefaults(type);i.stack=stack;}
 static void MakeFixture(){
  if(diverse){MakeDiverseFixture();return;}
  if(gradient){MakeGradientFixture();return;}
  int x=Main.maxTilesX/2,y=(int)Main.worldSurface-35;
  for(int a=x-220;a<=x+220;a++)for(int b=y-90;b<=y+40;b++){
   if(Main.tile[a,b]==null)Main.tile[a,b]=new Tile();Main.tile[a,b].ClearEverything();
   if(b==y || b==y-15 || b==y-30){Main.tile[a,b].active(true);Main.tile[a,b].type=TileID.Platforms;}
  }
  for(int a=x-220;a<=x+220;a++)for(int b=y-31;b<=y+1;b++)WorldGen.SquareTileFrame(a,b,true);
  for(int a=x-210;a<=x+210;a+=20)foreach(int b in new[]{y-1,y-16,y-31})WorldGen.PlaceTile(a,b,TileID.Torches,true,true);
  Main.spawnTileX=x;Main.spawnTileY=y;Main.GameMode=2;Main.hardMode=true;Main.dayTime=false;Main.time=0;Main.moonPhase=0;Main.bloodMoon=false;Main.eclipse=false;Main.StopRain(true);
  NPC.downedMechBoss1=NPC.downedMechBoss2=NPC.downedMechBoss3=NPC.downedMechBossAny=false;
  foreach(var n in Main.npc)if(n!=null)n.active=false;
  var p=Main.LocalPlayer;p.position=new Vector2(x*16-10,y*16-p.height);p.velocity=Vector2.Zero;p.statLife=p.statLifeMax=400;
  WorldFile.SaveWorld(false,false,false);Player.SavePlayer(Main.ActivePlayerFileData,false);
  File.Copy(Main.ActivePlayerFileData.Path,Path.Combine(dir,"player.plr"),true);
 }
 static void Validate(){
  if(diverse){ValidateDiverse();return;}
  if(gradient){ValidateGradient();return;}
  var p=Main.LocalPlayer;
  if(Main.ActiveWorldFileData.Seed!=20261014)throw new Exception("Native world seed mismatch");
  if(p.creativeGodMode || Main.npc.Any(n=>n!=null && n.active && n.boss) || Main.GameMode!=2 || !Main.hardMode || Main.dayTime || Main.time>2 || p.statLifeMax!=400 || p.statLife!=400 || p.dead || p.difficulty!=0 || NPC.downedMechBossAny || NPC.downedMechBoss1 || NPC.downedMechBoss2 || NPC.downedMechBoss3)throw new Exception("Starting native world/player does not match Master mechanical-boss fixture");
  int[] items={ItemID.ClockworkAssaultRifle,SummonItem,ItemID.GreaterHealingPotion,ItemID.IronskinPotion,ItemID.RegenerationPotion,ItemID.SwiftnessPotion,ItemID.EndurancePotion};
  for(int i=0;i<items.Length;i++)if(p.inventory[i].type!=items[i] || p.inventory[i].stack!=(i==2?5:1))throw new Exception("Fixture inventory mismatch");
  int[] armor={ItemID.AdamantiteMask,ItemID.AdamantiteBreastplate,ItemID.AdamantiteLeggings,ItemID.FrozenWings,ItemID.FrostsparkBoots,ItemID.RangerEmblem,ItemID.ObsidianShield,ItemID.CharmofMyths,ItemID.StarVeil,ItemID.WormScarf};
  for(int i=0;i<armor.Length;i++)if(p.armor[i].type!=armor[i])throw new Exception("Fixture armor/accessory mismatch");
  if(!p.extraAccessory || p.inventory[54].type!=ItemID.CrystalBullet || p.inventory[54].stack!=3000 || p.buffType.Where((t,i)=>t!=0 && t!=BuffID.NeutralHunger && p.buffTime[i]>0).Any())throw new Exception("Fixture ammo/buff mismatch: extra="+p.extraAccessory+" slots="+p.extraAccessorySlots+" ammo="+p.inventory[54].type+"/"+p.inventory[54].stack+" buffs="+string.Join(",",p.buffTime.Select((v,i)=>p.buffType[i]+":"+v)));
  entrySummonItem=p.inventory[1].type;entrySeed=Main.ActiveWorldFileData.Seed;entryValidated=true;
 }
 static void ReadCommand(){
  string path=Path.Combine(dir,"command.txt");if(!File.Exists(path))return;
  var a=File.ReadAllText(path).Trim().Split(',');int id=int.Parse(a[0]);if(id<=command)return;
  gui=a.Length>11 && a[11]=="1";command=id;remaining=Math.Min(BudgetTicks-ticks,int.Parse(a[1]));move=int.Parse(a[2]);jump=a[3]=="1";down=a[4]=="1";use=a[5]=="1";heal=a[6]=="1";hook=a[7]=="1";slot=int.Parse(a[8]);aimX=int.Parse(a[9]);aimY=int.Parse(a[10]);dirty=true;
  // A zero-frame acknowledgement needs no new draw or random-number consumption.
  if(remaining==0)Write();
 }
 public static void Input(Player p){
  if(!ready || !running || p.whoAmI!=Main.myPlayer || gui)return;
  p.controlLeft=move<0;p.controlRight=move>0;p.controlJump=jump;p.controlDown=down;p.controlUp=false;
  p.controlUseItem=use;p.controlUseTile=false;p.controlQuickHeal=heal;p.controlHook=hook;p.controlMount=false;
  if(slot>0)p.selectedItemState.Select(slot-1);
  Main.mouseX=aimX;Main.mouseY=aimY;Main.mouseLeft=use;Main.mouseRight=false;
 }
 public static void Killed(NPC n){if(diverse){DiverseKilled(n);return;}if(gradient){GradientKilled(n);return;}if(ready && n.life<=0 && !n.active && IsBoss(n)){ObserveBoss(n,true);killed.Add(n.type);dirty=true;}}
 public static void AfterUpdate(){if(!ready || !running)return;ticks++;remaining--;running=false;
  if(diverse){ObserveDiverse();if(Terminal())remaining=0;dirty=true;return;}
  if(gradient){ObserveGradient();if(Terminal())remaining=0;dirty=true;return;}
  foreach(var n in Main.npc)if(n!=null && n.active)ObserveBoss(n);
  if(Main.npc.Any(n=>n!=null && n.active && IsBoss(n)))summoned=true;
  if(Terminal())remaining=0;dirty=true;
 }
 static bool Terminal(){return diverse?DiverseTerminal():gradient?GradientTerminal():ready && (Main.LocalPlayer.dead || Main.LocalPlayer.statLife<=0 || killed.Count==bossTypes.Length || ticks>=32400 || Main.dayTime || (summoned && !Main.npc.Any(n=>n!=null && n.active && IsBoss(n))));}
 // Drawing consumes Main.rand, the same generator used by gameplay. Once both
 // buffers show the paused tick, idle rendering must not change future combat.
 // Keep native rendering while booting, advancing, or flushing the final frame.
 public static bool BeforeDraw(){return dir==null || !ready || remaining>0 || (ticks==0 && entryDraws<EntryRenderFrames) || rendered!=ticks || presented!=ticks || dirty;}
 public static void AfterDraw(){if(dir==null || (!ready && error==null))return;int oldPresented=presented;if(ticks==0)entryDraws++;presented=(ticks==0 && entryDraws<EntryRenderFrames)?-1:rendered;rendered=ticks;if(dirty || presented!=oldPresented || ++draws%30==0)Write();}
 static void Write(){try{
  if(error!=null){File.WriteAllText(Path.Combine(dir,"state.json"),"{\"error\":"+Q(error)+"}");return;}
  if(diverse){WriteDiverse();return;}
  if(gradient){WriteGradient();return;}
  var p=Main.LocalPlayer;var inv=string.Join(",",p.inventory.Take(10).Select((i,s)=>"{\"slot\":"+(s+1)+",\"name\":"+Q(i.Name)+",\"type\":"+i.type+",\"stack\":"+i.stack+"}"));
  var bosses=string.Join(",",Main.npc.Where(n=>n!=null && n.active && IsBoss(n)).Select(n=>"{\"type\":"+n.type+",\"hp\":"+n.life+",\"max_hp\":"+n.lifeMax+",\"x\":"+N(n.position.X)+",\"y\":"+N(n.position.Y)+"}"));
  string projectiles=string.Join(",",Main.projectile.Where(v=>v!=null && v.active).Select(v=>"["+v.type+","+N(v.position.X)+","+N(v.position.Y)+","+N(v.velocity.X)+","+N(v.velocity.Y)+"]"));
  string buffs=string.Join(",",p.buffType.Select((v,i)=>new {type=v,time=p.buffTime[i]}).Where(v=>v.type>0 && v.time>0).Select(v=>"{\"name\":"+Q(Lang.GetBuffName(v.type))+",\"seconds\":"+N(v.time/60.0)+"}"));
  string kills=string.Join(",",killed.Select(n=>Q(BossName(n))));
  string pools=string.Join(",",bossTypes.Select(n=>"{\"name\":"+Q(BossName(n))+",\"spawned\":"+B(maximumHP.ContainsKey(n))+",\"max_hp\":"+(maximumHP.ContainsKey(n)?maximumHP[n]:1)+",\"min_hp\":"+(minimumHP.ContainsKey(n)?minimumHP[n]:1)+",\"killed\":"+B(killed.Contains(n))+"}"));
  string text="{\"scenario_identity\":{\"scenario\":"+Q(scenario)+",\"world_seed\":"+entrySeed+",\"summoning_item_type\":"+entrySummonItem+",\"entry_validated\":"+B(entryValidated)+",\"core_npc_types\":["+string.Join(",",bossTypes)+"]},\"collector_version\":"+Q(scenario=="twins"?"terraria-hp-pools-v1":"terraria-core-hp-pools-v2")+",\"boss_pools\":["+pools+"],\"snapshot_id\":"+(++snapshots)+",\"ready\":"+B(ready)+",\"paused\":"+B(remaining==0)+",\"ticks_elapsed\":"+ticks+",\"presented_ticks\":"+presented+",\"rendered_ticks\":"+rendered+",\"remaining_frames\":"+remaining+",\"command_id\":"+command+",\"elapsed_game_seconds\":"+N(ticks/60.0)+",\"difficulty\":\"master\",\"starting_max_hp\":400,\"hp\":"+Math.Max(0,p.statLife)+",\"deaths\":"+(p.dead?1:0)+",\"dead\":"+B(p.dead)+",\"terminal\":"+B(Terminal())+",\"summoned\":"+B(summoned)+",\"bosses_defeated\":["+kills+"],\"bosses\":["+bosses+"],\"x\":"+N(p.position.X)+",\"y\":"+N(p.position.Y)+",\"vx\":"+N(p.velocity.X)+",\"vy\":"+N(p.velocity.Y)+",\"world_time\":"+N(Main.time)+",\"day_time\":"+B(Main.dayTime)+",\"selected_slot\":"+(p.selectedItem+1)+",\"hotbar\":["+inv+"],\"projectile_states\":["+projectiles+"],\"ammo\":"+p.inventory[54].stack+",\"buffs\":["+buffs+"],\"projectiles\":"+Main.projectile.Count(v=>v!=null && v.active)+",\"error\":"+(error==null?"null":Q(error))+"}";
  string path=Path.Combine(dir,"state.json");File.WriteAllText(path+".tmp",text);if(File.Exists(path))File.Delete(path);File.Move(path+".tmp",path);dirty=false;
 }catch(Exception e){Console.WriteLine("GAMEBENCH_STATE_ERROR "+e);}}
}
