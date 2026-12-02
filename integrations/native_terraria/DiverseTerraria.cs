// Candidate task fixtures and observers for the original 1.4.5.6 client.
// Authoring runs before ready. Runtime observers never grant items or change AI.
using System;using System.Globalization;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;
using Terraria;using Terraria.ID;using Terraria.IO;using Terraria.DataStructures;using Terraria.GameContent;using Microsoft.Xna.Framework;
public static partial class GamebenchTerraria {
 static bool diverse {get{return Environment.GetEnvironmentVariable("GAMEBENCH_TERRARIA_DIVERSE")=="1";}}
 static string Kind {get{return Environment.GetEnvironmentVariable("GAMEBENCH_TERRARIA_KIND")??"";}}
 static int traversalStageD;static HashSet<string> bottlePointsD=new HashSet<string>();
 static int campX,campY,targetX,targetY,desertX,desertY,seqD,deathsD,initialHP,initialQuest,questCount,daysD;
 static bool lastDead,lastDay,finishedInvasion,startedInvasion,eyeKilled;static int invasionMax,eyeMax,eyeHP;static NPC eyeNPC;
 static string unavailableD;static double initialPrice;static int wireRevision;static string wireHash;
 static bool happinessShopConfirmedD;
 static HashSet<string> naturalGold=new HashSet<string>(),naturalHearts=new HashSet<string>(),minedGold=new HashSet<string>(),minedHearts=new HashSet<string>();
 static List<string> surveyLines=new List<string>();static HashSet<string> initialRooms=new HashSet<string>();
 static Dictionary<string,Point> roomSeeds=new Dictionary<string,Point>();static List<object> roomFacts=new List<object>();
 static Dictionary<string,object> extraD=new Dictionary<string,object>();
 static string XY(int x,int y){return x+","+y;}
 static string JsonD(object o){
  if(o==null)return "null";if(o is string)return Q((string)o);if(o is bool)return B((bool)o);
  if(o is Enum)return Convert.ToInt32(o).ToString();
  if(o is IConvertible)return Convert.ToString(o,CultureInfo.InvariantCulture);
  var d=o as IDictionary;if(d!=null){var parts=new List<string>();foreach(DictionaryEntry e in d)parts.Add(Q((string)e.Key)+":"+JsonD(e.Value));return "{"+string.Join(",",parts)+"}";}
  var en=o as IEnumerable;if(en!=null){var parts=new List<string>();foreach(var v in en)parts.Add(JsonD(v));return "["+string.Join(",",parts)+"]";}
  return "{"+string.Join(",",o.GetType().GetProperties().Select(f=>Q(f.Name)+":"+JsonD(f.GetValue(o,null))).Concat(o.GetType().GetFields().Select(f=>Q(f.Name)+":"+JsonD(f.GetValue(o)))))+"}";
 }
 static void DE(string kind,object data){if(!diverse||!ready)return;File.AppendAllText(Path.Combine(dir,"diverse-events.jsonl"),JsonD(new {seq=++seqD,tick=ticks,kind=kind,data=data})+"\n");dirty=true;}
 static bool ActiveTile(int x,int y,int type){return x>=0&&y>=0&&x<Main.maxTilesX&&y<Main.maxTilesY&&Main.tile[x,y]!=null&&Main.tile[x,y].active()&&Main.tile[x,y].type==type;}
 static void AddInventory(Player p,int type,int amount){for(int i=0;i<50;i++)if(p.inventory[i].IsAir){Give(p.inventory[i],type,amount);return;}throw new Exception("Author inventory overflow");}
 static bool LitD {get{return scenario=="terraria-diverse-02-v3"||scenario=="terraria-diverse-03-v2"||scenario=="terraria-diverse-04-v5"||scenario=="terraria-diverse-05-v2";}}
 static bool KeepToolsD {get{return scenario=="terraria-diverse-11-v2"||scenario=="terraria-diverse-12-v2";}}
 static void DiversePlayer(Player p){
  for(int i=0;i<p.inventory.Length;i++)p.inventory[i]=new Item();for(int i=0;i<p.armor.Length;i++)p.armor[i]=new Item();
  for(int i=0;i<p.miscEquips.Length;i++)p.miscEquips[i]=new Item();
  p.extraAccessory=false;p.statLife=p.statLifeMax=Kind=="life_crystals"?100:Kind=="invasion"||Kind=="eye"?200:100;p.statMana=p.statManaMax=20;p.difficulty=0;
  // Eye/invasion v2 put weapon and summon on keys 1-2 without displacing the tools.
  if(KeepToolsD){AddInventory(p,ItemID.GoldBow,1);AddInventory(p,Kind=="eye"?ItemID.SuspiciousLookingEye:ItemID.GoblinBattleStandard,1);}
  // Gold sword v2+ starts below the goal tier; any pre-hardmode pickaxe mines gold.
  AddInventory(p,scenario=="terraria-diverse-02-v2"||scenario=="terraria-diverse-02-v3"?ItemID.IronPickaxe:ItemID.GoldPickaxe,1);AddInventory(p,ItemID.IronAxe,1);AddInventory(p,ItemID.WoodenHammer,1);AddInventory(p,ItemID.Torch,150);AddInventory(p,ItemID.Wood,300);AddInventory(p,ItemID.Rope,300);AddInventory(p,ItemID.LesserHealingPotion,10);AddInventory(p,ItemID.MagicMirror,1);
  // Underground versions replace the Iron Helmet with a light-emitting Mining Helmet.
  Give(p.armor[0],LitD?ItemID.MiningHelmet:ItemID.IronHelmet,1);Give(p.armor[1],ItemID.IronChainmail,1);Give(p.armor[2],ItemID.IronGreaves,1);
  if(Kind=="housing"){AddInventory(p,ItemID.WoodWall,400);AddInventory(p,ItemID.StoneBlock,100);AddInventory(p,ItemID.SilverCoin,60);}
  if(Kind=="gold_sword"){AddInventory(p,ItemID.StoneBlock,100);AddInventory(p,ItemID.IronBar,10);}
  if(CaveD||Kind=="life_crystals"){Give(p.miscEquips[4],ItemID.GrapplingHook,1);AddInventory(p,ItemID.WoodPlatform,100);}
  if(Kind=="spelunker"){AddInventory(p,ItemID.Bottle,1);AddInventory(p,ItemID.BottledWater,3);AddInventory(p,ItemID.Blinkroot,3);AddInventory(p,ItemID.Moonglow,3);AddInventory(p,ItemID.GoldOre,3);}
  if(Kind=="angler"){AddInventory(p,ItemID.FisherofSouls,1);AddInventory(p,ItemID.MasterBait,50);Give(p.armor[3],ItemID.HighTestFishingLine,1);}
  if(Kind=="goblin_services"||Kind=="happiness"){AddInventory(p,ItemID.GoldCoin,20);AddInventory(p,ItemID.WoodWall,300);}
  if(Kind=="pylons"){AddInventory(p,ItemID.TeleportationPylonPurity,1);AddInventory(p,ItemID.TeleportationPylonDesert,1);}
  if(Kind=="wiring"){AddInventory(p,ItemID.Wrench,1);AddInventory(p,ItemID.BlueWrench,1);AddInventory(p,ItemID.WireCutter,1);AddInventory(p,ItemID.Wire,250);}
  if(Kind=="invasion"||Kind=="eye"){
   if(!KeepToolsD){Give(p.inventory[0],ItemID.GoldBow,1);Give(p.inventory[1],Kind=="eye"?ItemID.SuspiciousLookingEye:ItemID.GoblinBattleStandard,1);}Give(p.inventory[54],ItemID.FlamingArrow,2000);
   Give(p.armor[0],ItemID.GoldHelmet,1);Give(p.armor[1],ItemID.GoldChainmail,1);Give(p.armor[2],ItemID.GoldGreaves,1);Give(p.armor[3],ItemID.HermesBoots,1);Give(p.armor[4],ItemID.CloudinaBottle,1);
  }
 }
 static List<Point> traversalGatesD=new List<Point>();
 static bool ClearBodyD(int x,int floor){
  if(x<45||x>Main.maxTilesX-45||floor<45||floor>Main.maxTilesY-190)return false;
  for(int a=x;a<=x+1;a++)for(int y=floor-3;y<floor;y++){var t=Main.tile[a,y];if(t==null||t.liquid>0||t.active()&&Main.tileSolid[t.type]&&!Main.tileSolidTop[t.type])return false;}return true;
 }
 static bool FloorD(int x,int y){var t=Main.tile[x,y];return ClearBodyD(x,y)&&t!=null&&t.active()&&Main.tileSolid[t.type];}
 static int longestD;
 static void SurveyTraversalD(){
  // Cave v4/v5 searches a wider band and takes the longest natural route (at least
  // 200 steps, 40 tiles drop); earlier versions keep the first 100-step route.
  bool v4=scenario=="terraria-diverse-04-v4"||scenario=="terraria-diverse-04-v5";int minPath=v4?200:100,minDrop=v4?40:20,span=v4?700:250,deep=v4?260:120,nodes=v4?40000:20000;
  var candidates=new List<Point>();for(int y=(int)Main.worldSurface+20;y<(int)Main.rockLayer+deep;y+=4)for(int x=Main.maxTilesX/2-span;x<Main.maxTilesX/2+span;x+=4)if(FloorD(x,y))candidates.Add(new Point(x,y));
  List<Point> best=null;Point bestStart=Point.Zero;
  foreach(var start in candidates){
   var parents=new Dictionary<Point,Point>();var distance=new Dictionary<Point,int>();var q=new Queue<Point>();q.Enqueue(start);parents[start]=start;distance[start]=0;Point end=start;
   while(q.Count>0&&parents.Count<nodes){var p=q.Dequeue();if(FloorD(p.X,p.Y)&&distance[p]>distance[end]&&Math.Abs(p.Y-start.Y)>minDrop)end=p;
    foreach(var step in new[]{new Point(1,0),new Point(-1,0),new Point(0,1),new Point(0,-1)}){var n=new Point(p.X+step.X,p.Y+step.Y);if(Math.Abs(n.X-start.X)>180||Math.Abs(n.Y-start.Y)>150||parents.ContainsKey(n)||!ClearBodyD(n.X,n.Y))continue;parents[n]=p;distance[n]=distance[p]+1;q.Enqueue(n);}
   }
   longestD=Math.Max(longestD,distance[end]);
   if(distance[end]<minPath)continue;
   var path=new List<Point>();for(var p=end;p!=start;p=parents[p])path.Add(p);path.Add(start);path.Reverse();
   if(v4){if(best==null||path.Count>best.Count){best=path;bestStart=start;}continue;}
   campX=start.X;campY=start.Y;targetX=end.X;targetY=end.Y-1;
   for(int i=1;i<=3;i++)traversalGatesD.Add(path[(path.Count-1)*i/4]);
   extraD["native_clearance_path"]=path.Select(p=>new[]{p.X,p.Y}).ToArray();extraD["clearance_contract"]="2 tiles wide, 3 tiles tall, no liquid; geometric cave path only, GUI movement validation still required";return;
  }
  if(best!=null){
   var start=bestStart;var path=best;var end=path[path.Count-1];campX=start.X;campY=start.Y;targetX=end.X;targetY=end.Y-1;
   for(int i=1;i<=3;i++)traversalGatesD.Add(path[(path.Count-1)*i/4]);
   extraD["native_clearance_path"]=path.Select(p=>new[]{p.X,p.Y}).ToArray();extraD["clearance_contract"]="2 tiles wide, 3 tiles tall, no liquid; longest surveyed geometric cave path, GUI movement validation still required";return;
  }
  throw new Exception("No qualifying natural clear-body cave route in survey bounds; longest "+longestD+" of "+candidates.Count+" starts");
 }
 static void SurveyD(){
  var gold=new List<Point>();var hearts=new List<Point>();
  for(int x=40;x<Main.maxTilesX-40;x++)for(int y=60;y<Main.maxTilesY-180;y++){
   if(ActiveTile(x,y,TileID.Gold))gold.Add(new Point(x,y));
   if(ActiveTile(x,y,TileID.Heart)&&Main.tile[x,y].frameX%36==0&&Main.tile[x,y].frameY%36==0)hearts.Add(new Point(x,y));
  }
  campX=Main.spawnTileX;campY=(int)Main.worldSurface-20;
  if(Kind=="gold_sword"){
   if(gold.Count<32)throw new Exception("Generated source world has insufficient natural GOLD (Platinum is not a substitute)");
   var center=gold.Where(p=>p.Y<Main.rockLayer+180).OrderBy(p=>Math.Abs(p.X-Main.maxTilesX/2)+p.Y).First();
   campX=center.X;campY=center.Y-12;
  }
  if(Kind=="life_crystals"){
   if(hearts.Count<3)throw new Exception("Source lacks natural life crystals");
   var center=hearts.Where(p=>p.Y<Main.rockLayer+200).OrderBy(p=>Math.Abs(p.X-Main.maxTilesX/2)+p.Y).First();campX=center.X-12;campY=center.Y-5;
   var near=hearts.OrderBy(p=>Math.Abs(p.X-campX)+Math.Abs(p.Y-campY)).Take(3).ToArray();targetX=near[2].X;targetY=near[2].Y-3;
  }
  if(Kind=="spelunker")campY=(int)Main.worldSurface+35;
  if(CaveD)SurveyTraversalD();
  var localGold=gold.Where(p=>Math.Abs(p.X-campX)<=350&&Math.Abs(p.Y-campY)<=250).ToArray();
  var localHearts=hearts.OrderBy(p=>Math.Abs(p.X-campX)+Math.Abs(p.Y-campY)).Take(3).ToArray();
  if(Kind=="gold_sword"&&localGold.Length<32)throw new Exception("Survey region has fewer than 32 natural gold tiles");
  if(Kind=="pylons"){
   int best=0;for(int x=400;x<Main.maxTilesX-400;x+=20){int count=0;for(int a=x-40;a<x+40;a++)for(int b=80;b<(int)Main.worldSurface+40;b++)if(ActiveTile(a,b,TileID.Sand))count++;
    if(count>best){best=count;desertX=x;}}
   if(best<1500)throw new Exception("No surveyed native desert");desertY=(int)Main.worldSurface-10;
  }
  surveyLines.Add("camp,"+campX+","+campY);surveyLines.Add("target,"+targetX+","+targetY);surveyLines.Add("desert,"+desertX+","+desertY);
  foreach(var gate in traversalGatesD)surveyLines.Add("gate,"+gate.X+","+gate.Y);
  foreach(var p in localGold)surveyLines.Add("gold,"+p.X+","+p.Y);
  foreach(var p in localHearts)surveyLines.Add("heart,"+p.X+","+p.Y);
  File.WriteAllLines(Path.Combine(dir,"survey.txt"),surveyLines);
  if(CaveD)extraD["destination_sign_preparation"]=new {target=new[]{targetX,targetY},cleared_tiles=new[]{new[]{targetX,targetY-1},new[]{targetX+1,targetY-1},new[]{targetX,targetY},new[]{targetX+1,targetY}},stone_support_tiles=new[]{new[]{targetX,targetY+1},new[]{targetX+1,targetY+1}},native_sign_text="Gamebench cave destination",scope="Controlled native fixture preparation. Natural cave path survey predates the local sign clearance and support; not a GUI construction playthrough."};
  File.WriteAllText(Path.Combine(dir,"survey.json"),JsonD(new {source_seed=Main.ActiveWorldFileData.Seed,world_size=new[]{Main.maxTilesX,Main.maxTilesY},world_surface=Main.worldSurface,rock_layer=Main.rockLayer,camp=new[]{campX,campY},target=new[]{targetX,targetY},desert=new[]{desertX,desertY},natural_gold=localGold.Select(p=>new[]{p.X,p.Y}),natural_crystals=localHearts.Select(p=>new[]{p.X,p.Y}),traversal_gates=traversalGatesD.Select(p=>new[]{p.X,p.Y}),geometry=extraD,authoring="Native generated resource tiles retained. Controlled camp, inventory and NPC setup serialized through original APIs; not a GUI preparation playthrough."}));
 }
 static void ClearCamp(int x,int y,int half=40){
  for(int a=x-half;a<=x+half;a++)for(int b=y-18;b<=y+2;b++){
   var t=Main.tile[a,b];if(t==null)Main.tile[a,b]=t=new Tile();
   // Never erase natural task resources or turn authored ores into natural evidence.
   if(t.active()&&(t.type==TileID.Gold||t.type==TileID.Heart))continue;
   t.ClearEverything();if(b>=y){t.active(true);t.type=TileID.WoodBlock;}
  }
  // A dry underground camp must have a native solid boundary. Otherwise the
  // generated world's neighboring reservoir immediately floods the cleared
  // preparation area and extinguishes all of its ordinary torches.
  if(y>Main.worldSurface)for(int a=x-half;a<=x+half;a++)for(int b=y-18;b<=y+2;b++){
   var t=Main.tile[a,b];if(b==y-18||a==x-half||a==x+half){
    if(t.active()&&(t.type==TileID.Gold||t.type==TileID.Heart))continue;
    t.ClearEverything();t.active(true);t.type=TileID.WoodBlock;
   }
  }
  for(int a=x-half;a<=x+half;a++)for(int b=y-18;b<=y+2;b++)WorldGen.SquareTileFrame(a,b,true);
  for(int a=x-half+3;a<x+half;a+=12)WorldGen.PlaceTile(a,y-1,TileID.Torches,true,true);
 }
 static void HouseD(int x,int floor){
  for(int a=x;a<=x+11;a++)for(int b=floor-7;b<=floor;b++){
   var t=Main.tile[a,b];if(t==null)Main.tile[a,b]=t=new Tile();t.ClearEverything();
   if(a==x||a==x+11||b==floor-7||b==floor){t.active(true);t.type=TileID.WoodBlock;}else t.wall=WallID.Wood;
  }
  // Platform in ceiling is a native entrance; solid floor retains a home tile.
  Main.tile[x+5,floor-7].type=TileID.Platforms;
  WorldGen.PlaceTile(x+2,floor-1,TileID.Chairs,true,true,Main.myPlayer,0);
  WorldGen.PlaceTile(x+6,floor-1,TileID.WorkBenches,true,true);
  WorldGen.PlaceTile(x+9,floor-3,TileID.Torches,true,true);
  for(int a=x;a<=x+11;a++)for(int b=floor-7;b<=floor;b++)WorldGen.SquareTileFrame(a,b,true);
 }
 static NPC ResidentD(int type,int x,int y,bool house){
  int idx=NPC.NewNPC(new EntitySource_WorldGen(),x*16,y*16,type);if(idx>=Main.maxNPCs)throw new Exception("Native resident allocation failed");
  var npc=Main.npc[idx];npc.position=new Vector2(x*16,y*16-npc.height);npc.homeless=!house;npc.homeTileX=x;npc.homeTileY=y-1;return npc;
 }
 static void MakeDiverseFixture(){
  SurveyD();Main.GameMode=0;Main.hardMode=false;Main.dayTime=Kind!="eye";Main.time=Kind=="eye"||Kind=="angler"?0:13500;Main.moonPhase=0;Main.bloodMoon=false;Main.eclipse=false;Main.StopRain(true);
  Main.invasionType=0;Main.invasionSize=0;Main.invasionSizeStart=0;NPC.downedBoss1=NPC.downedBoss2=NPC.downedBoss3=false;
  foreach(var n in Main.npc)if(n!=null)n.active=false;
  if(!CaveD)ClearCamp(campX,campY);Main.spawnTileX=campX;Main.spawnTileY=campY;
  var p=Main.LocalPlayer;DiversePlayer(p);p.position=new Vector2(campX*16,campY*16-p.height);p.velocity=Vector2.Zero;
  if(Kind=="housing"){ResidentD(NPCID.Guide,campX-8,campY,false);ResidentD(NPCID.Merchant,campX+8,campY,false);}
  if(Kind=="goblin_services"||Kind=="happiness"){
   NPC.savedGoblin=true;NPC.savedMech=true; // Explicit proposal fallback: rescued service NPC, never fake a bound spawn.
   if(Kind=="happiness"){HouseD(campX-24,campY);HouseD(campX-10,campY);HouseD(campX+4,campY);}
   ResidentD(NPCID.GoblinTinkerer,campX-19,campY,Kind=="happiness");
   if(Kind=="happiness"){
    ResidentD(NPCID.Mechanic,campX-5,campY,true);ResidentD(NPCID.DyeTrader,campX+9,campY,true);
    int uy=(int)Main.rockLayer+30;ClearCamp(campX,uy);HouseD(campX-24,uy);HouseD(campX-10,uy);HouseD(campX+4,uy);
    // Access shaft; this is disclosed controlled preparation, not natural traversal geometry.
    for(int x=campX+25;x<campX+28;x++)for(int y=campY-1;y<uy;y++){if(ActiveTile(x,y,TileID.Gold)||ActiveTile(x,y,TileID.Heart))continue;Main.tile[x,y].ClearEverything();}
    Give(p.miscEquips[4],ItemID.GrapplingHook,1);
   }
  }
  if(Kind=="pylons"){
   HouseD(campX-30,campY);HouseD(campX-15,campY);ResidentD(NPCID.Guide,campX-25,campY,true);ResidentD(NPCID.Merchant,campX-10,campY,true);
   ClearCamp(desertX,desertY);HouseD(desertX-30,desertY);HouseD(desertX-15,desertY);ResidentD(NPCID.Nurse,desertX-25,desertY,true);ResidentD(NPCID.ArmsDealer,desertX-10,desertY,true);
  }
  if(Kind=="wiring"){
   foreach(int x in new[]{campX-12,campX+12}){Main.tile[x,campY-3].wall=WallID.Wood;WorldGen.PlaceTile(x,campY-3,TileID.Switches,true,true);}
   foreach(int x in new[]{campX-8,campX+8}){Main.tile[x,campY-5].wall=WallID.Wood;WorldGen.PlaceTile(x,campY-5,TileID.Torches,true,true);}
  }
  if(Kind=="angler"){
   NPC.savedAngler=true;Main.anglerQuestFinished=false;Main.anglerWhoFinishedToday.Clear();
   Main.anglerQuest=Array.IndexOf(Main.anglerQuestItemNetIDs,ItemID.Bunnyfish);if(Main.anglerQuest<0)throw new Exception("Native Bunnyfish quest missing");
   HouseD(campX-30,campY);ResidentD(NPCID.Angler,campX-25,campY,true);
   // A controlled surface pond with >300 water tiles; ordinary native fishing rules.
   for(int x=campX+5;x<=campX+37;x++)for(int y=campY;y<=campY+15;y++){
    var t=Main.tile[x,y];t.ClearEverything();if(x==campX+5||x==campX+37||y==campY+15){t.active(true);t.type=TileID.Stone;}else t.liquid=255;
   }
  }
  if(Kind=="eye"||Kind=="invasion")for(int a=campX-38;a<=campX+38;a++)foreach(int b in new[]{campY-7,campY-14}){Main.tile[a,b].active(true);Main.tile[a,b].type=TileID.Platforms;WorldGen.SquareTileFrame(a,b,true);}
  if(CaveD){
   // Sign at a surveyed target. This candidate requires a GUI reachability trial.
   // A sign occupies 2x2 tiles and needs two supported bottom tiles.
   // Disclosed fixture preparation only; runtime admission below never repairs it.
   for(int x=targetX;x<=targetX+1;x++)for(int y=targetY-1;y<=targetY;y++)Main.tile[x,y].ClearEverything();
   for(int x=targetX;x<=targetX+1;x++){var support=Main.tile[x,targetY+1];support.ClearEverything();support.active(true);support.type=TileID.Stone;WorldGen.SquareTileFrame(x,targetY+1,true);}
   WorldGen.PlaceTile(targetX,targetY,TileID.Signs,true,true);
   int sid=Sign.ReadSign(targetX,targetY,true);
   if(sid<0 || Main.sign[sid]==null || !ActiveTile(targetX,targetY,TileID.Signs))throw new Exception("Native traversal destination sign placement failed");
   Sign.TextSign(sid,"Gamebench cave destination");

  }
  WorldFile.SaveWorld(false,false,false);Player.SavePlayer(Main.ActivePlayerFileData,false);File.Copy(Main.ActivePlayerFileData.Path,Path.Combine(dir,"player.plr"),true);
 }
 static void ValidateDiverse(){
  var p=Main.LocalPlayer;if(Main.GameMode!=0||Main.hardMode||p.difficulty!=0||p.dead||p.creativeGodMode||Main.invasionType!=0||Main.npc.Any(n=>n!=null&&n.active&&n.boss))throw new Exception("Changed diverse entry mode/progression");
  foreach(string line in File.ReadAllLines(Path.Combine(dir,"survey.txt"))){var a=line.Split(',');int x=int.Parse(a[1]),y=int.Parse(a[2]);switch(a[0]){case "camp":campX=x;campY=y;break;case "target":targetX=x;targetY=y;break;case "desert":desertX=x;desertY=y;break;case "gate":if(!traversalGatesD.Contains(new Point(x,y)))traversalGatesD.Add(new Point(x,y));break;case "gold":if(ActiveTile(x,y,TileID.Gold))naturalGold.Add(XY(x,y));else if(Kind=="gold_sword")throw new Exception("Missing surveyed natural gold");break;case "heart":if(ActiveTile(x,y,TileID.Heart))naturalHearts.Add(XY(x,y));else if(Kind=="life_crystals")throw new Exception("Missing surveyed natural crystal");break;}}
  if(CaveD){
   int sid=Sign.ReadSign(targetX,targetY,false);
   if(sid<0 || Main.sign[sid]==null || Math.Abs(Main.sign[sid].x-targetX)>1 || Math.Abs(Main.sign[sid].y-targetY)>1 || Main.sign[sid].text!="Gamebench cave destination" || !ActiveTile(targetX,targetY,TileID.Signs))throw new Exception("Traversal fixture has no valid native destination sign");
  }
  if(CaveV2D)ValidateCaveD();
  initialHP=p.statLifeMax;initialQuest=Main.anglerQuest;questCount=p.anglerQuestsFinished;lastDay=Main.dayTime;
  if(Kind=="life_crystals"&&(initialHP!=100||p.inventory.Any(i=>i.type==ItemID.LifeCrystal)))throw new Exception("Life task entry already progressed");
  if(Kind=="gold_sword"&&p.inventory.Any(i=>i.type==ItemID.GoldOre||i.type==ItemID.GoldBar||i.type==ItemID.GoldBroadsword))throw new Exception("Gold goal inventory present at entry");
  if(Kind=="happiness"){var g=Main.npc.FirstOrDefault(n=>n.active&&n.type==NPCID.GoblinTinkerer);if(g==null)throw new Exception("Goblin missing");initialPrice=HomePriceD(p,g);}
  if(Kind=="eye"){var n=new NPC();n.SetDefaults(NPCID.EyeofCthulhu);eyeMax=eyeHP=n.lifeMax;}
  initialRooms=new HashSet<string>();RefreshRoomsD();foreach(var v in roomSeeds.Keys)initialRooms.Add(v);
  if(Kind=="housing"&&roomSeeds.Count!=0)throw new Exception("Housing goal starts with valid rooms");
  entryValidated=true;wireHash=WireSignatureD();
 }
 // Housing checks run between complete updates. Preserve native scratch state,
 // including the mutable bitset/arrays; no callbacks into moveRoom or NPC AI.
 static object CloneScratchD(object value){
  if(value==null||value.GetType().IsValueType||value is string)return value;
  var a=value as Array;if(a!=null)return a.Clone();if(value is Stack<Point>)return new Stack<Point>(((Stack<Point>)value).Reverse());
  if(value.GetType().FullName=="Terraria.Utilities.BitSet2D"){
   var clone=Activator.CreateInstance(value.GetType());foreach(var f in value.GetType().GetFields(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance))f.SetValue(clone,CloneScratchD(f.GetValue(value)));return clone;
  }return value;
 }
 static Dictionary<FieldInfo,object> SaveRoomScratchD(){
  return typeof(WorldGen).GetFields(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static).Where(f=>!f.IsInitOnly&&(f.Name.StartsWith("room",StringComparison.OrdinalIgnoreCase)||new[]{"houseTile","numRoomTiles","canSpawn","hiScore","bestX","bestY","sharedRoomX","_roomCheckStack"}.Contains(f.Name))).ToDictionary(f=>f,f=>CloneScratchD(f.GetValue(null)));
 }
 static readonly Func<int,int,bool> RoomContainsD=(Func<int,int,bool>)Delegate.CreateDelegate(typeof(Func<int,int,bool>),typeof(WorldGen).GetMethod("Housing_CheckIfInRoom",BindingFlags.Static|BindingFlags.NonPublic));
 static bool ResidentInCheckedRoomD(NPC n){
  // Native homeTileY is the standing floor, which can equal roomY2. Use the
  // original flood-fill membership for both floor and air above it; rectangle
  // interiors miss ordinary occupants and misidentify irregular adjacent rooms.
  return n!=null&&n.active&&n.townNPC&&!n.homeless&&n.life>0
   &&RoomContainsD(n.homeTileX,n.homeTileY)
   &&RoomContainsD(n.homeTileX,n.homeTileY-1);
 }
 static string CheckRoomD(int x,int y,int npcSlot,out int[] bounds){
  bounds=null;var save=SaveRoomScratchD();try{
   if(!WorldGen.StartRoomCheck(x,y,NoRoomCheckFeedback.WithoutText)||!WorldGen.RoomNeeds())return null;
   var resident=npcSlot>=0?Main.npc[npcSlot]:Main.npc.FirstOrDefault(ResidentInCheckedRoomD);
   if(npcSlot>=0&&!ResidentInCheckedRoomD(resident))return null;
   WorldGen.ScoreRoom(resident==null?-1:resident.whoAmI,resident==null?-1:resident.type,NoRoomCheckFeedback.WithoutText);
   if((bool)typeof(WorldGen).GetField("roomEvil",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null)||WorldGen.hiScore<=0)return null;
   bounds=new[]{WorldGen.roomX1,WorldGen.roomY1,WorldGen.roomX2,WorldGen.roomY2};return string.Join(",",bounds);
  }finally{foreach(var kv in save)kv.Key.SetValue(null,kv.Value);}
 }
 static void RefreshRoomsD(){
  if(!new[]{"housing","happiness","goblin_services","pylons"}.Contains(Kind))return;
  var seeds=new List<Point>(roomSeeds.Values);var p=Main.LocalPlayer;
  foreach(var n in Main.npc.Where(n=>n!=null&&n.active&&n.townNPC&&!n.homeless))seeds.Add(new Point(n.homeTileX,n.homeTileY-1));
  // Candidate entrances: player-placed background wall and furniture. Query
  // every row near camp, but never make layout/decoration a scoring condition.
  if(Kind=="housing")for(int x=campX-40;x<=campX+40;x++)for(int y=campY-18;y<campY;y++)if(Main.wallHouse[Main.tile[x,y].wall]&&!Main.tile[x,y].active())seeds.Add(new Point(x,y));
  var rooms=new Dictionary<string,Point>();var facts=new List<object>();var covered=new List<int[]>();
  foreach(var s in seeds){if(covered.Any(rect=>s.X>rect[0]&&s.X<rect[2]&&s.Y>rect[1]&&s.Y<rect[3]))continue;
   var resident=Main.npc.FirstOrDefault(n=>n!=null&&n.active&&n.townNPC&&!n.homeless&&Math.Abs(n.homeTileX-s.X)<2&&Math.Abs(n.homeTileY-s.Y)<2);
   int[] b;string key=CheckRoomD(s.X,s.Y,resident==null?-1:resident.whoAmI,out b);if(key==null||rooms.ContainsKey(key))continue;rooms[key]=s;covered.Add(b);
   // Recreate the native room bitset inside its own preserved scratch scope.
   var save=SaveRoomScratchD();try{
    resident=WorldGen.StartRoomCheck(s.X,s.Y,NoRoomCheckFeedback.WithoutText)?Main.npc.FirstOrDefault(ResidentInCheckedRoomD):null;
   }finally{foreach(var kv in save)kv.Key.SetValue(null,kv.Value);}
   facts.Add(new {room_id=key,valid_now=true,new_since_entry=!initialRooms.Contains(key),in_camp=b[0]>=campX-40&&b[2]<=campX+40&&b[1]>=campY-18&&b[3]<=campY,resident=resident==null?"":resident.type==NPCID.Guide?"Guide":resident.type==NPCID.Merchant?"Merchant":resident.type.ToString(),resident_type=resident==null?0:resident.type,resident_alive=resident!=null&&resident.life>0,assigned_now=resident!=null,bounds=b});
  }
  roomSeeds=rooms;roomFacts=facts;
 }
 // Progress prices the NPC side only: the player's biome feeds native prices, so
 // evaluate as if standing at the goblin's home with no special biome, then restore.
 // Success still requires the original in-game shop confirmation below.
 static double HomePriceD(Player p,NPC g){
  var pos=p.position;var z=new[]{p.zone1,p.zone2,p.zone3,p.zone4,p.zone5};
  try{p.position=new Vector2(g.homeTileX*16,g.homeTileY*16-p.height);p.zone1=p.zone2=p.zone3=p.zone4=p.zone5=new BitsByte();return new ShopHelper().GetShoppingSettings(p,g).PriceAdjustment;}
  finally{p.position=pos;p.zone1=z[0];p.zone2=z[1];p.zone3=z[2];p.zone4=z[3];p.zone5=z[4];}
 }
 static bool HousedD(NPC n){if(n==null||!n.active||n.life<=0||n.homeless)return false;int[] b;return CheckRoomD(n.homeTileX,n.homeTileY-1,n.whoAmI,out b)!=null;}
 static void ObserveHappinessConfirmationD(){
  if(Kind!="happiness")return;
  var p=Main.LocalPlayer;var goblin=Main.npc.FirstOrDefault(n=>n!=null&&n.active&&n.type==NPCID.GoblinTinkerer);
  bool valid=HousedD(goblin)&&Main.npc.Where(n=>n!=null&&n.active&&(n.type==NPCID.Mechanic||n.type==NPCID.DyeTrader)).Count(n=>HousedD(n))==2
   &&goblin.homeTileY>Main.worldSurface&&p.Center.Y/16>Main.worldSurface
   &&new ShopHelper().GetShoppingSettings(p,goblin).PriceAdjustment<=.750001;
  // Check every native tick: an invalid intermediate state cannot be hidden
  // by restoring the layout before the next acknowledged screenshot.
  if(!valid)happinessShopConfirmedD=false;
  else if(p.talkNPC==goblin.whoAmI&&Main.npcShop>0)happinessShopConfirmedD=true;
 }
 public static void DiverseTileKilled(int x,int y){
  if(!diverse||!ready)return;string key=XY(x,y);
  if(naturalGold.Contains(key)&&!ActiveTile(x,y,TileID.Gold)&&minedGold.Add(key))DE("natural_gold_mined",new {tile=key});
  // A crystal is a native 2x2 object; count its original top-left once.
  for(int a=x-1;a<=x;a++)for(int b=y-1;b<=y;b++){key=XY(a,b);if(naturalHearts.Contains(key)&&!ActiveTile(a,b,TileID.Heart)&&minedHearts.Add(key))DE("natural_crystal_mined",new {tile=key});}
 }
 public static void DiverseCraft(Recipe recipe,Item result,bool toInventory){if(!diverse||!ready)return;DE("craft",new {recipe=recipe.createItem.type,quantity=recipe.createItem.stack,result_type=result.type,hotbar=Main.LocalPlayer.inventory.Take(10).Any(i=>i==result),underground=Main.LocalPlayer.Center.Y/16>Main.worldSurface});}
 static int crystalHPBeforeD;static bool crystalUseCandidateD;
 public static void DiverseCrystalBefore(Player p,Item item){
  // ItemCheck invokes this method for every held item, even on frames where
  // nothing is consumed. Observe the original permanent-HP transition.
  crystalUseCandidateD=diverse&&ready&&p.whoAmI==Main.myPlayer&&item.type==ItemID.LifeCrystal;
  crystalHPBeforeD=p.statLifeMax;
 }
 public static void DiverseCrystal(Player p,Item item){
  if(crystalUseCandidateD&&p.whoAmI==Main.myPlayer&&p.statLifeMax==crystalHPBeforeD+20)
   DE("life_crystal_use",new {permanent_hp=p.statLifeMax});
  crystalUseCandidateD=false;
 }
 public static void DiverseBuff(Player p,int type,int time){if(diverse&&ready&&p.whoAmI==Main.myPlayer&&type==BuffID.Spelunker&&p.buffType.Where((v,i)=>v==type&&p.buffTime[i]>0).Any())DE("spelunker_buff",new {underground=p.Center.Y/16>Main.rockLayer,time=time});}
 // Mining credit needs the ore in hand: count native pickup gains, not broken tiles.
 static int pickupGoldBeforeD;
 public static void DiversePickupBefore(Player p){if(diverse&&ready&&Kind=="gold_sword"&&p.whoAmI==Main.myPlayer)pickupGoldBeforeD=CountItemD(ItemID.GoldOre);}
 public static void DiversePickupAfter(Player p){if(!diverse||!ready||Kind!="gold_sword"||p.whoAmI!=Main.myPlayer)return;int gain=CountItemD(ItemID.GoldOre)-pickupGoldBeforeD;if(gain>0)DE("gold_pickup",new {quantity=gain});}
 public static void DiverseFish(Projectile bobber,Player p,int item){if(diverse&&ready&&Kind=="angler"&&p.whoAmI==Main.myPlayer)DE("fish_caught",new {item=item,projectile=bobber.identity,quest=Main.anglerQuest});}
 public static bool DiverseWater(bool valid,Projectile bobber,Terraria.GameContent.FishDropRules.FishingContext context){if(diverse&&ready&&Kind=="angler"&&valid&&bobber.owner==Main.myPlayer)DE("valid_cast",new {projectile=bobber.identity,x=bobber.Center.X/16,y=bobber.Center.Y/16,quest=Main.anglerQuest,native_water_tiles=context.Fisher.waterTilesCount,native_water_needed=context.Fisher.waterNeededToFish,native_height_level=context.Fisher.heightLevel,native_quest_fish=context.Fisher.questFish});return valid;}
 public static void DiverseQuest(){if(diverse&&ready&&Kind=="angler")DE("quest_interaction",new {quest=Main.anglerQuest,finished=Main.anglerQuestFinished,count=Main.LocalPlayer.anglerQuestsFinished,fish_remaining=CountItemD(Main.anglerQuestItemNetIDs[initialQuest])});}
 static int CountItemD(int type){return Main.LocalPlayer.inventory.Where(i=>i.type==type).Sum(i=>i.stack)+(Main.mouseItem.type==type?Main.mouseItem.stack:0);}
 static int purchaseType,purchaseBefore;static bool purchasePaid;
 public static void DiverseShopBefore(Item[] inventory,int slot){if(!diverse||!ready)return;purchaseType=inventory[slot].type;purchaseBefore=CountItemD(purchaseType);purchasePaid=false;}
 public static bool DiversePaid(bool result){if(diverse&&ready&&result)purchasePaid=true;return result;}
 public static void DiverseShopAfter(){if(!diverse||!ready)return;int gain=CountItemD(purchaseType)-purchaseBefore;if(purchasePaid&&gain>0)DE("shop_purchase",new {item=purchaseType,quantity=gain,npc=Main.LocalPlayer.talkNPC>=0?Main.npc[Main.LocalPlayer.talkNPC].type:0});purchasePaid=false;}
 static Vector2 beforeTeleportD;static int teleportStyleD;
 public static void DiverseTeleportBefore(Player p,int style){if(!diverse||!ready||p.whoAmI!=Main.myPlayer)return;beforeTeleportD=p.position;teleportStyleD=style;}
 public static void DiverseTeleportAfter(Player p){if(!diverse||!ready||p.whoAmI!=Main.myPlayer)return;if(Vector2.DistanceSquared(beforeTeleportD,p.position)>1)DE("teleport",new {style=teleportStyleD,from=new[]{beforeTeleportD.X/16,beforeTeleportD.Y/16},to=new[]{p.position.X/16,p.position.Y/16}});}
 static bool[] LightD(){return new[]{campX-8,campX+8}.Select(x=>ActiveTile(x,campY-5,TileID.Torches)&&Main.tile[x,campY-5].frameX<66).ToArray();}
 static string WireSignatureD(){if(Kind!="wiring")return "";var lines=new List<string>();for(int x=campX-80;x<=campX+80;x++)for(int y=campY-60;y<=campY+60;y++){var t=Main.tile[x,y];if(t!=null&&(t.wire()||t.wire2()||t.wire3()||t.wire4()))lines.Add(x+","+y+":"+B(t.wire())+B(t.wire2())+B(t.wire3())+B(t.wire4()));}foreach(int x in new[]{campX-8,campX+8})lines.Add(B(ActiveTile(x,campY-5,TileID.Torches)));foreach(int x in new[]{campX-12,campX+12})lines.Add(B(ActiveTile(x,campY-3,TileID.Switches)));return string.Join(";",lines);}
 public static bool DiverseWireChanged(bool result){if(diverse&&ready&&Kind=="wiring"&&result){wireRevision++;DE("wiring_revision",new {revision=wireRevision});}return result;}
 static void RefreshWireD(){string hash=WireSignatureD();if(hash!=wireHash){wireHash=hash;wireRevision++;DE("wiring_revision",new {revision=wireRevision});}}
 static Stack<Tuple<int,int,bool[]>> pulsesD=new Stack<Tuple<int,int,bool[]>>();
 public static void DiverseSwitchBefore(int x,int y){if(!diverse||!ready||Kind!="wiring")return;RefreshWireD();pulsesD.Push(Tuple.Create(x,y,LightD()));}
 public static void DiverseSwitchAfter(){if(!diverse||!ready||Kind!="wiring"||pulsesD.Count==0)return;var a=pulsesD.Pop();DE("switch_pulse",new {source=a.Item2==campY-3&&a.Item1==campX-12?"switch_A":a.Item2==campY-3&&a.Item1==campX+12?"switch_B":"other",before=a.Item3,after=LightD(),revision=wireRevision});}
 public static bool DiversePlaced(bool result,int x,int y,int type){if(diverse&&ready&&result){if(type==TileID.Bottles)bottlePointsD.Add(XY(x,y));DE("tile_placed",new {x=x,y=y,type=type});}return result;}
 public static bool DiverseObjectPlaced(bool result,TileObject data){
  // Furniture and bottles use TileObject.Place directly in the native player
  // path; WorldGen.PlaceTile alone misses a successful ordinary GUI placement.
  if(result)DiversePlaced(result,data.xCoord,data.yCoord,data.type);
  return result;
 }
 public static void DiverseSign(Player p,int id){if(diverse&&ready&&p.whoAmI==Main.myPlayer&&id>=0&&Main.sign[id]!=null){if(CaveV2D)CaveSignOpenedD(p,id);else DE("sign_opened",new {x=Main.sign[id].x,y=Main.sign[id].y});}}
 static void DiverseSpawned(int slot){
  if(!ready||Kind!="eye"||slot<0||slot>=Main.maxNPCs)return;
  var n=Main.npc[slot];if(n.type!=NPCID.EyeofCthulhu)return;
  if(eyeNPC!=null){unavailableD="repeated_boss_spawn";return;}
  if(n.lifeMax!=eyeMax){unavailableD="changed_frozen_boss_hp";return;}
  eyeNPC=n;eyeHP=n.life;DE("eye_birth",new {hp=n.life,maximum=eyeMax});
 }
 static void DiverseKilled(NPC n){if(ready&&running&&!eyeKilled&&n==eyeNPC&&!n.active&&n.life<=0){eyeKilled=true;eyeHP=0;DE("eye_death",new {hp=0});}}
 static bool PylonValidD(TeleportPylonInfo info){
  var sys=new TeleportPylonsSystem();var f=typeof(TeleportPylonsSystem).GetField("_sceneMetrics",BindingFlags.NonPublic|BindingFlags.Instance);var metrics=(SceneMetrics)f.GetValue(sys);
  metrics.Scan(new SceneMetricsScanSettings{BiomeScanCenterPositionInWorld=new Vector2(info.PositionInTiles.X*16,info.PositionInTiles.Y*16)});
  var flags=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;var typ=typeof(TeleportPylonsSystem);int need=(int)typ.GetMethod("HowManyNPCsDoesPylonNeed",flags).Invoke(sys,new object[]{info,Main.LocalPlayer});return (bool)typ.GetMethod("DoesPylonHaveEnoughNPCsAroundIt",flags).Invoke(sys,new object[]{info,need})&&(bool)typ.GetMethod("DoesPylonAcceptTeleportation",flags).Invoke(sys,new object[]{info,Main.LocalPlayer});
 }
 static void ObserveDiverse(){
  var p=Main.LocalPlayer;if(p.dead&&!lastDead){deathsD++;DE("death",new {count=deathsD});}if(!p.dead&&lastDead)DE("respawn",new {count=deathsD});lastDead=p.dead;
  if(Main.dayTime&&!lastDay)daysD++;lastDay=Main.dayTime;
  if(Kind=="angler"&&(daysD>0||Main.anglerQuest!=initialQuest))unavailableD="native_daily_quest_rollover";
  if(Kind=="wiring")RefreshWireD();
  ObserveHappinessConfirmationD();
  if(Kind=="traversal")for(int i=0;i<traversalGatesD.Count;i++)if(Vector2.Distance(p.Center/16,new Vector2(traversalGatesD[i].X,traversalGatesD[i].Y-1))<6)traversalStageD=Math.Max(traversalStageD,i+1);
  if(Kind=="invasion"){
   if(Main.invasionType==1&&!startedInvasion){startedInvasion=true;invasionMax=Main.invasionSizeStart;DE("invasion_start",new {size=invasionMax});}
   if(startedInvasion&&Main.invasionSize==0&&!finishedInvasion){finishedInvasion=true;DE("invasion_finished",new {remaining=0});}
  }
  if(Kind=="eye"){
   var n=Main.npc.FirstOrDefault(a=>a!=null&&a.active&&a.type==NPCID.EyeofCthulhu);
   if(n!=null&&eyeNPC==null)unavailableD="missing_boss_birth";
   if(n!=null&&n!=eyeNPC)unavailableD="repeated_boss_spawn";
   if(n!=null&&!eyeKilled){if(n.lifeMax!=eyeMax)unavailableD="changed_frozen_boss_hp";else eyeHP=n.life;}
  }
 }
 static bool DiverseTerminal(){return ready&&(ticks>=BudgetTicks||unavailableD!=null||Kind=="eye"&&(Main.LocalPlayer.dead||Main.LocalPlayer.statLife<=0||eyeKilled||eyeNPC!=null&&!eyeNPC.active)||Kind=="invasion"&&finishedInvasion);}
 static void WriteDiverse(){
  var p=Main.LocalPlayer;RefreshRoomsD();var goblin=Main.npc.FirstOrDefault(n=>n!=null&&n.active&&n.type==NPCID.GoblinTinkerer);
  var pylons=new List<object>();if(Kind=="pylons")foreach(var info in Main.PylonSystem.Pylons)pylons.Add(new {type=(int)info.TypeOfPylon,x=info.PositionInTiles.X,y=info.PositionInTiles.Y,valid=PylonValidD(info)});
  double price=goblin==null?0:HomePriceD(p,goblin);
  bool housed=HousedD(goblin),neighbors=Main.npc.Where(n=>n!=null&&n.active&&(n.type==NPCID.Mechanic||n.type==NPCID.DyeTrader)).Count(n=>HousedD(n))==2;
  bool undergroundHome=goblin!=null&&goblin.homeTileY>Main.worldSurface,underground=p.Center.Y/16>Main.worldSurface,talking=goblin!=null&&p.talkNPC==goblin.whoAmI;
  // Closing a verified shop does not erase a still-valid solution. Recheck all
  // native conditions; destruction, death or loss of happiness clears the receipt.
  ObserveHappinessConfirmationD();
  var shop=new {initial=initialPrice,current=price,goblin_housed=housed,neighbors_housed=neighbors,underground_home=undergroundHome,interaction_underground=underground,talking=talking,shop_confirmed=happinessShopConfirmedD};
  var state=new {ready=ready,paused=remaining==0,snapshot_id=++snapshots,command_id=command,ticks_elapsed=ticks,elapsed_game_seconds=ticks/60.0,presented_ticks=presented,rendered_ticks=rendered,remaining_frames=remaining,terminal=DiverseTerminal(),hp=Math.Max(0,p.statLife),dead=p.dead,deaths=deathsD,selected_slot=p.selectedItem+1,hotbar=p.inventory.Take(10).Select((i,s)=>new {slot=s+1,name=i.Name,type=i.type,stack=i.stack}),ammo=p.inventory[54].stack,buffs=p.buffType.Select((v,i)=>new {type=v,time=p.buffTime[i]}).Where(v=>v.type>0&&v.time>0),x=p.position.X,y=p.position.Y,world_time=Main.time,day_time=Main.dayTime,collector_version=CaveV2D?"terraria-cave-exploration-events-v2":"terraria-diverse-events-v3",scenario_identity=new {scenario=scenario,kind=Kind,entry_validated=entryValidated},native_event_seq=seqD,unavailable=unavailableD,
   native_facts=new {item_ids=new {gold_ore=ItemID.GoldOre,gold_bar=ItemID.GoldBar,gold_sword=ItemID.GoldBroadsword,life_crystal=ItemID.LifeCrystal,spelunker=ItemID.SpelunkerPotion,rocket_boots=ItemID.RocketBoots},inventory=p.inventory.Select((i,s)=>new {slot=s,type=i.type,stack=i.stack}),armor=p.armor.Select((i,s)=>new {slot=s,type=i.type,stack=i.stack}),mouse_item=new {type=Main.mouseItem.type,stack=Main.mouseItem.stack},permanent_hp=p.statLifeMax,initial_hp=initialHP,rooms=roomFacts,goblin=shop,pylons=pylons,quest=Main.anglerQuest,initial_quest=initialQuest,quest_item=Main.anglerQuestItemNetIDs[initialQuest],initial_quest_count=questCount,quest_count_delta=p.anglerQuestsFinished-questCount,day_count=daysD,wire_revision=wireRevision,lights=LightD(),invasion_started=startedInvasion,invasion_finished=finishedInvasion,invasion_max=invasionMax,invasion_remaining=Main.invasionSize,eye_summoned=eyeNPC!=null,eye_killed=eyeKilled,eye_max=eyeMax,eye_remaining=eyeHP,sign=p.sign,sign_x=p.sign>=0&&Main.sign[p.sign]!=null?Main.sign[p.sign].x:-1,sign_y=p.sign>=0&&Main.sign[p.sign]!=null?Main.sign[p.sign].y:-1,bottle_station=bottlePointsD.Any(v=>{var a=v.Split(',');return ActiveTile(int.Parse(a[0]),int.Parse(a[1]),TileID.Bottles);}),traversal_stage=traversalStageD,cave_goal=CaveFactsD(),position_tiles=new[]{p.Center.X/16,p.Center.Y/16},target=new[]{targetX,targetY},camp=new[]{campX,campY}},error=(string)null};
  string path=Path.Combine(dir,"state.json");File.WriteAllText(path+".tmp",JsonD(state));if(File.Exists(path))File.Delete(path);File.Move(path+".tmp",path);dirty=false;
 }
}
