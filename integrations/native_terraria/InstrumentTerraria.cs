using System;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
class InstrumentTerraria {
 static void Main(string[] a){
  var r=new DefaultAssemblyResolver();r.AddSearchDirectory(System.IO.Path.GetDirectoryName(a[0]));
  var asm=AssemblyDefinition.ReadAssembly(a[0],new ReaderParameters{AssemblyResolver=r});
  var hook=AssemblyDefinition.ReadAssembly(a[1]).MainModule.Types.Single(t=>t.Name=="GamebenchTerraria");
  Func<string,MethodReference> h=n=>asm.MainModule.ImportReference(hook.Methods.Single(m=>m.Name==n));
  var main=asm.MainModule.Types.Single(t=>t.Name=="Main");
  var update=main.Methods.Single(m=>m.Name=="DoUpdate");var il=update.Body.GetILProcessor();var first=update.Body.Instructions[0];
  il.InsertBefore(first,Instruction.Create(OpCodes.Call,h("BeforeUpdate")));
  il.InsertBefore(first,Instruction.Create(OpCodes.Brtrue,first));il.InsertBefore(first,Instruction.Create(OpCodes.Ret));
  foreach(var ret in update.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).Skip(1).ToArray()){
   ret.OpCode=OpCodes.Call;ret.Operand=h("AfterUpdate");il.InsertAfter(ret,Instruction.Create(OpCodes.Ret));
  }
  var draw=main.Methods.Single(m=>m.Name=="Draw");
  var drawIL=draw.Body.GetILProcessor();var drawFirst=draw.Body.Instructions[0];
  drawIL.InsertBefore(drawFirst,Instruction.Create(OpCodes.Call,h("BeforeDraw")));
  drawIL.InsertBefore(drawFirst,Instruction.Create(OpCodes.Brtrue,drawFirst));
  drawIL.InsertBefore(drawFirst,Instruction.Create(OpCodes.Ret));
  foreach(var ret in draw.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).Skip(1).ToArray()){
   ret.OpCode=OpCodes.Call;ret.Operand=h("AfterDraw");draw.Body.GetILProcessor().InsertAfter(ret,Instruction.Create(OpCodes.Ret));
  }
  var player=asm.MainModule.Types.Single(t=>t.Name=="Player").Methods.Single(m=>m.Name=="Update");
  var copy=player.Body.Instructions.Single(i=>i.Operand is MethodReference && ((MethodReference)i.Operand).FullName.Contains("TriggersSet::CopyInto("));
  var load=Instruction.Create(OpCodes.Ldarg_0);player.Body.GetILProcessor().InsertAfter(copy,load);player.Body.GetILProcessor().InsertAfter(load,Instruction.Create(OpCodes.Call,h("Input")));
  var dead=asm.MainModule.Types.Single(t=>t.Name=="NPC").Methods.Single(m=>m.Name=="checkDead");
  foreach(var ret in dead.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   ret.OpCode=OpCodes.Ldarg_0;var call=Instruction.Create(OpCodes.Call,h("Killed"));dead.Body.GetILProcessor().InsertAfter(ret,call);dead.Body.GetILProcessor().InsertAfter(call,Instruction.Create(OpCodes.Ret));
  }
  var npcType=asm.MainModule.Types.Single(t=>t.Name=="NPC");
  var spawn=npcType.Methods.Single(m=>m.Name=="NewNPC");
  foreach(var ret in spawn.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   ret.OpCode=OpCodes.Ldarg_0;var call=Instruction.Create(OpCodes.Call,h("Spawned"));spawn.Body.GetILProcessor().InsertAfter(ret,call);spawn.Body.GetILProcessor().InsertAfter(call,Instruction.Create(OpCodes.Ret));
  }
  var transform=npcType.Methods.Single(m=>m.Name=="Transform");var transformIL=transform.Body.GetILProcessor();var tf=transform.Body.Instructions[0];
  transformIL.InsertBefore(tf,Instruction.Create(OpCodes.Ldarg_0));transformIL.InsertBefore(tf,Instruction.Create(OpCodes.Call,h("BeforeTransform")));
  foreach(var ret in transform.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   ret.OpCode=OpCodes.Ldarg_0;var call=Instruction.Create(OpCodes.Call,h("AfterTransform"));transformIL.InsertAfter(ret,call);transformIL.InsertAfter(call,Instruction.Create(OpCodes.Ret));
  }
  var modified=new System.Collections.Generic.List<MethodDefinition>{update,draw,player,dead,spawn,transform};
  Func<string,string,MethodDefinition> find=(type,name)=>asm.MainModule.Types.Single(t=>t.FullName==type).Methods.Single(m=>m.Name==name);
  Action<MethodDefinition,string,int[],bool> observe=(method,name,args,before)=>{
   var body=method.Body;var proc=body.GetILProcessor();
   if(before){var entry=body.Instructions[0];foreach(int i in args)proc.InsertBefore(entry,(i==0&&method.HasThis?Instruction.Create(OpCodes.Ldarg_0):Instruction.Create(OpCodes.Ldarg,method.Parameters[i-(method.HasThis?1:0)])));proc.InsertBefore(entry,Instruction.Create(OpCodes.Call,h(name)));}
   else foreach(var ret in body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
    // Keep the original return value on the evaluation stack. Value observers
    // return the exact same value; void observers do not touch existing values.
    ret.OpCode=OpCodes.Nop;ret.Operand=null;var cur=ret;
    foreach(int i in args){var next=(i==0&&method.HasThis?Instruction.Create(OpCodes.Ldarg_0):Instruction.Create(OpCodes.Ldarg,method.Parameters[i-(method.HasThis?1:0)]));proc.InsertAfter(cur,next);cur=next;}
    var call=Instruction.Create(OpCodes.Call,h(name));proc.InsertAfter(cur,call);proc.InsertAfter(call,Instruction.Create(OpCodes.Ret));
   }
   modified.Add(method);
  };
  observe(find("Terraria.WorldGen","PlaceTile"),"DiversePlaced",new[]{0,1,2},false);
  observe(find("Terraria.TileObject","Place"),"DiverseObjectPlaced",new[]{0},false);
  observe(find("Terraria.Player","OpenSign"),"DiverseSign",new[]{0,1},false);
  observe(find("Terraria.WorldGen","KillTile"),"DiverseTileKilled",new[]{0,1},false);
  observe(find("Terraria.GameContent.CraftingEffects","OnCraftItemGranted"),"DiverseCraft",new[]{0,1,2},false);
  observe(find("Terraria.Player","ItemCheck_UseLifeCrystal"),"DiverseCrystalBefore",new[]{0,1},true);
  observe(find("Terraria.Player","ItemCheck_UseLifeCrystal"),"DiverseCrystal",new[]{0,1},false);
  observe(find("Terraria.Player","AddBuff"),"DiverseBuff",new[]{0,1,2},false);
  observe(find("Terraria.Player","PickupItem"),"DiversePickupBefore",new[]{0},true);
  observe(find("Terraria.Player","PickupItem"),"DiversePickupAfter",new[]{0},false);
  observe(find("Terraria.Projectile","AI_061_FishingBobber_GiveItemToPlayer"),"DiverseFish",new[]{0,1,2},false);
  observe(find("Terraria.Projectile","TryBuildFishingContext"),"DiverseWater",new[]{0,1},false);
  observe(find("Terraria.Main","NPCChatText_DoAnglerQuest"),"DiverseQuest",new int[0],false);
  observe(find("Terraria.UI.ItemSlot","HandleShopSlot"),"DiverseShopBefore",new[]{0,1},true);
  observe(find("Terraria.Player","BuyItem"),"DiversePaid",new int[0],false);
  observe(find("Terraria.UI.ItemSlot","HandleShopSlot"),"DiverseShopAfter",new int[0],false);
  observe(find("Terraria.Player","Teleport"),"DiverseTeleportBefore",new[]{0,2},true);
  observe(find("Terraria.Player","Teleport"),"DiverseTeleportAfter",new[]{0},false);
  observe(find("Terraria.Wiring","HitSwitch"),"DiverseSwitchBefore",new[]{0,1},true);
  observe(find("Terraria.Wiring","HitSwitch"),"DiverseSwitchAfter",new int[0],false);
  foreach(var name in new[]{"PlaceWire","PlaceWire2","PlaceWire3","PlaceWire4","KillWire","KillWire2","KillWire3","KillWire4"})observe(find("Terraria.WorldGen",name),"DiverseWireChanged",new int[0],false);
  // Added hooks can move targets beyond signed-byte branch range.
  foreach(var method in modified.Distinct())foreach(var ins in method.Body.Instructions)
   if(ins.OpCode.OperandType==OperandType.ShortInlineBrTarget){
    var field=typeof(OpCodes).GetFields().Single(f=>f.FieldType==typeof(OpCode) && ((OpCode)f.GetValue(null)).Name==ins.OpCode.Name.Replace(".s",""));
    ins.OpCode=(OpCode)field.GetValue(null);
   }
  asm.Write(a[2]);
 }
}
