using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

// Explicit controller axes and bounded simulation time. No steering/route policy.
public static class GamebenchRally {
 static bool installed;
 public static bool StartupSettled,StartupSettling;public static int StartupSettleFrames;
 public static void BeginStartupSettle(){if(!GamebenchRallyClock.Ready && !StartupSettled){StartupSettling=true;StartupSettleFrames=0;}}
 public static void CompleteStartupSettle(){if(!GamebenchRallyClock.Ready){StartupSettling=false;StartupSettled=true;}}

 public static float BestRouteFraction;
 public static float RouteLength,RouteDistance;
 static Vector3[] frozenRoute;static float[] routeArc;static int arcStart,arcEnd;static bool routeOriginSet;static float routeOrigin;
 public static int RouteSamples,RouteStart,RouteEnd,RouteCurrent;
 public static int ResetSamples,OutOfBoundsSamples;
 public static bool RouteResetting,RouteOutOfBounds;
 public static float NativeThrottle,NativeBrake,NativeSteering,NativeClutch,NativeHandbrake;
 public static int NativeGear;
 static object Field(object value,string name){return value.GetType().GetField(name,System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.Public|System.Reflection.BindingFlags.NonPublic).GetValue(value);}
 // Observe the original sequential-waypoint tracker after its own reset checks.
 // No arbitrary nearest point search; backwards/repeated driving never adds credit.
 public static void ObserveRoute(OutOfBoundsManager route){
  if(!GamebenchRallyClock.Ready || Time.timeScale<=0)return;
  RouteStart=(int)Field(route,"StartingWaypointIndex");RouteEnd=(int)Field(route,"LastWaypointIndex");RouteCurrent=route.GetCurrentWaypointIndex();
  RouteResetting=(bool)Field(route,"isResettingInProgress") || (bool)Field(route,"isShowingOutOfBoundsAnimation");
  RouteOutOfBounds=(float)Field(route,"distanceBetweenPlayerAndClosestWaypoint")>=(float)Field(route,"RESET_DISTANCE");
  if(RouteResetting){ResetSamples++;return;}
  if(RouteOutOfBounds){OutOfBoundsSamples++;return;}
  if(RouteEnd<=RouteStart)return;
  var em=(EventManager)Field(route,"eventManager");
  var points=(Vector3[])Field(route,"_cachedWaypoints");
  if(points==null || RouteStart<0 || RouteEnd>=points.Length)throw new Exception("Invalid native route bounds");
  if(frozenRoute==null){
   frozenRoute=(Vector3[])points.Clone();arcStart=RouteStart;arcEnd=RouteEnd;
   routeArc=new float[points.Length];
   for(int i=arcStart+1;i<=arcEnd;i++)routeArc[i]=routeArc[i-1]+Vector3.Distance(frozenRoute[i-1],frozenRoute[i]);
   RouteLength=routeArc[arcEnd];if(RouteLength<=0)throw new Exception("Empty native route arc length");
  }
  if(RouteStart!=arcStart || RouteEnd!=arcEnd || points.Length!=frozenRoute.Length)throw new Exception("Native route changed during fixed task");
  // Project only onto the two segments neighboring the original tracker's
  // current waypoint. A distant parallel road cannot steal nearest-point credit.
  Vector3 position=em.playerManager.playerRigidBody.position;
  float closest=float.PositiveInfinity,distance=0;
  int current=Mathf.Clamp(RouteCurrent,arcStart,arcEnd);
  for(int i=Math.Max(arcStart,current-1);i<=Math.Min(arcEnd-1,current);i++){
   Vector3 delta=frozenRoute[i+1]-frozenRoute[i];float length2=delta.sqrMagnitude;
   if(length2<=0)continue;
   float t=Mathf.Clamp01(Vector3.Dot(position-frozenRoute[i],delta)/length2);
   float separation=(position-(frozenRoute[i]+delta*t)).sqrMagnitude;
   if(separation<closest){closest=separation;distance=routeArc[i]+t*(routeArc[i+1]-routeArc[i]);}
  }
  if(float.IsPositiveInfinity(closest))throw new Exception("No native neighboring route segment");
  // The first native countdown sample fixes the vehicle's starting projection;
  // standing on a sparsely sampled start segment must not earn free progress.
  if(!routeOriginSet){routeOrigin=distance;RouteLength-=routeOrigin;routeOriginSet=true;if(RouteLength<=0)throw new Exception("Invalid native start projection");}
  if((int)em.status!=3)return;
  RouteDistance=Math.Max(0,distance-routeOrigin);RouteSamples++;
  BestRouteFraction=Math.Max(BestRouteFraction,Mathf.Clamp01(RouteDistance/RouteLength));
 }
 public static void Install() {
  if(installed || String.IsNullOrEmpty(Environment.GetEnvironmentVariable("GAMEBENCH_RALLY_DIR")))return;
  installed=true;var go=new GameObject("GamebenchSession");UnityEngine.Object.DontDestroyOnLoad(go);go.AddComponent<GamebenchRallyClock>();
 }
 public static void SetTimeScale(float value){if(!GamebenchRallyClock.Ready)Time.timeScale=value;}
 // Keep the gameplay camera on the same clock as the physics window.
 public static bool CameraMayUpdate(){return !GamebenchRallyClock.Ready || Time.timeScale>0;}
 public static float CameraDeltaTime(){return GamebenchRallyClock.Ready?Time.deltaTime:Time.unscaledDeltaTime;}
 // Gameplay screen transitions use the simulation clock; setup keeps native timing.
 public static bool StartingStage;
 public static LTDescr ScreenFadeClock(LTDescr tween,bool ignoreTimeScale){
  if(!StartingStage && !GamebenchRallyClock.Ready)return tween.setIgnoreTimeScale(ignoreTimeScale);
  // In this LeanTween version setIgnoreTimeScale(false) also clears usesNormalDt.
  // Select scaled dt explicitly; otherwise updateInternal reuses another tween's dt.
  tween.useEstimatedTime=false;tween.useFrames=false;tween.useManualTime=false;tween.usesNormalDt=true;
  return tween;
 }

 // Supply joystick axes before the original controller's deadzones, damage
 // alignment, countdown clutch/handbrake and finish braking guards.
 static string[] rawAxisNames;
 public static float ReadAxis(Rewired.Player player,string name){
  if(!GamebenchRallyClock.Ready || GamebenchRallyClock.UseGUI)return player.GetAxisRaw(name);
  if(rawAxisNames==null){
   var car=GameEntryPoint.EventManager.playerManager.carcontroller as AxisCarController;
   if(car==null)throw new Exception("Unsupported native player controller");
   var flags=System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.Public|System.Reflection.BindingFlags.NonPublic;
   rawAxisNames=new[]{"throttleAxis","brakeAxis","steerAxis","handbrakeAxis"}.Select(field=>(string)typeof(AxisCarController).GetField(field,flags).GetValue(car)).ToArray();
   if(rawAxisNames.Any(String.IsNullOrEmpty) || rawAxisNames.Distinct().Count()!=4)throw new Exception("Invalid original raw axis bindings");
  }
  if(name==rawAxisNames[0])return GamebenchRallyClock.Throttle;
  if(name==rawAxisNames[1])return GamebenchRallyClock.Brake;
  if(name==rawAxisNames[2])return GamebenchRallyClock.Steering;
  if(name==rawAxisNames[3])return GamebenchRallyClock.Handbrake;
  return player.GetAxisRaw(name);
 }
 public static void Input(CarController car) {
  NativeThrottle=car.throttleInput;NativeBrake=car.brakeInput;NativeSteering=car.steerInput;NativeClutch=car.clutchInput;NativeHandbrake=car.handbrakeInput;NativeGear=((Drivetrain)Field(car,"drivetrain")).gear;
  // Observation only. All effective inputs are produced by the original controller.
 }
}
[Serializable] public class RallyCommand {public int id;public int frame_count=-1;public float advance_ms;public float throttle;public float brake;public float steering;public float handbrake;public bool gui;public int gui_key_mask,gui_button_mask;}
[Serializable] public class RallyState {
 public bool startup_settled;public int startup_settle_frames;
 public int revision,command_id,remaining_frames,advanced_frames;
 public int native_input_reset_seq;
 public string route_collector="native-local-route-arc-v2";
 public float route_length,route_distance;
 public float best_valid_route_fraction;public int route_samples,route_start,route_end,route_current;
 public bool route_resetting,route_out_of_bounds;public int route_reset_samples,route_out_of_bounds_samples;
 public float native_throttle,native_brake,native_steering,native_clutch,native_handbrake;public int native_gear;
 public bool key_up,key_w,application_focused;public string keyboard_maps;
 public bool ready,paused,finished,terminal_damage,intro_active,stage_camera_active;
 public bool hud_speed_valid;public int hud_speed;public string hud_speed_unit;
 public float physical_speed_mps,forward_speed_mps,car_yaw,screen_fade_alpha;
 public string error,scene,stage,car,weather,status,renderer,vendor,profile;
 public float native_time_ms,game_advance_ms,speed_kmh,x,y,z,camera_x,camera_y,camera_z,camera_pitch,camera_yaw,camera_roll;
}
[Serializable]
public class RallyStageIdentity {
 public string profile,stage,scene,car,weather;
 public int area,scene_constant,road_primary,road_secondary;
 public float distance_km;public bool forward;
}
[DefaultExecutionOrder(-32000)]
public class GamebenchRallyClock:MonoBehaviour {
 public static bool Ready,UseGUI;public static float Throttle,Brake,Steering,Handbrake;
 public static int NativeInputResetSeq;
 public static void ObserveNativeInputReset(){if(Ready)NativeInputResetSeq++;}
 string keyboardMapSnapshot;string profile;string dir;bool setup,started,introSkipped;int frames,id,revision,total;float lastPublish;
 Stage stage;Car car;string error;
 static EventManager NativeEvent(){return (EventManager)typeof(GameEntryPoint).GetField("eventManager",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Static).GetValue(null);}
 void Awake(){dir=Environment.GetEnvironmentVariable("GAMEBENCH_RALLY_DIR");Application.runInBackground=true;Application.targetFrameRate=60;Time.captureDeltaTime=1f/60f;}
 void Setup() {
  // This process owns an isolated X display without a desktop window manager.
  // Rewired otherwise discards real keyboard events despite Unity receiving them.
  Rewired.ReInput.configuration.ignoreInputWhenAppNotInFocus=false;
  SaveGame.SetInt("SETTINGS_SPEED_UNITS",1); // Use the native metric HUD consistently.
  GameModeManager.SetGameMode(GameModeManager.GAME_MODES.TIME_ATTACK);
  profile=Environment.GetEnvironmentVariable("GAMEBENCH_RALLY_PROFILE")??"benchmark";
  bool bright=File.Exists(Path.Combine(dir,"registered-stage.json"));
  // Optional asset discovery is separate from normal episode startup. Some
  // native enum values represent areas with no stage catalog in this version.
  if(Environment.GetEnvironmentVariable("GAMEBENCH_RALLY_DISCOVER_CATALOG")=="1"){
   var catalog=new List<RallyStageIdentity>();
   var unavailable=new List<int>();
   foreach(AreaManager.Areas area in Enum.GetValues(typeof(AreaManager.Areas))){
    var stages=AreaManager.GetStagesForCurrentArea(area);
    if(stages==null){unavailable.Add((int)area);continue;}
    foreach(var v in stages.Where(v=>v.IsForwardStage))catalog.Add(new RallyStageIdentity{profile="",stage=v.Name,scene="",car="Car_Mini",weather="Afternoon",area=(int)v.Area,scene_constant=v.SceneConstant,distance_km=v.Distance,road_primary=(int)v.RoadSurfacePrimary,road_secondary=(int)v.RoadSurfaceSecondary,forward=v.IsForwardStage});
   }
   File.WriteAllText(Path.Combine(dir,"original-stage-catalog.json"),"["+string.Join(",",catalog.Select(v=>JsonUtility.ToJson(v)))+"]");
   File.WriteAllText(Path.Combine(dir,"unavailable-stage-areas.json"),"["+string.Join(",",unavailable)+"]");
  }
  car=bright?CarManager.SixtiesCarList.Single(c=>c.prefabName=="Car_Mini"):CarManager.GroupBCarList.First(c=>c.prefabName==Car.QUATTRO_S1E2);
  CarManager.SetChosenClass(car.carClass);CarManager.SetChosenCar(car);
  var season=JsonUtility.FromJson<Season>(File.ReadAllText(Path.Combine(dir,"starting-season.json")));
  if(season.Rallies.Count!=1 || season.Rallies[0].StageList.Count!=1 || season.Rallies[0].CurrentStageIndex!=0 || season.CurrentRallyIndex!=0 || season.SelectedCar.prefabName!=car.prefabName)throw new Exception("Invalid starting season");
  stage=season.Rallies[0].StageList[0];
  if(bright){
   var expected=JsonUtility.FromJson<RallyStageIdentity>(File.ReadAllText(Path.Combine(dir,"registered-stage.json")));
   if(expected==null || expected.profile!=profile || expected.car!="Car_Mini" || !new[]{"Morning","Afternoon","Sunset","Night"}.Contains(expected.weather) || !expected.forward)throw new Exception("Invalid registered stage specification");
   var weather=(ConditionTypes.Weather)Enum.Parse(typeof(ConditionTypes.Weather),expected.weather);
   if(!stage.IsForwardStage || stage.Name!=expected.stage || (int)stage.Area!=expected.area || stage.SceneConstant!=expected.scene_constant || stage.Weather!=weather || stage.Distance!=expected.distance_km || (int)stage.RoadSurfacePrimary!=expected.road_primary || (int)stage.RoadSurfaceSecondary!=expected.road_secondary)throw new Exception("Season differs from registered stage");
   var original=AreaManager.GetStagesForCurrentArea(stage.Area).Single(v=>v.Name==stage.Name && v.IsForwardStage);
   if(original.SceneConstant!=stage.SceneConstant || original.Distance!=stage.Distance || original.RoadSurfacePrimary!=stage.RoadSurfacePrimary || original.RoadSurfaceSecondary!=stage.RoadSurfaceSecondary)throw new Exception("Season does not match original native stage catalog");
   if(season.Rallies[0].CurrentArea!=stage.Area || season.CarClass!=car.carClass)throw new Exception("Season area or car class differs");
   stage=new Stage(original);stage.Weather=weather;season.Rallies[0].StageList[0]=stage;
  }else if(!stage.IsForwardStage || stage.Name!="noormarkku" || stage.Weather!=ConditionTypes.Weather.Rain || stage.Area!=AreaManager.Areas.FINLAND)throw new Exception("Wrong starting stage");
  if(profile=="easy"){
   stage=new Stage(AreaManager.GetStagesForCurrentArea(AreaManager.Areas.GERMANY).Single(s=>s.Name=="hockweiler" && s.IsForwardStage));
   stage.Weather=ConditionTypes.Weather.Afternoon;
   car=CarManager.SixtiesCarList.Single(c=>c.prefabName=="Car_Mini");
   season.CarClass=car.carClass;
   season.Rallies[0].CurrentArea=stage.Area;
   season.Rallies[0].StageList[0]=stage;
   CarManager.SetChosenClass(car.carClass);CarManager.SetChosenCar(car);
  }else if(profile!="benchmark" && !bright)throw new Exception("Unknown rally profile");
  season.SelectedCar=car;
  GameModeManager.RallyManager.SeasonData=season;
  File.WriteAllText(Path.Combine(dir,"setup-season.json"),JsonUtility.ToJson(season,true));
  GameModeManager.RallyManager.LoadFirstStage();
 }
 void FixedUpdate(){if(GamebenchRally.StartupSettling && !Ready)GamebenchRally.StartupSettleFrames++;}
 // Read physical Unity input only; never synthesize native controller values.
 static bool GUIInputMatches(RallyCommand c) {
  var keys=new KeyCode[]{KeyCode.UpArrow,KeyCode.DownArrow,KeyCode.LeftArrow,KeyCode.RightArrow,KeyCode.W,KeyCode.A,KeyCode.S,KeyCode.D,KeyCode.Space};
  for(int k=0;k<keys.Length;k++)if(UnityEngine.Input.GetKey(keys[k])!=((c.gui_key_mask&(1<<k))!=0))return false;
  // Harness buttons 1/2/3 are left/middle/right; Unity indices are 0/2/1.
  var buttons=new int[]{0,2,1};
  for(int b=0;b<3;b++)if(UnityEngine.Input.GetMouseButton(buttons[b])!=((c.gui_button_mask&(1<<b))!=0))return false;
  return true;
 }
 void Update() {
  try {
   if(error!=null){Time.timeScale=0;Publish();return;}
   if(!setup && SceneManager.GetActiveScene().name=="MainMenu" && Time.realtimeSinceStartup>5 && GameModeManager.instance!=null) {
    setup=true;Setup();
   }
   var em=NativeEvent();
   if(setup && em!=null && !Ready) {
    if(!introSkipped && em.status==EventStatusEnums.EventStatus.INTRO_CINEMATIC){
     var intro=UnityEngine.Object.FindObjectOfType<StageIntroCinematic>();
     if(intro!=null && intro.enabled){
      // Match the native skip button: cancel the dolly loop/tweens, then run
      // its full fade, letterbox, camera and pre-stage panel cleanup.
      introSkipped=true;
      typeof(StageIntroCinematic).GetField("isFinishingCinematic",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).SetValue(intro,true);
      intro.StopAllCoroutines();LeanTween.cancelAll();intro.StartCoroutine("FinishCinematic");
     }
    }
    if(!started && em.status==EventStatusEnums.EventStatus.IN_PRE_STAGE_SCREEN && GamebenchRally.StartupSettled && em.playerManager!=null && em.playerManager.playerRigidBody!=null && em.playerManager.playerRigidBody.isKinematic){started=true;GamebenchRally.StartingStage=true;em.preStageScreen.StartStage();}
    if(started && (bool)typeof(CountdownTimer).GetField("IsCountdownRunning",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic).GetValue(em.preStageScreen.countdownTimer) && em.hudManager.ScreenFadeGroup.alpha==0 && em.status==EventStatusEnums.EventStatus.WAITING_TO_BEGIN && em.stageTimerManager!=null && em.playerManager!=null && em.cameraManager.stageCamera.enabled && !UnityEngine.Object.FindObjectsOfType<StageIntroCinematic>().Any(v=>v.enabled)) {
     // Native transition fades/waits are complete. Overview has yielded before the countdown.
     // The guarded native countdown remains part of the requested simulation budget.
     // Capture completed physical frames without wall-time-dependent render interpolation.
     // Keep native physics, vehicle parameters, inputs and the paused EventManager guard.
     em.playerManager.playerRigidBody.interpolation=RigidbodyInterpolation.None;
     Ready=true;Time.timeScale=0;Time.captureDeltaTime=1f/60f;
    }
   }
   if(Ready) {
    var path=Path.Combine(dir,"command.json");
    if(frames==0 && File.Exists(path)) {
     var c=JsonUtility.FromJson<RallyCommand>(File.ReadAllText(path));
     if(c.id<=id || c.advance_ms<0 || c.advance_ms>5000 || c.throttle<0 || c.throttle>1 || c.brake<0 || c.brake>1 || Math.Abs(c.steering)>1 || c.handbrake<0 || c.handbrake>1)throw new Exception("Invalid controller command");
     if(c.frame_count< -1 || c.frame_count>300)throw new Exception("Invalid frame count");
     if(c.gui_key_mask<0 || c.gui_key_mask>511 || c.gui_button_mask<0 || c.gui_button_mask>7)throw new Exception("Invalid physical input acknowledgement mask");
     if(c.gui && !GUIInputMatches(c)){Time.timeScale=0;return;}
     File.Delete(path);
     UseGUI=c.gui;id=c.id;frames=c.frame_count>=0?c.frame_count:(int)Math.Ceiling(c.advance_ms*60/1000);
     Throttle=c.throttle;Brake=c.brake;Steering=c.steering;Handbrake=c.handbrake;
    }
    if(frames>0){Time.timeScale=1;frames--;total++;}
    else{Time.timeScale=0;Throttle=Brake=Steering=Handbrake=0;}
   }
  }catch(Exception e){error=e.ToString();Debug.LogError(error);Time.timeScale=0;}
 }
 void LateUpdate(){if(Time.realtimeSinceStartup-lastPublish>.1f || Ready && frames==0)Publish();}
 void Publish() {
  lastPublish=Time.realtimeSinceStartup;
  var s=new RallyState{profile=profile,revision=++revision,command_id=id,remaining_frames=frames,advanced_frames=total,ready=Ready,paused=Ready && Time.timeScale==0,error=error,scene=SceneManager.GetActiveScene().name,stage=stage==null?"":stage.Name,car=car==null?"":car.prefabName,weather=stage==null?"":stage.Weather.ToString(),renderer=SystemInfo.graphicsDeviceName,vendor=SystemInfo.graphicsDeviceVendor,game_advance_ms=total*1000f/60};
  RallyStageIdentity identity=null;
  if(stage!=null && car!=null)identity=new RallyStageIdentity{profile=profile,stage=stage.Name,scene=s.scene,car=car.prefabName,weather=stage.Weather.ToString(),area=(int)stage.Area,scene_constant=stage.SceneConstant,distance_km=stage.Distance,road_primary=(int)stage.RoadSurfacePrimary,road_secondary=(int)stage.RoadSurfaceSecondary,forward=stage.IsForwardStage};
  var em=NativeEvent();
  s.best_valid_route_fraction=GamebenchRally.BestRouteFraction;s.route_samples=GamebenchRally.RouteSamples;s.route_start=GamebenchRally.RouteStart;s.route_end=GamebenchRally.RouteEnd;s.route_current=GamebenchRally.RouteCurrent;
  s.route_length=GamebenchRally.RouteLength;s.route_distance=GamebenchRally.RouteDistance;
  s.route_resetting=GamebenchRally.RouteResetting;s.route_out_of_bounds=GamebenchRally.RouteOutOfBounds;s.route_reset_samples=GamebenchRally.ResetSamples;s.route_out_of_bounds_samples=GamebenchRally.OutOfBoundsSamples;
  s.native_throttle=GamebenchRally.NativeThrottle;s.native_brake=GamebenchRally.NativeBrake;s.native_steering=GamebenchRally.NativeSteering;s.native_clutch=GamebenchRally.NativeClutch;s.native_handbrake=GamebenchRally.NativeHandbrake;s.native_gear=GamebenchRally.NativeGear;
  s.native_input_reset_seq=NativeInputResetSeq;
  s.key_up=UnityEngine.Input.GetKey(KeyCode.UpArrow);s.key_w=UnityEngine.Input.GetKey(KeyCode.W);s.application_focused=Application.isFocused;
  if(Ready && keyboardMapSnapshot==null)keyboardMapSnapshot=string.Join(";",Rewired.ReInput.players.GetPlayer(0).controllers.maps.GetAllMaps(Rewired.ControllerType.Keyboard).SelectMany(m=>m.AllMaps.Select(v=>m.categoryId+":"+m.enabled+":"+Rewired.ReInput.mapping.GetAction(v.actionId).name+":"+v.keyCode)));
  if(em!=null){s.intro_active=UnityEngine.Object.FindObjectsOfType<StageIntroCinematic>().Any(v=>v.enabled);s.stage_camera_active=em.cameraManager!=null && em.cameraManager.stageCamera.enabled;
   if(em.cameraManager!=null){var ct=em.cameraManager.stageCamera.transform;var cp=ct.position;var cr=ct.eulerAngles;s.camera_x=cp.x;s.camera_y=cp.y;s.camera_z=cp.z;s.camera_pitch=cr.x;s.camera_yaw=cr.y;s.camera_roll=cr.z;}
   s.status=em.status.ToString();s.finished=em.status==EventStatusEnums.EventStatus.FINISHED || em.status==EventStatusEnums.EventStatus.FINISHED_SCREEN || em.status==EventStatusEnums.EventStatus.FINISHING_STAGE_ANIMATION;
   if(em.stageTimerManager!=null){s.native_time_ms=em.stageTimerManager.GetStageTimeMS()*1000f;s.terminal_damage=em.stageTimerManager.IsTerminalDamaged;}
   if(em.playerManager!=null && em.playerManager.playerRigidBody!=null){var body=em.playerManager.playerRigidBody;s.physical_speed_mps=body.velocity.magnitude;s.forward_speed_mps=body.transform.InverseTransformDirection(body.velocity).z;s.car_yaw=body.transform.eulerAngles.y;s.x=body.position.x;s.y=body.position.y;s.z=body.position.z;}}
  if(em!=null && em.hudManager!=null){
   var hud=em.hudManager;int displayed;
   s.hud_speed_unit=hud.SpeedUnits==null?"":hud.SpeedUnits.text;
   s.hud_speed_valid=hud.SpeedoText!=null && Int32.TryParse(hud.SpeedoText.text,out displayed);
   if(s.hud_speed_valid){Int32.TryParse(hud.SpeedoText.text,out displayed);s.hud_speed=displayed;s.speed_kmh=s.hud_speed_unit=="mph"?displayed*1.609344f:displayed;}
   s.screen_fade_alpha=hud.ScreenFadeGroup==null?0:hud.ScreenFadeGroup.alpha;
  }
  s.keyboard_maps=keyboardMapSnapshot;s.startup_settled=GamebenchRally.StartupSettled;s.startup_settle_frames=GamebenchRally.StartupSettleFrames;
  // Nested identity was absent in observed native output. Serialize the
  // actual native identity as its own root object.
  var stateJson=JsonUtility.ToJson(s);
  if(identity!=null)stateJson=stateJson.Substring(0,stateJson.Length-1)+",\"scenario_identity\":"+JsonUtility.ToJson(identity)+"}";
  var path=Path.Combine(dir,"state.json");File.WriteAllText(path+".tmp",stateJson);
  if(File.Exists(path))File.Delete(path);File.Move(path+".tmp",path);
 }
}
