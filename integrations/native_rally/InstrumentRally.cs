using System;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
class InstrumentRally {
 static void Main(string[] args){
  var r=new DefaultAssemblyResolver();r.AddSearchDirectory(System.IO.Path.GetDirectoryName(args[0]));
  var a=AssemblyDefinition.ReadAssembly(args[0],new ReaderParameters{AssemblyResolver=r});var h=AssemblyDefinition.ReadAssembly(args[1]);
  var type=h.MainModule.Types.Single(t=>t.Name=="GamebenchRally");
  var install=a.MainModule.ImportReference(type.Methods.Single(m=>m.Name=="Install"));
  var input=a.MainModule.ImportReference(type.Methods.Single(m=>m.Name=="Input"));
  var update=a.MainModule.Types.Single(t=>t.Name=="GameEntryPoint").Methods.Single(x=>x.Name=="Update");
  update.Body.GetILProcessor().InsertBefore(update.Body.Instructions[0],Instruction.Create(OpCodes.Call,install));
  var axis=a.MainModule.Types.Single(t=>t.Name=="AxisCarController");
  foreach(var x in axis.Methods)Console.WriteLine(x.FullName);
  // GetInput is the original controller sampling boundary, prior to physics.
  var get=axis.Methods.Single(x=>x.Name=="GetInput");
  var readAxis=a.MainModule.ImportReference(type.Methods.Single(m=>m.Name=="ReadAxis"));int rawCalls=0;
  foreach(var ins in get.Body.Instructions){
   var target=ins.Operand as MethodReference;
   if(target!=null && target.FullName=="System.Single Rewired.Player::GetAxisRaw(System.String)"){
    ins.OpCode=OpCodes.Call;ins.Operand=readAxis;rawCalls++;
   }
  }
  if(rawCalls!=5)throw new Exception("Unexpected original raw input sampling sites");

  // Keep original input resets, including recovery, and expose a private
  // serial so the X11 transport can restore physically held keys while paused.
  var resetNotice=a.MainModule.ImportReference(h.MainModule.Types.Single(t=>t.Name=="GamebenchRallyClock").Methods.Single(m=>m.Name=="ObserveNativeInputReset"));
  int resetCalls=0;
  foreach(var method in a.MainModule.Types.Single(t=>t.Name=="PlayerManager").Methods.Where(m=>m.HasBody)){
   foreach(var ins in method.Body.Instructions.ToArray()){
    var target=ins.Operand as MethodReference;
    if(target!=null && target.FullName=="System.Void Input::ResetInputAxes()"){
     method.Body.GetILProcessor().InsertAfter(ins,Instruction.Create(OpCodes.Call,resetNotice));resetCalls++;
    }
   }
  }
  if(resetCalls!=5)throw new Exception("Unexpected native player input reset sites: "+resetCalls);

  foreach(var ret in get.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   ret.OpCode=OpCodes.Ldarg_0;var call=Instruction.Create(OpCodes.Call,input);get.Body.GetILProcessor().InsertAfter(ret,call);get.Body.GetILProcessor().InsertAfter(call,Instruction.Create(OpCodes.Ret));
  }

  // Let native wheel contact and settling finish before starting a task. Keep
  // its original 0.2-second wait on the setup simulation clock, not wall time.
  var dynamics=a.MainModule.Types.Single(t=>t.Name=="CarDynamics");
  var begin=a.MainModule.ImportReference(type.Methods.Single(m=>m.Name=="BeginStartupSettle"));
  var complete=a.MainModule.ImportReference(type.Methods.Single(m=>m.Name=="CompleteStartupSettle"));
  var startSettle=dynamics.Methods.Single(m=>m.Name=="SettleCarThenFreeze");
  startSettle.Body.GetILProcessor().InsertBefore(startSettle.Body.Instructions[0],Instruction.Create(OpCodes.Call,begin));
  var settle=dynamics.NestedTypes.Single(t=>t.Name.StartsWith("<WaitThenMakeKinematic>")).Methods.Single(m=>m.Name=="MoveNext");
  int settleWaits=0,settleCompletions=0;
  foreach(var ins in settle.Body.Instructions.ToArray()){
   var target=ins.Operand as MethodReference;if(target==null)continue;
   if(ins.OpCode==OpCodes.Newobj && target.DeclaringType.FullName=="UnityEngine.WaitForSecondsRealtime"){
    var scaled=new MethodReference(".ctor",a.MainModule.TypeSystem.Void,new TypeReference("UnityEngine","WaitForSeconds",a.MainModule,a.MainModule.AssemblyReferences.Single(reference=>reference.Name=="UnityEngine.CoreModule"))){HasThis=true};
    scaled.Parameters.Add(new ParameterDefinition(a.MainModule.TypeSystem.Single));ins.Operand=a.MainModule.ImportReference(scaled);settleWaits++;
   }
   if(target.FullName=="System.Void UnityEngine.Rigidbody::set_isKinematic(System.Boolean)"){
    settle.Body.GetILProcessor().InsertAfter(ins,Instruction.Create(OpCodes.Call,complete));settleCompletions++;
   }
  }
  if(settleWaits!=1 || settleCompletions!=1)throw new Exception("Unexpected native startup settling coroutine");
  var camera=a.MainModule.Types.Single(t=>t.Name=="CarCameras");
  var route=a.MainModule.Types.Single(t=>t.Name=="OutOfBoundsManager").Methods.Single(m=>m.Name=="FixedUpdate");
  var observeRoute=a.MainModule.ImportReference(type.Methods.Single(m=>m.Name=="ObserveRoute"));
  foreach(var ret in route.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   ret.OpCode=OpCodes.Ldarg_0;var call=Instruction.Create(OpCodes.Call,observeRoute);route.Body.GetILProcessor().InsertAfter(ret,call);route.Body.GetILProcessor().InsertAfter(call,Instruction.Create(OpCodes.Ret));
  }
  var mayUpdate=a.MainModule.ImportReference(type.Methods.Single(m=>m.Name=="CameraMayUpdate"));
  var cameraDelta=a.MainModule.ImportReference(type.Methods.Single(m=>m.Name=="CameraDeltaTime"));
  // WAITING_TO_BEGIN toggles player kinematic state every native Update,
  // even at timeScale=0. Do not run game-state updates during decision pauses.
  var eventUpdate=a.MainModule.Types.Single(t=>t.Name=="EventManager").Methods.Single(m=>m.Name=="Update" && m.Parameters.Count==0);
  var eventIL=eventUpdate.Body.GetILProcessor();var eventFirst=eventUpdate.Body.Instructions[0];
  eventIL.InsertBefore(eventFirst,Instruction.Create(OpCodes.Call,mayUpdate));
  eventIL.InsertBefore(eventFirst,Instruction.Create(OpCodes.Brtrue,eventFirst));
  eventIL.InsertBefore(eventFirst,Instruction.Create(OpCodes.Ret));


  // Unity can resume a yielded coroutine after the clock's Update has paused.
  // Suspend without advancing its state machine or re-waiting the old yield.
  var recoveryType=a.MainModule.Types.Single(t=>t.Name=="OutOfBoundsManager").NestedTypes.Single(t=>t.Name.StartsWith("<ResetCarOutOfBoundsAnimation>"));
  var recovery=recoveryType.Methods.Single(m=>m.Name=="MoveNext");
  var currentYield=recoveryType.Fields.Single(f=>f.Name=="<>2__current");
  var recoveryIL=recovery.Body.GetILProcessor();var recoveryFirst=recovery.Body.Instructions[0];
  recoveryIL.InsertBefore(recoveryFirst,Instruction.Create(OpCodes.Call,mayUpdate));
  recoveryIL.InsertBefore(recoveryFirst,Instruction.Create(OpCodes.Brtrue,recoveryFirst));
  recoveryIL.InsertBefore(recoveryFirst,Instruction.Create(OpCodes.Ldarg_0));
  recoveryIL.InsertBefore(recoveryFirst,Instruction.Create(OpCodes.Ldnull));
  recoveryIL.InsertBefore(recoveryFirst,Instruction.Create(OpCodes.Stfld,currentYield));
  recoveryIL.InsertBefore(recoveryFirst,Instruction.Create(OpCodes.Ldc_I4_1));
  recoveryIL.InsertBefore(recoveryFirst,Instruction.Create(OpCodes.Ret));
  // StartStage's screen transition runs before the benchmark handoff. Keep native
  // durations but remove real-time scheduling from this setup interval.
  var transition=a.MainModule.Types.Single(t=>t.Name=="PreStageScreen").NestedTypes.Single(t=>t.Name.StartsWith("<TransitionToRacing>" )).Methods.Single(m=>m.Name=="MoveNext");
  int transitionWaits=0;
  foreach(var ins in transition.Body.Instructions){
   var target=ins.Operand as MethodReference;
   if(ins.OpCode==OpCodes.Newobj && target!=null && target.DeclaringType.FullName=="UnityEngine.WaitForSecondsRealtime"){
    var scaled=new MethodReference(".ctor",a.MainModule.TypeSystem.Void,new TypeReference("UnityEngine","WaitForSeconds",a.MainModule,a.MainModule.AssemblyReferences.Single(reference=>reference.Name=="UnityEngine.CoreModule"))){HasThis=true};
    scaled.Parameters.Add(new ParameterDefinition(a.MainModule.TypeSystem.Single));ins.Operand=a.MainModule.ImportReference(scaled);transitionWaits++;
   }
  }
  if(transitionWaits!=2)throw new Exception("Unexpected native stage transition wait sites");
  // Overview's yielded frame and Countdown's expired waits can resume while paused.
  // Preserve original state machines, including native sleep and control handoff.
  foreach(var nested in a.MainModule.Types.Single(t=>t.Name=="CountdownTimer").NestedTypes.Where(t=>t.Name.StartsWith("<Overview>") || t.Name.StartsWith("<Countdown>"))){
   var move=nested.Methods.Single(m=>m.Name=="MoveNext");var current=nested.Fields.Single(f=>f.Name=="<>2__current");
   var il=move.Body.GetILProcessor();var first=move.Body.Instructions[0];
   il.InsertBefore(first,Instruction.Create(OpCodes.Call,mayUpdate));il.InsertBefore(first,Instruction.Create(OpCodes.Brtrue,first));
   il.InsertBefore(first,Instruction.Create(OpCodes.Ldarg_0));il.InsertBefore(first,Instruction.Create(OpCodes.Ldnull));il.InsertBefore(first,Instruction.Create(OpCodes.Stfld,current));
   il.InsertBefore(first,Instruction.Create(OpCodes.Ldc_I4_1));il.InsertBefore(first,Instruction.Create(OpCodes.Ret));
  }
  var screenFadeClock=a.MainModule.ImportReference(type.Methods.Single(m=>m.Name=="ScreenFadeClock"));int screenFadeCalls=0;
  foreach(var fade in a.MainModule.Types.Single(t=>t.Name=="HudManager").Methods.Where(m=>m.HasBody && m.Name.StartsWith("FadeScreen"))){
   foreach(var ins in fade.Body.Instructions){
    var target=ins.Operand as MethodReference;
    if(target!=null && target.FullName=="LTDescr LTDescr::setIgnoreTimeScale(System.Boolean)"){
     ins.OpCode=OpCodes.Call;ins.Operand=screenFadeClock;screenFadeCalls++;
    }
   }
  }
  if(screenFadeCalls!=22)throw new Exception("Unexpected native screen fade timing call sites: "+screenFadeCalls);
  foreach(var method in camera.Methods.Where(m=>m.HasBody)){
   foreach(var ins in method.Body.Instructions){
    var target=ins.Operand as MethodReference;
    if(target!=null && target.FullName=="System.Single UnityEngine.Time::get_unscaledDeltaTime()")ins.Operand=cameraDelta;
   }
   if(method.Name=="Update" || method.Name=="LateUpdate"){
    var il=method.Body.GetILProcessor();var first=method.Body.Instructions[0];
    il.InsertBefore(first,Instruction.Create(OpCodes.Call,mayUpdate));
    il.InsertBefore(first,Instruction.Create(OpCodes.Brtrue,first));
    il.InsertBefore(first,Instruction.Create(OpCodes.Ret));
   }
  }
  // Local benchmark episodes must never upload modified-clock scores to public leaderboards.
  var timer=a.MainModule.Types.Single(t=>t.Name=="StageTimerManager");
  foreach(var name in new[]{"UploadScoreToLeaderboard","UploadAbortedScoreToLeaderboard"}){
   var x=timer.Methods.Single(v=>v.Name==name);x.Body.Instructions.Clear();x.Body.ExceptionHandlers.Clear();x.Body.Variables.Clear();x.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
  }
  var scale=a.MainModule.ImportReference(type.Methods.Single(v=>v.Name=="SetTimeScale"));
  foreach(var t in a.MainModule.Types)foreach(var method in t.Methods.Where(v=>v.HasBody))foreach(var ins in method.Body.Instructions) {
   var target=ins.Operand as MethodReference;
   if(target!=null && target.FullName=="System.Void UnityEngine.Time::set_timeScale(System.Single)")ins.Operand=scale;
  }
  a.Write(args[2]);
 }
}
