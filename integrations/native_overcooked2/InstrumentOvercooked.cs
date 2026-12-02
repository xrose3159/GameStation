using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
class InstrumentOvercooked {
 static System.Collections.Generic.IEnumerable<TypeDefinition> AllTypes(TypeDefinition t){yield return t;foreach(var n in t.NestedTypes)foreach(var x in AllTypes(n))yield return x;}
 static void Main(string[] args) {
  var resolver=new DefaultAssemblyResolver();resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(args[0]));resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(args[1]));
  var rp=new ReaderParameters{AssemblyResolver=resolver};var original=AssemblyDefinition.ReadAssembly(args[0],rp);var hook=AssemblyDefinition.ReadAssembly(args[1],rp);
  var module=original.MainModule;var install=module.ImportReference(hook.MainModule.GetType("GamebenchOvercooked").Methods.Single(m=>m.Name=="Install"));
  foreach(var name in new[]{"GamepadEngagementManager","T17FrontendFlow"}){
   var method=module.GetType(name).Methods.Single(m=>m.Name=="Awake");method.Body.GetILProcessor().InsertBefore(method.Body.Instructions[0],Instruction.Create(OpCodes.Call,install));
  }
  var clock=hook.MainModule.GetType("OCClock");
  Func<string,MethodReference> hookMethod=n=>module.ImportReference(clock.Methods.Single(m=>m.Name==n));
  var gate=hookMethod("RunNative");int gated=0,clocks=0;
  var times=new System.Collections.Generic.Dictionary<string,string>{{"get_deltaTime","Delta"},{"get_fixedDeltaTime","FixedDelta"},{"get_unscaledDeltaTime","UnscaledDelta"},{"get_time","VirtualTime"},{"get_unscaledTime","VirtualUnscaled"},{"get_realtimeSinceStartup","VirtualReal"},{"set_timeScale","SetScale"}};
  foreach(var t in module.Types.SelectMany(AllTypes))foreach(var m in t.Methods.Where(m=>m.HasBody)){
   foreach(var ins in m.Body.Instructions){var called=ins.Operand as MethodReference;
    if(called!=null && called.DeclaringType.FullName=="UnityEngine.Time" && times.ContainsKey(called.Name)){ins.Operand=hookMethod(times[called.Name]);clocks++;}
    if(called!=null && called.DeclaringType.FullName=="UnityEngine.Application" && called.Name=="get_isFocused")ins.Operand=hookMethod("Focused");
   }
   bool iterator=m.Name=="MoveNext" && m.ReturnType.FullName=="System.Boolean" && m.Parameters.Count==0;
   bool update=new[]{"Update","FixedUpdate","LateUpdate","OnUpdateInRound"}.Contains(m.Name) && m.ReturnType.FullName=="System.Void" && m.Parameters.Count==0;
   if(iterator || update){var il=m.Body.GetILProcessor();var first=m.Body.Instructions[0];
    il.InsertBefore(first,Instruction.Create(OpCodes.Call,gate));il.InsertBefore(first,Instruction.Create(OpCodes.Brtrue,first));
    if(iterator)il.InsertBefore(first,Instruction.Create(OpCodes.Ldc_I4_1));
    il.InsertBefore(first,Instruction.Create(OpCodes.Ret));gated++;
   }
  }
  var activation=module.GetType("ServerFlowControllerBase").NestedTypes.Single(t=>t.Name.StartsWith("<RunRound>")).Methods.Single(m=>m.Name=="MoveNext");
  foreach(var call in activation.Body.Instructions.Where(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name=="SetRoundBehaviourActivation").ToArray()){
   bool active=call.Previous.OpCode==OpCodes.Ldc_I4_1;
   var il=activation.Body.GetILProcessor();var flag=Instruction.Create(active?OpCodes.Ldc_I4_1:OpCodes.Ldc_I4_0);
   il.InsertAfter(call,flag);il.InsertAfter(flag,Instruction.Create(OpCodes.Call,hookMethod("RoundActivation")));
  }
  foreach(var call in activation.Body.Instructions.Where(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).Name=="OnUpdateInRound").ToArray())activation.Body.GetILProcessor().InsertAfter(call,Instruction.Create(OpCodes.Call,hookMethod("FinishBootstrap")));
  Console.WriteLine("Native pause gates: "+gated+"; virtual clock reads: "+clocks);
  original.Write(args[2]);
 }
}
