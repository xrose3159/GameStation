// Read-only arrival and completion evidence for the versioned cave exploration task.
using System;
using System.Collections.Generic;
using Terraria;
using Terraria.ID;
using Microsoft.Xna.Framework;

public static partial class GamebenchTerraria {
 static bool CaveV2D {get{return Kind=="cave_exploration";}}
 static bool CaveD {get{return Kind=="traversal"||CaveV2D;}}
 static readonly string CaveSignTextD="Gamebench cave destination";
 static Sign caveSignD;
 static int caveSignIdD=-1;

 static void ValidateCaveD(){
  int id=Sign.ReadSign(targetX,targetY,false);
  if(id<0 || Main.sign[id]==null || Main.sign[id].x!=targetX || Main.sign[id].y!=targetY-1)
   throw new Exception("Cave goal sign does not match the registered tile anchor");
  caveSignIdD=id;caveSignD=Main.sign[id];
  if(!CaveSignValidD())throw new Exception("Cave goal sign is absent or changed at entry");
  if(Vector2.Distance(Main.LocalPlayer.Center/16,new Vector2(targetX,targetY))<=6)
   throw new Exception("Cave player starts inside the goal region");
 }

 static bool CaveSignValidD(){
  if(caveSignD==null || caveSignIdD<0 || !Object.ReferenceEquals(Main.sign[caveSignIdD],caveSignD)
    || caveSignD.x!=targetX || caveSignD.y!=targetY-1 || caveSignD.text!=CaveSignTextD)return false;
  for(int x=targetX;x<=targetX+1;x++)for(int y=targetY-1;y<=targetY;y++)
   if(!ActiveTile(x,y,TileID.Signs))return false;
  return true;
 }

 static object CaveFactsD(){
  if(!CaveV2D)return null;
  return new {schema="terraria-cave-goal-v2",sign_x=targetX,sign_y=targetY-1,
   sign_id=caveSignIdD,text=CaveSignTextD,valid_now=CaveSignValidD(),arrival=CaveArrivalD()};
 }

 static bool CaveBlockedD(float x,float y,int width,int height){
  int x0=(int)Math.Floor(x/16),y0=(int)Math.Floor(y/16);
  int x1=(int)Math.Ceiling((x+width)/16),y1=(int)Math.Ceiling((y+height)/16);
  if(x0<0||y0<0||x1>Main.maxTilesX||y1>Main.maxTilesY)return true;
  for(int a=x0;a<x1;a++)for(int b=y0;b<y1;b++){
   var t=Main.tile[a,b];
   if(t!=null && t.active() && !t.inActive() && Main.tileSolid[t.type] && !Main.tileSolidTop[t.type]
     && CaveReachability.TileHit(x,y,width,height,a*16,b*16,t.halfBrick(),t.slope()))return true;
  }
  return false;
 }

 static object CaveArrivalD(){
  var p=Main.LocalPlayer;
  var r=CaveReachability.Find(p.Center.X,p.Center.Y,p.width,p.height,targetX*16,targetY*16,96,
    CaveBlockedD);
  var tiles=new List<object>();
  // Private local shape snapshot makes every witness independently auditable.
  for(int x=targetX-8;x<=targetX+8;x++)for(int y=targetY-9;y<=targetY+9;y++){
   var t=Main.tile[x,y];
   if(t!=null && t.active() && !t.inActive() && Main.tileSolid[t.type] && !Main.tileSolidTop[t.type])
    tiles.Add(new {x=x,y=y,half=t.halfBrick(),slope=t.slope()});
  }
  return new {schema="cave-body-connectivity-4px-shapes-v1",connected_now=r.connected,solid_tiles=tiles,
    position_pixels=new[]{p.Center.X,p.Center.Y},body_pixels=new[]{p.width,p.height},
    visited=r.visited,path_pixels=r.path};
 }

 static void CaveSignOpenedD(Player p,int id){
  // OpenSign may return without opening. Record only the native UI's result.
  if(p.sign!=id)return;
  var s=Main.sign[id];
  DE("cave_sign_opened",new {x=s.x,y=s.y,sign_id=id,text=s.text,
   target_identity=id==caveSignIdD && CaveSignValidD(),alive=!p.dead && p.statLife>0,
   position_tiles=new[]{p.Center.X/16,p.Center.Y/16}});
 }
}
