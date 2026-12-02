using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;
using UnityEngine.SceneManagement;

[Serializable] public class OCLevel {
 public string directory,label,world,theme,scene,config,config_type;
 public int index,players,one_star,two_star,three_star,four_star;
 public float time_limit;public int recipes_before_timer;
 public string[] recipes;public bool allowed,hidden;
}
[Serializable] public class OCLevelCatalog { public OCLevel[] levels; }
[Serializable] public class OCSetup {public int index,dlc,rng_seed;}
[Serializable] public class OCState {
 public string scene,game_state,error,renderer,vendor,score_stats;
 public int scene_directories,level_configs;public bool frontend,session,in_round;
 public int points,level_id;public float round_elapsed;
 public bool ready,paused,terminal,new_game_plus;
 public int advanced_frames,remaining_frames,command_id,players,chefs,dlc;
 public int base_score,tips,deductions,deliveries,one_star,two_star,three_star,four_star;
 public string directory,config,chef_positions,bindings,chef_controls,input_diagnostics,game_mode;
 public float elapsed_game_seconds,time_limit;
}
public static class GamebenchOvercooked {
 static bool installed;
 public static void Install() {
  if(installed || String.IsNullOrEmpty(Environment.GetEnvironmentVariable("GAMEBENCH_OVERCOOKED_DIR")))return;
  installed=true;var go=new GameObject("GamebenchOvercookedSession");UnityEngine.Object.DontDestroyOnLoad(go);go.AddComponent<OCObserver>();go.AddComponent<OCClock>();
 }
}
[DefaultExecutionOrder(-32000)]
public class OCObserver:MonoBehaviour {
 public static OCObserver Instance;
 string dir,error;float next;int lastCount=-1;bool loaded;
 public static object Field(object obj,string name) {
  if(obj==null)return null;
  var t=obj.GetType();while(t!=null){var f=t.GetField(name,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static|BindingFlags.DeclaredOnly);if(f!=null)return f.GetValue(obj);t=t.BaseType;}return null;
 }
 void Awake(){Instance=this;dir=Environment.GetEnvironmentVariable("GAMEBENCH_OVERCOOKED_DIR");Application.runInBackground=true;Application.targetFrameRate=60;}
 void LateUpdate(){if(OCClock.Ready && OCClock.Advancing && OCClock.Frames%30==0 && File.Exists(Path.Combine(dir,"debug-input")))Publish();}
 void Update() {
  if(OCClock.Ready)return;
  if(Time.realtimeSinceStartup<next)return;next=Time.realtimeSinceStartup+1;
  try {
   if(!loaded){var safe=UnityEngine.Object.FindObjectOfType<SafeAreaAdjuster>();if(safe!=null && safe.isActiveAndEnabled && !safe.Completed)safe.Hide();}
   var directories=Resources.FindObjectsOfTypeAll<SceneDirectoryData>();var list=new List<OCLevel>();
   foreach(var d in directories)for(int i=0;i<d.Scenes.Length;i++){
    var e=d.Scenes[i];if(e==null || e.SceneVarients==null)continue;
    foreach(var v in e.SceneVarients){
     if(v==null)continue;
     var l=new OCLevel{directory=d.name,index=i,label=e.Label,world=e.World.ToString(),theme=e.Theme.ToString(),scene=v.SceneName,players=v.PlayerCount,one_star=v.OneStarScore,two_star=v.TwoStarScore,three_star=v.ThreeStarScore,four_star=v.FourStarScore,allowed=e.ActuallyAllowed,hidden=e.IsHidden,time_limit=-1};
     if(v.LevelConfig!=null){l.config=v.LevelConfig.name;l.config_type=v.LevelConfig.GetType().Name;
      var k=v.LevelConfig as KitchenLevelConfigBase;if(k!=null){l.recipes_before_timer=k.m_recipesBeforeTimerStarts;try{l.time_limit=k.GetTimeLimit();}catch{}}
      try{l.recipes=v.LevelConfig.GetAllRecipes().Select(r=>r==null?"<null>":r.name).ToArray();}catch{l.recipes=new string[0];}
     }list.Add(l);
    }
   }
   if(list.Count!=lastCount){File.WriteAllText(Path.Combine(dir,"original-level-catalog.json"),"{\"levels\":["+String.Join(",",list.Select(l=>JsonUtility.ToJson(l)).ToArray())+"]}");lastCount=list.Count;}
   var setupPath=Path.Combine(dir,"setup.json");
   if(!loaded && T17FrontendFlow.Instance!=null && File.Exists(setupPath)){
    var setup=JsonUtility.FromJson<OCSetup>(File.ReadAllText(setupPath));
    UnityEngine.Random.InitState(setup.rng_seed);
    var s=T17FrontendFlow.Instance.StartEmptySession((GameSession.GameType)0,setup.dlc);
    if(s==null)throw new Exception("Original campaign session unavailable");
    var progress=new GameProgress.GameProgressData();progress.FillOut(s.Progress.GetSceneDirectory());s.Progress.Load(progress);
    var entry=s.Progress.GetSceneDirectory().Scenes[setup.index];var variant=entry.GetSceneVarient(1);
    s.LevelSettings=new GameSession.GameLevelSettings{SceneDirectoryVarientEntry=variant};s.Progress.SetLastLevelEntered(setup.index);
    typeof(OvercookedEngagementController).GetMethod("SetUsersSticky",BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public).Invoke(GameUtils.RequireManager<OvercookedEngagementController>(),new object[]{true});
    loaded=true;GameUtils.LoadLevel(variant.SceneName);
   }
   Publish();
  }catch(Exception ex){error=ex.ToString();File.WriteAllText(Path.Combine(dir,"observer-error.txt"),error);}
 }
 public void Publish(){
  try{
   var session=GameUtils.GetGameSession();var server=UnityEngine.Object.FindObjectOfType<ServerCampaignFlowController>();
   var state=new OCState{scene=SceneManager.GetActiveScene().name,error=error??OCClock.Error,renderer=SystemInfo.graphicsDeviceName,vendor=SystemInfo.graphicsDeviceVendor,frontend=T17FrontendFlow.Instance!=null,session=session!=null,level_id=-1,
    ready=OCClock.Ready,paused=OCClock.Ready && !OCClock.Advancing,terminal=OCClock.Terminal,advanced_frames=OCClock.Frames,remaining_frames=OCClock.Remaining,command_id=OCClock.CommandId,elapsed_game_seconds=OCClock.Frames/60f};
   try{state.game_state=GameUtils.DebugGetState();}catch{}
   if(session!=null)try{state.level_id=GameUtils.GetLevelID();}catch{}
   if(server!=null){state.in_round=server.InRound;state.points=server.GetPoints(TeamID.One);state.round_elapsed=server.RoundTimer==null?0:server.RoundTimer.TimeElapsed;var monitor=server.GetMonitorForTeam(TeamID.One);if(monitor!=null){var score=monitor.Score;state.score_stats=JsonUtility.ToJson(score);state.base_score=score.TotalBaseScore;state.tips=score.TotalTipsScore;state.deductions=score.TotalTimeExpireDeductions;state.deliveries=score.TotalSuccessfulDeliveries;}}
   if(session!=null && session.LevelSettings!=null && session.LevelSettings.SceneDirectoryVarientEntry!=null){
    var v=session.LevelSettings.SceneDirectoryVarientEntry;state.players=v.PlayerCount;state.dlc=session.DLC;state.directory=session.Progress.GetSceneDirectory().name;state.config=v.LevelConfig.name;state.one_star=v.OneStarScore;state.two_star=v.TwoStarScore;state.three_star=v.ThreeStarScore;state.four_star=v.FourStarScore;
    state.new_game_plus=session.Progress.SaveData.NewGamePlusEnabled;state.time_limit=((KitchenLevelConfigBase)v.LevelConfig).GetTimeLimit();state.game_mode=session.GameModeKind.ToString();
   }
   var chefs=UnityEngine.Object.FindObjectsOfType<PlayerControls>();state.chefs=chefs.Length;
   state.chef_positions=String.Join(";",chefs.OrderBy(c=>c.GetInstanceID()).Select(c=>c.transform.position.ToString("F4")).ToArray());
   state.chef_controls=String.Join(";",chefs.OrderBy(c=>c.GetInstanceID()).Select(c=>"direct="+c.GetDirectlyUnderPlayerControl()+",suppressed="+c.IsSuppressed()+",server="+c.ServerControlled+",enabled="+c.enabled+",scale="+c.MovementScale+",scheme="+(c.ControlScheme==null?"null":c.ControlScheme.Player.ToString())).ToArray());
   if(PlayerInputLookup.IsAwake())state.bindings=String.Join(";",new[]{1,2,3,10,14}.Select(n=>((PlayerInputLookup.LogicalButtonID)n).ToString()+":"+String.Join(",",PlayerInputLookup.GetRealButtons((PlayerInputLookup.LogicalButtonID)n,(PadSide)2).Select(b=>b.ToString()).ToArray())).ToArray());
   // Diagnostics are best-effort; a reflection or empty-chef failure must not void the scored state.
   if(OCClock.Ready)try{
    state.input_diagnostics="sync="+MultiplayerController.IsSynchronisationActive()+";axes="+((ILogicalValue)Field(chefs[0].ControlScheme,"m_moveX")).GetValue()+","+((ILogicalValue)Field(chefs[0].ControlScheme,"m_moveY")).GetValue();
    state.input_diagnostics+=";config="+String.Join("|",PlayerInputLookup.GetInputConfig().m_playerConfigs.Select(c=>c.Player+":"+c.Pad+":"+c.Side).ToArray());
    state.input_diagnostics+=";paused="+String.Join(",",chefs.Select(c=>TimeManager.IsPaused(c.gameObject).ToString()).ToArray());
    state.input_diagnostics+=";keyboard="+String.Join(",",PCPadInputProvider.GetBindings((ControlPadInput.Value)1,true,false).Select(k=>k.ToString()).ToArray());
    var aset=(InControl.PlayerActionSet)typeof(PCPadInputProvider).GetMethod("GetActionSet",BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic).Invoke(null,new object[]{(ControlPadInput.PadNum)0});
    state.input_diagnostics+=";actionset="+(aset==null?"null":"enabled="+aset.Enabled+",tick="+aset.UpdateTick+",device="+aset.Device);
    if(aset!=null)state.input_diagnostics+=";axis_actions="+String.Join(",",((StandardActionSet)aset).ValueActions.Select(k=>k.Key+":"+k.Value.Value).ToArray());
    state.input_diagnostics+=";native_dt="+TimeManager.GetDeltaTime(chefs[0].gameObject)+";scheme_axes="+String.Join("|",chefs.Select(c=>((ILogicalValue)Field(c.ControlScheme,"m_moveX")).GetValue()+","+((ILogicalValue)Field(c.ControlScheme,"m_moveY")).GetValue()).ToArray());
    state.input_diagnostics+=";incontrol="+typeof(InControl.InputManager).GetField("currentTick",BindingFlags.Static|BindingFlags.NonPublic).GetValue(null)+";engaged="+((Array)typeof(GameUtils).GetMethod("GetEngagedAndInGame",BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic).Invoke(null,new object[0])).Length+";raw="+Input.GetKey(KeyCode.S)+","+Input.GetKey(KeyCode.D);
   }catch(Exception ex){state.input_diagnostics="unavailable: "+ex.GetType().Name;}
   var path=Path.Combine(dir,"state.json");File.WriteAllText(path+".tmp",JsonUtility.ToJson(state,true));if(File.Exists(path))File.Delete(path);File.Move(path+".tmp",path);
   if(OCClock.Advancing && File.Exists(Path.Combine(dir,"debug-input")))File.AppendAllText(Path.Combine(dir,"input-trace.jsonl"),JsonUtility.ToJson(state)+"\n");
  }catch(Exception ex){error=ex.ToString();File.WriteAllText(Path.Combine(dir,"observer-error.txt"),error);}
 }
}
