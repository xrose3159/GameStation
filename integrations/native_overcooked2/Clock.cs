using System;
using System.IO;
using System.Collections;
using UnityEngine;

[Serializable] public class OCCommand {public int id,frames,key_mask;}
// Decision boundaries occur AFTER native physics, Update, coroutines and rendering.
// Original Update/iterator methods are gated while paused so input edges survive.
[DefaultExecutionOrder(-32000)]
public class OCClock:MonoBehaviour {
 public static OCClock Instance;
 public static bool Ready,Advancing,Terminal,Arming;
 public static int Frames,CommandId,Remaining;
 public static string Error;
 static float baseTime,baseReal,baseUnscaled;
 string dir;OCCommand pending;bool frameWasActive;int publishedFrames=-1;bool publishedTerminal;
 static readonly KeyCode[] Keys={KeyCode.W,KeyCode.A,KeyCode.S,KeyCode.D,KeyCode.UpArrow,KeyCode.DownArrow,KeyCode.LeftArrow,KeyCode.RightArrow,KeyCode.Space,KeyCode.LeftControl,KeyCode.LeftAlt,KeyCode.LeftShift,KeyCode.RightShift,KeyCode.E};
 public static bool RunNative(){return !Ready || Advancing;}
 // Unity 2017 reports unfocused on a WM-less private Xvfb although XTest keys
 // reach Unity Input. The isolated display is exclusively owned by this run.
 // This replaces only the window-focus gate; native dialog/input gates remain.
 public static bool Focused(){return Instance!=null || Application.isFocused;}
 public static float Delta(){return Arming?0:Ready?(Advancing?1f/60f:0):Time.deltaTime;}
 public static float FixedDelta(){return Ready?(Advancing?Time.fixedDeltaTime:0):Time.fixedDeltaTime;}
 public static float UnscaledDelta(){return Ready?(Advancing?1f/60f:0):Time.unscaledDeltaTime;}
 public static float VirtualTime(){return Ready?baseTime+Frames/60f:Time.time;}
 public static float VirtualReal(){return Ready?baseReal+Frames/60f:Time.realtimeSinceStartup;}
 public static float VirtualUnscaled(){return Ready?baseUnscaled+Frames/60f:Time.unscaledTime;}
 public static void SetScale(float scale){if(!Ready)Time.timeScale=scale;}
 public static void RoundActivation(bool active){
  if(Instance==null || !File.Exists(Path.Combine(Instance.dir,"setup.json")))return;
  if(active && !Ready){Arming=true;}
  else if(!active && Ready){Terminal=true;}
 }
 public static void FinishBootstrap(){
  if(Arming && !Ready){
   baseTime=Time.time;baseReal=Time.realtimeSinceStartup;baseUnscaled=Time.unscaledTime;
   Time.captureFramerate=60;
   Arming=false;Ready=true;Advancing=false;Time.timeScale=0;
  }
 }
 void Awake(){Instance=this;dir=Environment.GetEnvironmentVariable("GAMEBENCH_OVERCOOKED_DIR");StartCoroutine(Boundaries());}
 void Update(){
  frameWasActive=Ready && Advancing;
  if(!Ready || Advancing || Terminal || Error!=null)return;
  try{
   var path=Path.Combine(dir,"command.json");
   if(pending==null && File.Exists(path)){
    var c=JsonUtility.FromJson<OCCommand>(File.ReadAllText(path));
    if(c.id!=CommandId+1 || c.frames<1 || c.frames>300 || c.key_mask<0 || c.key_mask>=(1<<Keys.Length))throw new Exception("Invalid native simulation command");
    pending=c;File.Delete(path);
   }
  }catch(Exception ex){Error=ex.ToString();Time.timeScale=0;}
 }
 bool Matches(){for(int i=0;i<Keys.Length;i++)if(Input.GetKey(Keys[i])!=((pending.key_mask&(1<<i))!=0))return false;return true;}
 IEnumerator Boundaries(){
  while(true){yield return new WaitForEndOfFrame();
   if(!Ready)continue;
   if(frameWasActive){Frames++;Remaining--;frameWasActive=false;}
   if(Error!=null || Terminal){Remaining=0;Advancing=false;Time.timeScale=0;}
   else if(Remaining>0){Advancing=true;Time.timeScale=1;}
   else{
    Advancing=false;Time.timeScale=0;
    if(pending!=null && Matches()){
     CommandId=pending.id;Remaining=pending.frames;pending=null;
     Advancing=true;Time.timeScale=1;
    }
   }
   if(!Advancing && OCObserver.Instance!=null && (publishedFrames!=Frames || publishedTerminal!=Terminal || Error!=null)){
    OCObserver.Instance.Publish();publishedFrames=Frames;publishedTerminal=Terminal;
   }
  }
 }
}
