using System; using System.Linq; using Mono.Cecil; using Mono.Cecil.Cil;
class InstrumentOsu {
 static void Main(string[] args) {
  var resolver=new DefaultAssemblyResolver();resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(args[0]));
  var a=AssemblyDefinition.ReadAssembly(args[0],new ReaderParameters{AssemblyResolver=resolver});
  var hook=AssemblyDefinition.ReadAssembly(args[1]);
  var call=a.MainModule.ImportReference(hook.MainModule.Types.Single(t=>t.Name=="GamebenchObserver").Methods.Single(m=>m.Name=="Observe"));
  string[,] targets={{"osu.Game.Rulesets.Scoring.ScoreProcessor","ApplyResultInternal","judgement"},{"osu.Game.Screens.Play.Player","PerformFail","failed"},{"osu.Game.Screens.Play.Player","progressToResults","results"},{"osu.Game.Screens.Play.Player","LoadComplete","player_ready"}};
  for(int i=0;i<targets.GetLength(0);i++) {
   var m=a.MainModule.Types.Single(t=>t.FullName==targets[i,0]).Methods.Single(x=>x.Name==targets[i,1]);
   if(!m.HasBody || m.IsStatic || m.ReturnType.FullName!="System.Void")throw new Exception("Hook contract changed");
   var resultCall=a.MainModule.ImportReference(hook.MainModule.Types.Single(t=>t.Name=="GamebenchObserver").Methods.Single(x=>x.Name=="ObserveResult"));
   var il=m.Body.GetILProcessor();
   foreach(var ret in m.Body.Instructions.Where(x=>x.OpCode==OpCodes.Ret).ToArray()){
    // Keep the original branch target, so early returns also report.
    ret.OpCode=OpCodes.Ldarg_0;var label=targets[i,2]=="judgement"?il.Create(OpCodes.Ldarg_1):il.Create(OpCodes.Ldstr,targets[i,2]);il.InsertAfter(ret,label);
    var invoke=il.Create(OpCodes.Call,targets[i,2]=="judgement"?resultCall:call);il.InsertAfter(label,invoke);il.InsertAfter(invoke,il.Create(OpCodes.Ret));
   }
   // Widen branches after insertion; never alter original game values.
   foreach(var ins in m.Body.Instructions) switch(ins.OpCode.Code) {
    case Code.Br_S:ins.OpCode=OpCodes.Br;break;case Code.Brfalse_S:ins.OpCode=OpCodes.Brfalse;break;
    case Code.Brtrue_S:ins.OpCode=OpCodes.Brtrue;break;case Code.Leave_S:ins.OpCode=OpCodes.Leave;break;
   }
   Console.WriteLine(m.FullName);
  }
  // Bind the manual clock to the original declared entry at native start.
  var start=a.MainModule.Types.Single(t=>t.FullName=="osu.Game.Screens.Play.GameplayClockContainer").Methods.Single(m=>m.Name=="StartGameplayClock");
  var capture=a.MainModule.ImportReference(hook.MainModule.Types.Single(t=>t.Name=="GamebenchOsuClock").Methods.Single(m=>m.Name=="NativeStart"));
  if(!start.HasBody || start.IsStatic || start.ReturnType.FullName!="System.Void")throw new Exception("Native start contract changed");
  var startIl=start.Body.GetILProcessor();
  foreach(var ret in start.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   ret.OpCode=OpCodes.Ldarg_0;var invoke=startIl.Create(OpCodes.Call,capture);startIl.InsertAfter(ret,invoke);startIl.InsertAfter(invoke,startIl.Create(OpCodes.Ret));
  }
  a.Write(args[2]);
  var framework=AssemblyDefinition.ReadAssembly(args[3],new ReaderParameters{AssemblyResolver=resolver});
  var clock=hook.MainModule.Types.Single(t=>t.Name=="GamebenchOsuClock");
  var host=framework.MainModule.Types.Single(t=>t.FullName=="osu.Framework.Platform.GameHost");
  foreach(string name in new[]{"UpdateFrame","DrawFrame"}){
   var m=host.Methods.Single(x=>x.Name==name);var il=m.Body.GetILProcessor();
   var callClock=framework.MainModule.ImportReference(clock.Methods.Single(x=>x.Name==(name=="UpdateFrame"?"BeforeUpdate":"AfterDraw")));
   if(name=="UpdateFrame"){
    var first=m.Body.Instructions[0];il.InsertBefore(first,il.Create(OpCodes.Ldarg_0));il.InsertBefore(first,il.Create(OpCodes.Call,callClock));
   }else{
    // Only the normal rendered return, never an early return with no frame.
    var last=m.Body.Instructions.Last(x=>x.OpCode==OpCodes.Ret);last.OpCode=OpCodes.Ldarg_0;
    var invoke=il.Create(OpCodes.Call,callClock);il.InsertAfter(last,invoke);il.InsertAfter(invoke,il.Create(OpCodes.Ret));
   }
   foreach(var ins in m.Body.Instructions)if(ins.OpCode.OperandType==OperandType.ShortInlineBrTarget){
    var field=typeof(OpCodes).GetFields().Single(f=>f.FieldType==typeof(OpCode) && ((OpCode)f.GetValue(null)).Name==ins.OpCode.Name.Replace(".s",""));ins.OpCode=(OpCode)field.GetValue(null);
   }
  }
  framework.Write(args[4]);

 }
}
