// Version-locked Source interfaces, no gameplay replacement. Built as a 32-bit preload.
extern "C" {
void* dlopen(const char*,int);void* dlsym(void*,const char*);char* getenv(const char*);
int printf(const char*,...);int snprintf(char*,unsigned,const char*,...);int usleep(unsigned);int fflush(void*);
void* fopen(const char*,const char*);int fclose(void*);int fscanf(void*,const char*,...);int fprintf(void*,const char*,...);
int rename(const char*,const char*);int unlink(const char*);char* fgets(char*,int,void*);char* strstr(const char*,const char*);
int fseek(void*,long,int);long ftell(void*);
}
typedef void* (*Factory)(const char*,int*);
struct Vec {float x,y,z;};
static void *globals,*client,*server,*manager,*info;
static int frames,ready,remaining,command_id,ticks,deaths,last_native_tick,was_dead,exit_reached,waiting_for_reset;
static const char *root,*directory;
static double clock_time;
static bool clock_active,gui_mode;
#include "task_config.h"
static const char* milestones[]=GB_PORTAL_MILESTONES;
static const int milestone_count=sizeof(milestones)/sizeof(milestones[0]);
static int attempt,progress_bits[36001],progress_ticks[36001];static long log_cursor;
#if GB_PORTAL_GRADIENT
static const char* signals[]=GB_PORTAL_SIGNALS;
static const int signal_count=sizeof(signals)/sizeof(signals[0]);
static int native_event_seq;
static void signal_event(int index,int value){
 char path[1024];snprintf(path,sizeof(path),"%s/native-output-events.jsonl",directory);void*f=fopen(path,"a");if(!f)return;
 fprintf(f,"{\"seq\":%d,\"attempt\":%d,\"tick\":%d,\"signal\":\"%s\",\"value\":%s,\"alive\":%s}\n",++native_event_seq,attempt,ticks,index<0?"native_exit":signals[index],value?"true":"false",was_dead?"false":"true");fclose(f);
}
#endif
extern "C" double Plat_FloatTime(){static auto real=(double(*)())dlsym(dlopen("libtier0.so",2),"Plat_FloatTime");return clock_active?clock_time:real();}
extern "C" unsigned long Plat_MSTime(){return (unsigned long)(Plat_FloatTime()*1000.);}
static float initial_x,initial_y,initial_z;
static void command(const char *s){((void(*)(void*,const char*))(*(void***)client)[7])(client,s);}
static bool interfaces(){
 char p[1024];
 if(!globals){snprintf(p,sizeof(p),"%s/portal/bin/server.so",root);void* h=dlopen(p,5);if(h){auto f=(Factory)dlsym(h,"CreateInterface");manager=f?f("PlayerInfoManager002",0):0;if(manager)globals=((void*(*)(void*))(*(void***)manager)[1])(manager);}}
 if(!client){snprintf(p,sizeof(p),"%s/bin/engine.so",root);void*h=dlopen(p,5);if(h){auto f=(Factory)dlsym(h,"CreateInterface");if(f){client=f("VEngineClient013",0);server=f("VEngineServer021",0);}}}
 if(!globals||!client||!server)return false;
 void* ent=((void*(*)(void*,int))(*(void***)server)[19])(server,1);
 info=ent?((void*(*)(void*,void*))(*(void***)manager)[0])(manager,ent):0;
 return info!=0;
}
static int health(){return ((int(*)(void*))(*(void***)info)[21])(info);}
static bool dead(){return ((bool(*)(void*))(*(void***)info)[12])(info);}
// The simulation gate cannot pump SDL during death. Read only the physical
// Return key on this episode's private X display for the same fixed-fixture retry.
static bool returnHeld(){
 static void* lib=dlopen("libX11.so.6",2);if(!lib)return false;
 static void* display=((void*(*)(const char*))dlsym(lib,"XOpenDisplay"))(0);if(!display)return false;
 unsigned char key=((unsigned char(*)(void*,unsigned long))dlsym(lib,"XKeysymToKeycode"))(display,0xff0d);
 char map[32];((int(*)(void*,char*))dlsym(lib,"XQueryKeymap"))(display,map);
 return key && (map[key/8]&(1<<(key%8)));
}
static Vec position(){return ((Vec(*)(void*))(*(void***)info)[15])(info);}
#if GB_PORTAL_GRADIENT
struct ScoreRegion {int signal,latch;Vec lo,hi;};
static const ScoreRegion score_regions[]=GB_PORTAL_REGIONS;
static const int score_region_count=sizeof(score_regions)/sizeof(score_regions[0]);
static bool region_inside[sizeof(score_regions)/sizeof(score_regions[0])+1];
static void score_spatial(bool reset=false){
 Vec p=position();
 for(int i=0;i<score_region_count;i++){
  const ScoreRegion&r=score_regions[i];
  bool inside=p.x>=r.lo.x&&p.x<=r.hi.x&&p.y>=r.lo.y&&p.y<=r.hi.y&&p.z>=r.lo.z&&p.z<=r.hi.z;
  if(reset){region_inside[i]=false;continue;}
  if(r.latch){if(inside&&!region_inside[i]){signal_event(r.signal,1);region_inside[i]=true;}}
  else if(inside!=region_inside[i]){signal_event(r.signal,inside);region_inside[i]=inside;}
 }
}
#endif
// Read-only client telemetry for the binary-locked, single-player Portal fixture.
// RecvTable offsets come from the game's own metadata, not guessed entity offsets.
struct PortalRecvTable;
struct PortalRecvProp {
 const char* name;int type,flags,string_size;bool inside;
 const void* extra;PortalRecvProp* array;void* arraylen;void* proxy;
 void* dataproxy;PortalRecvTable* table;int offset,stride,elements;const char* parent;
};
struct PortalRecvTable {PortalRecvProp* props;int count;void* decoder;const char* name;bool initialized,in_main;};
struct PortalClientClass {void* create;void* event;const char* name;PortalRecvTable* table;PortalClientClass* next;int id;};
static_assert(sizeof(void*)==4 && sizeof(PortalRecvProp)==60,"Portal telemetry requires the locked 32-bit Source ABI");
static bool portal_same(const char*a,const char*b){if(!a||!b)return false;while(*a&&*a==*b){a++;b++;}return *a==*b;}
struct PortalReading {int index,found;Vec position,angles;bool active,orange;unsigned linked;};
static void portal_props(PortalRecvTable*t,const char*base,int offset,int depth,PortalReading&r){
 if(!t||!t->props||depth>10||t->count<0||t->count>4096)return;
 for(int i=0;i<t->count;i++){
  PortalRecvProp&p=t->props[i];if(p.offset<0||p.offset>65536||offset+p.offset>65536)continue;
  int off=offset+p.offset;
  if(p.type==2&&portal_same(p.name,"m_vecOrigin")){r.position=*(const Vec*)(base+off);r.found|=1;}
  else if(p.type==2&&portal_same(p.name,"m_angRotation")){r.angles=*(const Vec*)(base+off);r.found|=2;}
  else if(p.type==0&&portal_same(p.name,"m_bActivated")){r.active=*(const unsigned char*)(base+off)!=0;r.found|=4;}
  else if(p.type==0&&portal_same(p.name,"m_bIsPortal2")){r.orange=*(const unsigned char*)(base+off)!=0;r.found|=8;}
  else if(p.type==0&&portal_same(p.name,"m_hLinkedPortal")){r.linked=*(const unsigned*)(base+off);r.found|=16;}
  if(p.type==6&&p.table)portal_props(p.table,base,off,depth+1,r);
 }
}
static bool portal_finite(Vec v){return __builtin_isfinite(v.x)&&__builtin_isfinite(v.y)&&__builtin_isfinite(v.z);}
static void portal_state(void*f){
 static void*list=0;
 if(!list){
  char path[1024];snprintf(path,sizeof(path),"%s/portal/bin/client.so",root);
  void*h=dlopen(path,5);auto factory=h?(Factory)dlsym(h,"CreateInterface"):0;
  list=factory?factory("VClientEntityList003",0):0;
 }
 PortalReading readings[2]={};int count=0;bool available=list!=0;
 if(list){
  int highest=((int(*)(void*))(*(void***)list)[6])(list);
  available=highest>=0&&highest<4096;
  if(available)for(int i=0;i<=highest;i++){
   void*network=((void*(*)(void*,int))(*(void***)list)[0])(list,i);if(!network)continue;
   PortalClientClass*c=((PortalClientClass*(*)(void*))(*(void***)network)[2])(network);
   if(!c||!portal_same(c->name,"CProp_Portal"))continue;
   // More than one pair is outside this verified single-player fixture. Fail closed.
   if(count==2){available=false;break;}
   const char*base=((const char*(*)(void*))(*(void***)network)[11])(network);
   if(!base){available=false;break;}
   PortalReading&r=readings[count++];r.index=i;portal_props(c->table,base,0,0,r);
   if(r.found!=31||!portal_finite(r.position)||!portal_finite(r.angles)){available=false;break;}
  }
 }
 if(count==2&&readings[0].orange==readings[1].orange)available=false;
 fprintf(f,",\"placed_portals\":{\"available\":%s,\"items\":[",available?"true":"false");
 if(available)for(int i=0;i<count;i++){
  PortalReading&r=readings[i];bool linked=false;
  if(count==2){PortalReading&o=readings[1-i];
   // Source CBaseHandle uses the low 12 bits for entity index; require both links.
   linked=r.active&&o.active&&r.linked!=0xffffffffu&&o.linked!=0xffffffffu&&
     (r.linked&4095u)==(unsigned)o.index&&(o.linked&4095u)==(unsigned)r.index;
  }
  fprintf(f,"%s{\"color\":\"%s\",\"active\":%s,\"linked_to_other\":%s,\"position\":{\"x\":%.6f,\"y\":%.6f,\"z\":%.6f},\"orientation_degrees\":{\"pitch\":%.6f,\"yaw\":%.6f,\"roll\":%.6f}}",
   i?",":"",r.orange?"orange":"blue",r.active?"true":"false",linked?"true":"false",
   r.position.x,r.position.y,r.position.z,r.angles.x,r.angles.y,r.angles.z);
 }
 fprintf(f,"]}");
}

#if GB_PORTAL_GRADIENT
// Early native skill receipts, per attempt and only while alive:
// (Walking away from spawn is not a receipt: every model does it in the first second.)
// portal_placed: a portal of a color the held portal gun can fire turns active,
//   or moves while active. Map-activated pre-placed portals of other colors
//   (testchmb_a_06 orange, testchmb_a_07 orange before dual gun) never count.
// portal_traversal: the player passes through a mutually linked pair in which at
//   least one portal is player-placed. Before: feet within GB_PORTAL_NEAR of one
//   portal; after: within GB_PORTAL_NEAR of its partner, with a one-frame jump no
//   movement at the 3500 u/s engine velocity cap can make (64 units per tick).
//   A linked pair alone is not enough: a pre-placed partner makes that one shot.
#define GB_PORTAL_NEAR 160.f
static int early_placed=-2,early_traversal=-2;
static bool early_done[2],seen_active[4096],player_placed[4096],last_player_valid;
static Vec seen_position[4096],last_player;
static int last_player_tick;
static float portal_d2(Vec a,Vec b){float dx=a.x-b.x,dy=a.y-b.y,dz=a.z-b.z;return dx*dx+dy*dy+dz*dz;}
static void* entity_list(){
 static void*list=0;
 if(!list){char path[1024];snprintf(path,sizeof(path),"%s/portal/bin/client.so",root);
  void*h=dlopen(path,5);auto factory=h?(Factory)dlsym(h,"CreateInterface"):0;
  list=factory?factory("VClientEntityList003",0):0;}
 return list;
}
static int prop_offset(PortalRecvTable*t,int offset,int depth,const char*name){
 if(!t||!t->props||depth>10||t->count<0||t->count>4096)return -1;
 for(int i=0;i<t->count;i++){
  PortalRecvProp&p=t->props[i];if(p.offset<0||p.offset>65536||offset+p.offset>65536)continue;
  if(p.type==0&&portal_same(p.name,name))return offset+p.offset;
  if(p.type==6&&p.table){int found=prop_offset(p.table,offset+p.offset,depth+1,name);if(found>=0)return found;}
 }
 return -1;
}
static bool networkable(void*list,int index,PortalClientClass*&c,const char*&base){
 void*network=((void*(*)(void*,int))(*(void***)list)[0])(list,index);c=0;base=0;if(!network)return false;
 c=((PortalClientClass*(*)(void*))(*(void***)network)[2])(network);
 base=((const char*(*)(void*))(*(void***)network)[11])(network);
 return c&&base;
}
// Bit 1: held gun fires blue, bit 2: orange. 0 without a held native portal gun.
static int gun_colors(void*list){
 int index=((int(*)(void*))(*(void***)client)[12])(client);if(index<=0||index>=4096)return 0;
 PortalClientClass*c;const char*base;if(!networkable(list,index,c,base))return 0;
 int off=prop_offset(c->table,0,0,"m_hActiveWeapon");if(off<0)return 0;
 unsigned handle=*(const unsigned*)(base+off);if(handle==0xffffffffu)return 0;
 if(!networkable(list,handle&4095u,c,base)||!portal_same(c->name,"CWeaponPortalgun"))return 0;
 int blue=prop_offset(c->table,0,0,"m_bCanFirePortal1"),orange=prop_offset(c->table,0,0,"m_bCanFirePortal2");
 return (blue>=0&&base[blue]?1:0)|(orange>=0&&base[orange]?2:0);
}
static void early_portals(bool reset){
 void*list=entity_list();if(!list)return;
 int highest=((int(*)(void*))(*(void***)list)[6])(list);if(highest<0||highest>=4096)return;
 int colors=reset?0:gun_colors(list);
 PortalReading r[16];int count=0;
 for(int i=0;i<=highest;i++){
  PortalClientClass*c;const char*base;
  if(!networkable(list,i,c,base)||!portal_same(c->name,"CProp_Portal")){seen_active[i]=false;continue;}
  PortalReading x=PortalReading();x.index=i;portal_props(c->table,base,0,0,x);
  if(x.found!=31||!portal_finite(x.position)){seen_active[i]=false;continue;}
  if(reset)player_placed[i]=false;
  else if(x.active){
   Vec&o=seen_position[i];float dx=x.position.x-o.x,dy=x.position.y-o.y,dz=x.position.z-o.z;
   bool changed=!seen_active[i]||dx*dx+dy*dy+dz*dz>1.f;
   if(changed)player_placed[i]=(colors&(x.orange?2:1))!=0;
   if(changed&&player_placed[i]&&early_placed>=0&&!early_done[0]){signal_event(early_placed,1);early_done[0]=true;}
  }
  seen_active[i]=x.active;seen_position[i]=x.position;
  if(x.active&&x.linked!=0xffffffffu&&count<16)r[count++]=x;
 }
 if(reset){last_player_valid=false;return;}
 Vec p=position();int nt=((int*)globals)[6];
 if(early_traversal>=0&&!early_done[1]&&last_player_valid&&portal_finite(p)){
  int steps=nt-last_player_tick;if(steps<1)steps=1;float limit=64.f*steps;
  if(portal_d2(last_player,p)>limit*limit)
   for(int i=0;i<count;i++)for(int j=0;j<count;j++)
    if(i!=j&&(player_placed[r[i].index]||player_placed[r[j].index])&&r[i].orange!=r[j].orange&&
       (r[i].linked&4095u)==(unsigned)r[j].index&&(r[j].linked&4095u)==(unsigned)r[i].index&&
       portal_d2(last_player,r[i].position)<GB_PORTAL_NEAR*GB_PORTAL_NEAR&&portal_d2(p,r[j].position)<GB_PORTAL_NEAR*GB_PORTAL_NEAR){
     signal_event(early_traversal,1);early_done[1]=true;i=j=count;}
 }
 last_player=p;last_player_valid=portal_finite(p);last_player_tick=nt;
}
static int signal_index(const char*name){for(int i=0;i<signal_count;i++)if(portal_same(signals[i],name))return i;return -1;}
static void early_signals(bool reset=false){
 if(early_placed==-2){early_placed=signal_index("portal_placed");early_traversal=signal_index("portal_traversal");}
 if(reset){early_done[0]=early_done[1]=false;}
 if(reset||(early_placed>=0&&!early_done[0])||(early_traversal>=0&&!early_done[1]))early_portals(reset);
}
#endif


// Local player's own movement state, read from native RecvTable metadata.
// No world rays, surfaces, target coordinates, or progress triggers are read.
struct MotionReading {Vec velocity,punch;unsigned flags;int found;};
static void motion_props(PortalRecvTable*t,const char*base,int offset,int depth,MotionReading&r){
 if(!t||!t->props||depth>10||t->count<0||t->count>4096)return;
 for(int i=0;i<t->count;i++){
  PortalRecvProp&p=t->props[i];if(p.offset<0||p.offset>65536||offset+p.offset>65536)continue;
  int off=offset+p.offset;
  if(p.type==2&&(portal_same(p.name,"m_vecVelocity[0]")||portal_same(p.name,"m_vecVelocity"))){r.velocity=*(const Vec*)(base+off);r.found|=7;}
  else if(p.type==1&&portal_same(p.name,"m_vecVelocity[0]")){r.velocity.x=*(const float*)(base+off);r.found|=1;}
  else if(p.type==1&&portal_same(p.name,"m_vecVelocity[1]")){r.velocity.y=*(const float*)(base+off);r.found|=2;}
  else if(p.type==1&&portal_same(p.name,"m_vecVelocity[2]")){r.velocity.z=*(const float*)(base+off);r.found|=4;}
  else if(p.type==0&&portal_same(p.name,"m_fFlags")){r.flags=*(const unsigned*)(base+off);r.found|=8;}
  else if(p.type==2&&portal_same(p.name,"m_vecPunchAngle")){r.punch=*(const Vec*)(base+off);r.found|=16;}
  if(p.type==6&&p.table)motion_props(p.table,base,off,depth+1,r);
 }
}
static MotionReading motion_state(void*f){
 static void*list=0;
 if(!list){char path[1024];snprintf(path,sizeof(path),"%s/portal/bin/client.so",root);
  void*h=dlopen(path,5);auto factory=h?(Factory)dlsym(h,"CreateInterface"):0;
  list=factory?factory("VClientEntityList003",0):0;
 }
 MotionReading r={};bool available=false;
 if(list){
  int index=((int(*)(void*))(*(void***)client)[12])(client);
  if(index>0&&index<4096){
   void*network=((void*(*)(void*,int))(*(void***)list)[0])(list,index);
   if(network){
    PortalClientClass*c=((PortalClientClass*(*)(void*))(*(void***)network)[2])(network);
    const char*base=((const char*(*)(void*))(*(void***)network)[11])(network);
    if(c&&base){motion_props(c->table,base,0,0,r);available=(r.found&15)==15&&portal_finite(r.velocity);}
   }
  }
 }
 fprintf(f,",\"player_motion\":{\"available\":%s",available?"true":"false");
 if(available)fprintf(f,",\"velocity\":{\"x\":%.6f,\"y\":%.6f,\"z\":%.6f},\"grounded\":%s",r.velocity.x,r.velocity.y,r.velocity.z,(r.flags&1)?"true":"false");
 fprintf(f,"}");
 return r;
}

// Projection of this rendered camera only; no world query or aim assistance.
static void camera_state(void*f,const MotionReading&r){
 const float*m=((const float*(*)(void*))(*(void***)client)[36])(client);
 bool valid=m!=0;
 if(valid)for(int i=0;i<16;i++)if(!__builtin_isfinite(m[i]))valid=false;
 fprintf(f,",\"camera_projection\":{\"available\":%s,\"world_to_clip\":[",valid?"true":"false");
 if(valid)for(int i=0;i<16;i++)fprintf(f,"%s%.9g",i?",":"",m[i]);
 bool punch_available=(r.found&16)&&portal_finite(r.punch);
 // Native view punch is a rendered camera offset, not a stale control angle.
 // Keep it internal to pixel projection validation; never expose target data.
 fprintf(f,"],\"view_punch_degrees\":{\"available\":%s",punch_available?"true":"false");
 if(punch_available)fprintf(f,",\"pitch\":%.9g,\"yaw\":%.9g,\"roll\":%.9g",r.punch.x,r.punch.y,r.punch.z);
 fprintf(f,"}}");
}

static void state(){
 char p[1024],tmp[1024];snprintf(p,sizeof(p),"%s/state.json",directory);snprintf(tmp,sizeof(tmp),"%s/state.tmp",directory);
 Vec v=position(),a;((void(*)(void*,Vec&))(*(void***)client)[19])(client,a);int hp=health();
 void *f=fopen(tmp,"w");if(!f)return;
 fprintf(f,"{\"ready\":true,\"paused\":true,\"command_id\":%d,\"ticks_elapsed\":%d,\"elapsed_game_seconds\":%.9f,\"native_tick\":%d,\"tick_interval\":%.9f,\"remaining_frames\":%d,\"hp\":%d,\"dead\":%s,\"deaths\":%d,\"x\":%.6f,\"y\":%.6f,\"z\":%.6f,\"entry\":[%.6f,%.6f,%.6f],\"exit_reached\":%s,\"terminal\":%s,\"map\":\"" GB_PORTAL_MAP "\"}",command_id,ticks,ticks/60.,((int*)globals)[6],((float*)globals)[7],remaining,hp,dead()?"true":"false",deaths,v.x,v.y,v.z,initial_x,initial_y,initial_z,exit_reached?"true":"false",(exit_reached||ticks>=GB_PORTAL_BUDGET_FRAMES)?"true":"false");
 fseek(f,-1,2);fprintf(f,",\"view_yaw\":%.6f,\"view_pitch\":%.6f,\"progress_collector\":\"" GB_PORTAL_COLLECTOR "\",\"progress_attempts\":[",a.y,a.x);
 for(int a=0;a<=attempt;a++){
  fprintf(f,"%s{\"id\":%d,\"snapshots\":[{\"revision\":%d,\"milestones\":[",a?",":"",a,progress_ticks[a]);
  int printed=0;for(int i=0;i<milestone_count;i++)if(progress_bits[a]&(1<<i))fprintf(f,"%s\"%s\"",printed++?",":"",milestones[i]);
  fprintf(f,"]}]}");
 }
 fprintf(f,"]");
#if GB_PORTAL_GRADIENT
 fprintf(f,",\"native_event_seq\":%d,\"native_attempt\":%d",native_event_seq,attempt);
#endif
 portal_state(f);MotionReading motion=motion_state(f);camera_state(f,motion);fprintf(f,"}");fclose(f);rename(tmp,p);
}
static void check_exit(){
 char p[1024],line[2048];snprintf(p,sizeof(p),"%s/console.log",directory);void*f=fopen(p,"r");if(!f)return;
 fseek(f,0,2);if(ftell(f)<log_cursor)log_cursor=0;fseek(f,log_cursor,0);
 while(fgets(line,sizeof(line),f)){
  if(strstr(line,"GAMEBENCH_PORTAL_NATIVE_EXIT")){
#if GB_PORTAL_GRADIENT
   if(!exit_reached)signal_event(-1,1);
#endif
   exit_reached=1;
  }
#if GB_PORTAL_GRADIENT
  // Console can put multiple receipts on one line. Preserve their order,
  // including release after activation of the SAME signal in one native tick.
  const char* cursor=line;
  while((cursor=strstr(cursor,"GAMEBENCH_SIGNAL_"))){
   for(int i=0;i<signal_count;i++)for(int v=0;v<2;v++){
    char marker[128];snprintf(marker,sizeof(marker),"GAMEBENCH_SIGNAL_%s_%d_END",signals[i],v);
    if(strstr(cursor,marker)==cursor)signal_event(i,v);
   }
   cursor++;
  }
#endif
  for(int i=0;i<milestone_count;i++){char marker[128];snprintf(marker,sizeof(marker),"GAMEBENCH_PROGRESS_%s",milestones[i]);if(strstr(line,marker)){progress_bits[attempt]|=1<<i;progress_ticks[attempt]=ticks;}}
 }
 log_cursor=ftell(f);
 fclose(f);
}
#if GB_PORTAL_GRADIENT
static void exclude_bootstrap_outputs(){
 char path[1024];snprintf(path,sizeof(path),"%s/console.log",directory);void*f=fopen(path,"r");
 if(f){fseek(f,0,2);log_cursor=ftell(f);fclose(f);}
}
#endif
static void gate(){
 char p[1024];snprintf(p,sizeof(p),"%s/command.txt",directory);
 while(true){
  void*f=fopen(p,"r");int id=0,n=0,forward=0,side=0,jump=0,duck=0,use=0,fire=0,restart=0,gui=0;float yaw=0,pitch=0;
  int parsed=f?fscanf(f,"%d,%d,%d,%d,%d,%d,%d,%d,%f,%f,%d,%d",&id,&n,&forward,&side,&jump,&duck,&use,&fire,&yaw,&pitch,&restart,&gui):0;if(f)fclose(f);
  if((parsed==11 || parsed==12) && id>command_id && n>=0 && n<=300){
   command_id=id;
   if(gui&&!gui_mode)command("-forward;-back;-moveleft;-moveright;-jump;-duck;-use;-attack;-attack2\n");
   gui_mode=gui;
   if(getenv("GAMEBENCH_PORTAL_DIAGNOSTIC")){char file[1024],line[2048];snprintf(file,sizeof(file),"%s/diagnostic.txt",directory);void*d=fopen(file,"r");if(d){while(fgets(line,sizeof(line),d))command(line);fclose(d);unlink(file);}}
   if((restart || (gui && returnHeld())) && dead() && !exit_reached && ticks<GB_PORTAL_BUDGET_FRAMES){attempt++;ready=0;waiting_for_reset=1;remaining=0;was_dead=0;command("map " GB_PORTAL_MAP "\n");return;}
   remaining=n;if(remaining>GB_PORTAL_BUDGET_FRAMES-ticks)remaining=GB_PORTAL_BUDGET_FRAMES-ticks;
   if(exit_reached||dead())remaining=0;
   if(!remaining){state();continue;}
   if(gui)return; // original mouse/keyboard sampling, no synthesized gameplay commands
   Vec a;((void(*)(void*,Vec&))(*(void***)client)[19])(client,a);
   a.y+=yaw;a.x+=pitch;if(a.x>89)a.x=89;if(a.x< -89)a.x=-89;
   ((void(*)(void*,Vec&))(*(void***)client)[20])(client,a);
   char c[512];snprintf(c,sizeof(c),"%sforward;%sback;%smoveright;%smoveleft;%sjump;%sduck;%suse;%sattack;%sattack2\n",forward>0?"+":"-",forward<0?"+":"-",side>0?"+":"-",side<0?"+":"-",jump?"+":"-",duck?"+":"-",use?"+":"-",fire==1?"+":"-",fire==2?"+":"-");command(c);
   return;
  }
  usleep(2000);
 }
}
extern "C" void SDL_GL_SwapWindow(void*w){
 static auto orig=(void(*)(void*))dlsym(dlopen("libSDL2-2.0.so.0",2),"SDL_GL_SwapWindow");orig(w);
 frames++;if(!root){root=getenv("GAMEBENCH_PORTAL_GAME_DIR");directory=getenv("GAMEBENCH_PORTAL_DIR");}if(!root||!directory)return;
 if(!interfaces())return;
 int nt=((int*)globals)[6];
 if(!ready){if(waiting_for_reset){if(nt>=last_native_tick){clock_time+=1./60.;return;}waiting_for_reset=0;}
 if(nt<300||health()<=0){if(clock_active)clock_time+=1./60.;return;}Vec v=position();initial_x=v.x;initial_y=v.y;initial_z=v.z;ready=1;last_native_tick=nt;clock_time=Plat_FloatTime();clock_active=true;
#if GB_PORTAL_GRADIENT
 exclude_bootstrap_outputs();score_spatial(true);early_signals(true);
#endif
 state();gate();clock_time+=1./60.;return;}
 if(nt>last_native_tick){ticks+=nt-last_native_tick;remaining-=nt-last_native_tick;}last_native_tick=nt;
 bool d=dead();if(d&&!was_dead){deaths++;command("-forward;-back;-moveleft;-moveright;-jump;-duck;-use;-attack;-attack2\n");}was_dead=d;
 check_exit();
#if GB_PORTAL_GRADIENT
 score_spatial();if(!d)early_signals();
#endif
 if(exit_reached||d||ticks>=GB_PORTAL_BUDGET_FRAMES)remaining=0;
 if(remaining<=0){remaining=0;state();gate();}
 clock_time+=1./60.;
}
// Probe pages from the stack top downward; old Source code jumps over the grow guard.
__attribute__((constructor)) static void reserve_stack(){volatile char space[2*1024*1024];for(int i=sizeof(space)-1;i>=0;i-=4096)space[i]=0;}
