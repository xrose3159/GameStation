"""Execute the production C# search against adversarial full-body geometry."""
import os
from pathlib import Path
import subprocess
import pytest


def test_compiled_body_connectivity(tmp_path):
    root=Path(os.environ.get('GAMEBENCH_MONO_ROOT','/root/.cache/gamebench-harness/mono/root'))
    mono=root/'usr/bin/mono';lib=root/'usr/lib/mono/4.5'
    if not mono.exists():pytest.skip('Mono required for production C# geometry tests')
    source=Path(__file__).resolve().parents[1]/'integrations/native_terraria/CaveReachability.cs'
    test=tmp_path/'GeometryTests.cs'
    test.write_text(r'''
using System;
class GeometryTests {
 static bool Hit(float x,float y,int w,int h,float a,float b,float c,float d){return x<c&&x+w>a&&y<d&&y+h>b;}
 static void Check(bool ok,string name){if(!ok)throw new Exception(name);Console.WriteLine(name);}
 static void Main(){
  // Both sides of all four native slopes, flat faces, half-bricks, and contact.
  Check(!CaveReachability.TileHit(10,1,2,2,0,0,false,1),"slope1 air");
  Check(CaveReachability.TileHit(1,10,2,2,0,0,false,1),"slope1 solid");
  Check(!CaveReachability.TileHit(1,1,2,2,0,0,false,2),"slope2 air");
  Check(CaveReachability.TileHit(10,10,2,2,0,0,false,2),"slope2 solid");
  Check(!CaveReachability.TileHit(10,10,2,2,0,0,false,3),"slope3 air");
  Check(CaveReachability.TileHit(1,1,2,2,0,0,false,3),"slope3 solid");
  Check(!CaveReachability.TileHit(1,10,2,2,0,0,false,4),"slope4 air");
  Check(CaveReachability.TileHit(10,1,2,2,0,0,false,4),"slope4 solid");
  Check(!CaveReachability.TileHit(0,-34,20,42,0,0,true,0),"half-brick supporting contact");
  Check(CaveReachability.TileHit(0,-33,20,42,0,0,true,0),"half-brick penetration");
  Check(!CaveReachability.TileHit(0,-42,20,42,0,0,false,0),"full-tile supporting contact");
  Check(CaveReachability.TileHit(0,-41,20,42,0,0,false,0),"full-tile penetration");
  Func<float,float,int,int,bool> clear=(x,y,w,h)=>false;
  Check(CaveReachability.Find(64,0,20,42,0,0,96,clear).connected,"open camp");
  Check(CaveReachability.Find(96,0,20,42,0,0,96,clear).connected,"inclusive radius");
  Check(!CaveReachability.Find(96.01f,0,20,42,0,0,96,clear).connected,"outside radius");
  Func<float,float,int,int,bool> wall=(x,y,w,h)=>Hit(x,y,w,h,40,-200,56,200);
  Check(!CaveReachability.Find(70,0,20,42,0,0,96,wall).connected,"near but separated by wall");
  Check(!CaveReachability.Find(48,0,20,42,0,0,96,wall).connected,"body embedded in wall");
  Func<float,float,int,int,bool> thin=(x,y,w,h)=>Hit(x,y,w,h,40,-200,41,200);
  Check(!CaveReachability.Find(70,0,20,42,0,0,96,thin).connected,"one-pixel wall cannot be skipped");
  Func<float,float,int,int,bool> slit=(x,y,w,h)=>Hit(x,y,w,h,40,-200,56,-15)||Hit(x,y,w,h,40,15,56,200);
  Check(!CaveReachability.Find(70,0,20,42,0,0,96,slit).connected,"30-pixel slit smaller than player height");
  Func<float,float,int,int,bool> door=(x,y,w,h)=>Hit(x,y,w,h,40,-200,56,-24)||Hit(x,y,w,h,40,24,56,200);
  Check(CaveReachability.Find(70,0,20,42,0,0,96,door).connected,"body-sized doorway");
  Func<float,float,int,int,bool> shortWall=(x,y,w,h)=>Hit(x,y,w,h,40,-20,56,20);
  Check(CaveReachability.Find(70,0,20,42,0,0,96,shortWall).connected,"local path around obstacle");
  // Platform-like passable objects are supplied as non-solid by the native API.
  Check(CaveReachability.Find(20,0,20,42,0,0,96,clear).connected,"overlapping non-solid sign");
  Func<float,float,int,int,bool> blockedGoal=(x,y,w,h)=>Hit(x,y,w,h,-10,-40,42,40);
  Check(!CaveReachability.Find(70,0,20,42,0,0,96,blockedGoal).connected,"blocked docking footprint");
  // An obstacle whose only bypass is outside the registered local disk fails.
  Func<float,float,int,int,bool> longWall=(x,y,w,h)=>Hit(x,y,w,h,40,-100,56,100);
  Check(!CaveReachability.Find(70,0,20,42,0,0,96,longWall).connected,"outside-region detour rejected");
 }
}
''')
    env=dict(os.environ,MONO_PATH=str(lib),LD_LIBRARY_PATH=str(root/'usr/lib64'))
    cmd=[str(mono),'--config',str(root/'etc/mono/config')]
    exe=tmp_path/'geometry.exe'
    subprocess.run(cmd+[str(lib/'mcs.exe'),'-out:'+str(exe),str(source),str(test)],env=env,check=True,capture_output=True,text=True)
    result=subprocess.run(cmd+[str(exe)],env=env,check=True,capture_output=True,text=True)
    assert len(result.stdout.splitlines())==24
