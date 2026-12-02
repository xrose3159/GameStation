using System;using System.IO;using System.Reflection;using System.Threading;using System.Globalization;
// Only replaces timing sources. Notes, input handling, hit windows and scoring remain native.
public static class GamebenchOsuClock {
 static object player,gameClock,rootClock;
 static string dir;static bool active,terminal,nativeStarted;static int id,remaining,ticks,entryFrames;
 static double gameStart,rootStart;
 const BindingFlags Flags=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.DeclaredOnly;
 public static object Read(object o,string name){if(o==null)return null;for(Type t=o.GetType();t!=null;t=t.BaseType){var f=t.GetField(name,Flags);if(f!=null)return f.GetValue(o);var p=t.GetProperty(name,Flags);if(p!=null)return p.GetValue(o,null);}return null;}
 static void Write(object o,string name,object value){for(Type t=o.GetType();t!=null;t=t.BaseType){var f=t.GetField(name,Flags);if(f!=null){f.SetValue(o,value);return;}var p=t.GetProperty(name,Flags);if(p!=null){p.SetValue(o,value,null);return;}}throw new Exception("Missing clock member "+name);}
 static object Manual(double start){var t=Type.GetType("osu.Framework.Timing.ManualFramedClock, osu.Framework",true);var o=Activator.CreateInstance(t);Write(o,"CurrentTime",start);Write(o,"ElapsedFrameTime",0.0);Write(o,"Rate",1.0);Write(o,"IsRunning",true);Write(o,"FramesPerSecond",240.0);return o;}
 public static void Player(object p,string kind){if(kind=="player_ready")player=p;if(kind=="failed"||kind=="results")terminal=true;}
 public static void NativeStart(object container){
  if(nativeStarted)return;
  if(dir==null)dir=Environment.GetEnvironmentVariable("GAMEBENCH_OSU_CLOCK");
  if(dir==null||!File.Exists(Path.Combine(dir,"arm")))return;
  var nativeClock=Read(container,"GameplayClock");
  // Use the original declared entry, not the audio-thread clock sampled after Start.
  gameStart=Convert.ToDouble(Read(container,"StartTime"));
  if(double.IsNaN(gameStart)||double.IsInfinity(gameStart))throw new Exception("Invalid native StartTime");
  var track=Read(container,"track");if(track!=null)track.GetType().GetMethod("StopAsync").Invoke(track,null);
  gameClock=Manual(gameStart);Write(nativeClock,"finalClockSource",gameClock);nativeStarted=true;
 }
 public static void BeforeUpdate(object host){
  if(!active){
   if(rootClock!=null){Write(rootClock,"CurrentTime",rootStart+entryFrames*1000.0/240);Write(rootClock,"ElapsedFrameTime",1000.0/240);}
   return;
  }Write(gameClock,"CurrentTime",gameStart+(ticks+1)*1000.0/240);Write(gameClock,"ElapsedFrameTime",1000.0/240);Write(rootClock,"CurrentTime",rootStart+(ticks+1)*1000.0/240);Write(rootClock,"ElapsedFrameTime",1000.0/240);}
 static void Publish(){
  GamebenchObserver.Flush();
  string s="{\"paused\":true,\"command_id\":"+id+",\"ticks_elapsed\":"+ticks+",\"remaining_frames\":0,\"elapsed_game_seconds\":"+(ticks/240.0).ToString("R",CultureInfo.InvariantCulture)+",\"chart_start_ms\":"+gameStart.ToString("R",CultureInfo.InvariantCulture)+",\"chart_time_ms\":"+Convert.ToDouble(Read(gameClock,"CurrentTime")).ToString("R",CultureInfo.InvariantCulture)+",\"terminal\":"+(terminal?"true":"false")+"}";
  string path=Path.Combine(dir,"clock.json"),tmp=path+".tmp";File.WriteAllText(tmp,s);Rename(tmp,path);
 }
 [System.Runtime.InteropServices.DllImport("libc",EntryPoint="rename")]static extern int Rename(string from,string to);
 public static void AfterDraw(object host){
  try {
   if(dir==null)dir=Environment.GetEnvironmentVariable("GAMEBENCH_OSU_CLOCK");if(dir==null)return;
   if(!active){
    if(player==null||!File.Exists(Path.Combine(dir,"enable")))return;
    
    if(!nativeStarted)return;
    // The native gameplay source has been frozen at the original start call.
    if(rootClock==null){
     var root=Read(host,"Root");rootStart=Convert.ToDouble(Read(Read(root,"Clock"),"CurrentTime"));
     rootClock=Manual(rootStart);Write(root,"Clock",rootClock);
    }
    // Complete the original entry fade using a fixed 240 UI frames. The chart
    // remains at its declared start, with no note or score updates injected.
    if(entryFrames<240){entryFrames++;return;}
    active=true;
   }else {ticks++;remaining--;}
   if(terminal)remaining=0;
   if(remaining>0)return;
   Publish();
   while(true){
    string path=Path.Combine(dir,"command.txt");
    if(File.Exists(path)){
     string[] a=File.ReadAllText(path).Trim().Split(',');int next=int.Parse(a[0]),frames=int.Parse(a[1]);
     if(next>id && frames>=0 && frames<=1200){id=next;remaining=terminal?0:frames;if(remaining>0)return;Publish();}
    }
    Thread.Sleep(2);
   }
  }catch(Exception e){Console.Error.WriteLine("GAMEBENCH CLOCK FATAL "+e);Environment.Exit(72);}
 }
}
