// Read-only snapshots on the game thread; disk IO is isolated on a worker.
using System; using System.IO; using System.Reflection; using System.Collections;
using System.Collections.Concurrent; using System.Collections.Generic; using System.Threading; using System.Globalization;
public class StartupHook {
 public static void Initialize() { GamebenchObserver.Start(); }
}
public static class GamebenchObserver {
 static ConcurrentQueue<string> queue = new ConcurrentQueue<string>();
 static int started; static string destination;
 static object activeScore,activePlayer;
 static bool gradient {get{return Environment.GetEnvironmentVariable("GAMEBENCH_OSU_GRADIENT")=="1";}}
 static Dictionary<object,string> objectIDs=new Dictionary<object,string>();
 static Dictionary<string,double> objectWeights=new Dictionary<string,double>(),objectTimes=new Dictionary<string,double>();
 static double lastEarned,lastMaximum;static int resultSequence;
 static object Invoke(object o,string name,params object[] args){
  for(Type t=o.GetType();t!=null;t=t.BaseType){foreach(var m in t.GetMethods(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly))
   if(m.Name==name&&m.GetParameters().Length==args.Length)return m.Invoke(o,args);}
  throw new Exception("Missing native method "+name);
 }
 static bool AffectsAccuracy(object result){
  var type=activeScore.GetType().Assembly.GetType("osu.Game.Rulesets.Scoring.HitResultExtensions")??activeScore.GetType().BaseType.Assembly.GetType("osu.Game.Rulesets.Scoring.HitResultExtensions");
  if(type==null)foreach(var assembly in AppDomain.CurrentDomain.GetAssemblies()){type=assembly.GetType("osu.Game.Rulesets.Scoring.HitResultExtensions");if(type!=null)break;}
  return (bool)type.GetMethod("AffectsAccuracy",BindingFlags.Static|BindingFlags.Public).Invoke(null,new[]{result});
 }
 static void FreezeObject(object hit,string ident,double rootTime){
  objectIDs.Add(hit,ident);objectTimes[ident]=rootTime;
  var judgement=Read(hit,"Judgement");var maximum=Read(judgement,"MaxResult");
  objectWeights[ident]=maximum!=null&&AffectsAccuracy(maximum)?Convert.ToDouble(Invoke(activeScore,"GetBaseScoreForResult",maximum)):0.0;
  var nested=Read(hit,"NestedHitObjects") as IEnumerable;int i=0;
  if(nested!=null)foreach(var child in nested)FreezeObject(child,ident+"/"+(i++),rootTime);
 }
 static void FreezeChart(){
  objectIDs.Clear();objectWeights.Clear();objectTimes.Clear();resultSequence=0;
  var beatmap=Read(Read(activeScore,"Beatmap"),"Value");var objects=Read(beatmap,"HitObjects") as IEnumerable;
  if(objects==null)throw new Exception("Missing complete native scoring objects");
  int i=0;double sum=0.0;foreach(var hit in objects)FreezeObject(hit,(i++).ToString(),Convert.ToDouble(Read(hit,"StartTime")));
  string rows="";foreach(var pair in objectWeights){sum+=pair.Value;if(rows.Length>0)rows+=",";rows+="{\"id\":"+JsonString(pair.Key)+",\"root_head_ms\":"+Num(objectTimes[pair.Key])+",\"maximum_weight\":"+Num(pair.Value)+"}";}
  if(sum!=Convert.ToDouble(Read(activeScore,"maximumBaseScore")))throw new Exception("Native full-chart denominator mismatch");
  lastEarned=Convert.ToDouble(Read(activeScore,"currentBaseScore"));lastMaximum=Convert.ToDouble(Read(activeScore,"currentMaximumBaseScore"));
  if(lastEarned!=0||lastMaximum!=0)throw new Exception("Native chart entry already judged");
  queue.Enqueue("{\"event\":\"chart_contract\",\"maximum_base_score\":"+Num(sum)+",\"objects\":["+rows+"],\"native_chart\":"+Identity()+"}");
 }
 public static void ObserveResult(object score,object result){
  if(!Object.ReferenceEquals(score,activeScore))return;
  if(!gradient){Observe(score,"judgement");return;}
  try{
   double earned=Convert.ToDouble(Read(score,"currentBaseScore")),maximum=Convert.ToDouble(Read(score,"currentMaximumBaseScore"));
   double delta=earned-lastEarned,weight=maximum-lastMaximum;lastEarned=earned;lastMaximum=maximum;
   if(weight==0&&delta==0)return;
   var hit=Read(result,"HitObject");string ident;if(!objectIDs.TryGetValue(hit,out ident)||objectWeights[ident]!=weight||delta<0||delta>weight)throw new Exception("Unbound native judgement object");
   queue.Enqueue("{\"event\":\"judgement_detail\",\"seq\":"+(++resultSequence)+",\"object_id\":"+JsonString(ident)+",\"earned_weight\":"+Num(delta)+",\"maximum_weight\":"+Num(weight)+"}");
  }catch(Exception e){queue.Enqueue("{\"event\":\"observer_error\",\"type\":"+JsonString(e.ToString())+"}");}
  Observe(score,"judgement");
 }
 static readonly object ioLock=new object();
 public static void Flush(){lock(ioLock){if(destination==null)return;using(var w=new StreamWriter(destination,true)){string s;while(queue.TryDequeue(out s))w.WriteLine(s);}}}
 public static void Start() {
  if(Interlocked.Exchange(ref started,1)!=0)return;
  destination=Environment.GetEnvironmentVariable("GAMEBENCH_OSU_JUDGE");
  if(String.IsNullOrEmpty(destination))return;
  var t=new Thread(()=>{while(true){Flush();Thread.Sleep(10);}});t.IsBackground=true;t.Start();
  queue.Enqueue("{\"event\":\"observer_ready\"}");
 }
 static object Read(object o,string n) {if(o==null)return null;for(Type t=o.GetType();t!=null;t=t.BaseType){var f=t.GetField(n,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly);if(f!=null)return f.GetValue(o);var p=t.GetProperty(n,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly);if(p!=null)return p.GetValue(o,null);}return null;}
 static string Num(object o) {return o==null?"null":Convert.ToString(o,CultureInfo.InvariantCulture);}
 static string Bind(object o,string n) {return Num(Read(Read(o,n),"Value"));}
 static string JsonString(object value) {
  if(value==null)return "null";
  string result="\"";
  foreach(char c in Convert.ToString(value,CultureInfo.InvariantCulture)) {
   if(c=='\\'||c=='\"')result+="\\"+c;
   else if(c<32)result+="\\u"+((int)c).ToString("x4");
   else result+=c;
  }
  return result+"\"";
 }
 static string Identity() {
  var state=Read(activePlayer,"GameplayState");var beatmap=Read(state,"Beatmap");
  var info=Read(beatmap,"BeatmapInfo");var mods=Read(state,"Mods") as IEnumerable;
  if(info==null||mods==null)throw new Exception("Missing native chart identity");
  string modNames="";
  foreach(var mod in mods){if(modNames.Length>0)modNames+=",";modNames+=JsonString(mod.GetType().FullName);}
  var ruleset=Read(state,"Ruleset");
  return "{\"beatmap_id\":"+Num(Read(info,"OnlineID"))+",\"sha256\":"+JsonString(Read(info,"Hash"))+
   ",\"md5\":"+JsonString(Read(info,"MD5Hash"))+",\"difficulty_name\":"+JsonString(Read(info,"DifficultyName"))+
   ",\"keys\":"+Num(Read(Read(info,"Difficulty"),"CircleSize"))+
   ",\"original_ruleset_id\":"+Num(Read(Read(info,"Ruleset"),"OnlineID"))+
   ",\"live_ruleset_type\":"+JsonString(ruleset==null?null:ruleset.GetType().FullName)+
   ",\"note_heads\":"+Num(Read(Read(beatmap,"HitObjects"),"Count"))+
   ",\"mods\":["+modNames+"],\"rate\":"+Num(Read(Read(activePlayer,"GameplayClockContainer"),"Rate"))+"}";
 }
 public static void Observe(object instance,string kind) {
  try {
   object score=kind=="judgement"?instance:Read(instance,"ScoreProcessor");
   if(kind=="player_ready"){activeScore=score;activePlayer=instance;if(gradient)FreezeChart();}
   // ApplyBeatmap simulates perfect judgements for maximum-score calculation.
   // Only the actual player's processor after LoadComplete belongs to scoring.
   if(score==null || !Object.ReferenceEquals(score,activeScore))return;
   GamebenchOsuClock.Player(instance,kind);
   string stats="";var values=Read(score,"Statistics") as IEnumerable;
   if(values!=null)foreach(var pair in values){if(stats.Length>0)stats+=",";stats+="\""+Read(pair,"Key")+"\":"+Num(Read(pair,"Value"));}
   queue.Enqueue("{\"event\":\""+kind+"\",\"utc_ticks\":"+DateTime.UtcNow.Ticks+",\"score\":"+Bind(score,"TotalScore")+",\"accuracy\":"+Bind(score,"Accuracy")+",\"minimum_accuracy\":"+Bind(score,"MinimumAccuracy")+",\"earned_base_score\":"+Num(Read(score,"currentBaseScore"))+",\"current_maximum_base_score\":"+Num(Read(score,"currentMaximumBaseScore"))+",\"maximum_base_score\":"+Num(Read(score,"maximumBaseScore"))+",\"combo\":"+Bind(score,"Combo")+",\"highest_combo\":"+Bind(score,"HighestCombo")+",\"statistics\":{"+stats+"},\"native_chart\":"+Identity()+"}");
  }catch(Exception e){queue.Enqueue("{\"event\":\"observer_error\",\"type\":\""+e.GetType().Name+"\"}");}
 }
}
