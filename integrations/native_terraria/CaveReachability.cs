// Conservative local configuration-space connectivity, not a physics planner.
// Every edge sweeps the full player rectangle; only read-only collision queries.
using System;
using System.Collections.Generic;

public static class CaveReachability {
 // Rectangle/triangle intersection uses the native tile slope encodings:
 // 1 solid y>=x; 2 y>=16-x; 3 y<=16-x; 4 y<=x (tile-local pixels).
 // Strict inequalities allow touching a supporting face without penetration.
 public static bool TileHit(float x,float y,int w,int h,int tx,int ty,bool half,int slope){
  float l=Math.Max(0,x-tx),r=Math.Min(16,x+w-tx);
  float top=Math.Max(half?8:0,y-ty),bottom=Math.Min(16,y+h-ty);
  if(l>=r || top>=bottom)return false;
  if(half || slope==0)return true;
  if(slope==1)return bottom>l;
  if(slope==2)return bottom>16-r;
  if(slope==3)return top<16-l;
  if(slope==4)return top<r;
  throw new ArgumentException("Unknown native tile slope");
 }
 public const int Step=4;
 public sealed class Result {
  public bool connected;
  public int visited;
  public List<float[]> path=new List<float[]>();
 }
 public static Result Find(float cx,float cy,int width,int height,int tx,int ty,int radius,
                           Func<float,float,int,int,bool> blocked){
  var result=new Result();
  if(width<=0 || height<=0 || radius<=0)throw new ArgumentException("Invalid cave body/radius");
  float left=cx-width/2f,top=cy-height/2f;
  Func<float,float,bool> inside=(x,y)=>(x-tx)*(x-tx)+(y-ty)*(y-ty)<=radius*radius;
  if(!inside(cx,cy)||blocked(left,top,width,height))return result;
  var queue=new Queue<Tuple<int,int>>();
  var parent=new Dictionary<Tuple<int,int>,Tuple<int,int>>();
  var start=Tuple.Create(0,0);queue.Enqueue(start);parent[start]=null;
  int[] dx={Step,-Step,0,0},dy={0,0,Step,-Step};
  while(queue.Count>0){
   var point=queue.Dequeue();float x=left+point.Item1,y=top+point.Item2;result.visited++;
   // Strict overlap of the collision-free body with the original sign footprint.
   // A nearby body across a solid wall is never itself a docking seed.
   if(x<tx+32 && x+width>tx && y<ty+16 && y+height>ty-16){
    result.connected=true;
    for(var p=point;p!=null;p=parent[p])result.path.Add(new[]{cx+p.Item1,cy+p.Item2});
    result.path.Reverse();return result;
   }
   for(int i=0;i<4;i++){
    var next=Tuple.Create(point.Item1+dx[i],point.Item2+dy[i]);
    if(parent.ContainsKey(next)||!inside(cx+next.Item1,cy+next.Item2))continue;
    // The union of two axis-aligned endpoint bodies is the entire swept body.
    if(blocked(x+Math.Min(0,dx[i]),y+Math.Min(0,dy[i]),width+Math.Abs(dx[i]),height+Math.Abs(dy[i])))continue;
    parent[next]=point;queue.Enqueue(next);
   }
  }
  return result;
 }
}
