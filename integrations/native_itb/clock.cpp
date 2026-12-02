// Exact-build bridge: observe Lua at presented-frame boundaries, then wait.
// Native gameplay code, AI, weapons and mission callbacks are unchanged;
// only their clock source, the arm-time RNG state and the RNG stream used by
// cosmetic animation are made canonical.
#include <dlfcn.h>
#include <unistd.h>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <string>
#include <sys/stat.h>
#include <time.h>
#include <execinfo.h>

static const char* directory=nullptr;
static bool armed=false;
static long frames=0, command=0, remaining=0;
static uint64_t ticks=0, base_ticks=0, base_counter=0;
static int seed_from_lua(void* L){
    if(!armed){auto num=(double(*)(void*,int))0x9ed9b8;
        ((void(*)(int))0x702320)((int)num(L,1));}
    return 0;
}
// Exact-build CFPS::GetTime reads clock_gettime(MONOTONIC_RAW) directly; the
// AI, death and grid effects reseed libc rand from it. Once armed, these
// gameplay consumers see a fixed origin plus presented frames/60, so neither
// model latency nor host uptime enters the game. CApp frame pacing, resource
// loading and file timing keep wall time (pacing must reach the next frame).
static const long CLOCK_ORIGIN_SECONDS=1000;
static uint64_t native_elapsed_ns=0;
extern "C" int clock_gettime(clockid_t id, struct timespec* value){
    static auto original=(int(*)(clockid_t,struct timespec*))dlsym(RTLD_NEXT,"clock_gettime");
    uintptr_t caller=(uintptr_t)__builtin_return_address(0);
    if(armed && (caller==0x795e01 || caller==0x795e12)){
        void* stack[3];int n=backtrace(stack,3);
        uintptr_t consumer=n==3?(uintptr_t)stack[2]:0;
        if((consumer>=0x795e50 && consumer<0x796000) || (consumer>=0x844fa0 && consumer<0x846000) ||
           consumer==0x8991ad || consumer==0x8eff0e || consumer==0x8f0384){
            value->tv_sec=CLOCK_ORIGIN_SECONDS+native_elapsed_ns/1000000000;
            value->tv_nsec=native_elapsed_ns%1000000000;return 0;
        }
    }
    return original(id,value);
}
// Pilot portraits, particles, shake and voices draw from the same libc rand as
// AI and weapons. Their timers carry over from the wall-timed menus, so after
// arm they would shift gameplay draws by a few frames between launches. Once
// armed, a draw whose stack passes through one of these exact-build cosmetic
// functions uses its own stream seeded at arm; every other draw is unchanged.
static const uintptr_t COSMETIC[][2]={
    {0x85a140,0x16f},{0x85a2b0,0xaf5},   // Pilot::UpdateGlitches, Pilot::UpdateAnimations
    {0x70b8d0,0x31a},                    // Shaker::UpdateShake
    {0x7233e0,0x2f5},{0x7236e0,0x35},{0x723720,0x269}, // ParticleEmitter::Birth, Seed, OnUpdate
    {0x8815f0,0x103e},                   // Pawn::UpdateEffectAnim
    {0x8d8c20,0x12f},                    // RainCloud::NewDrops
    {0x86eb80,0x124},                    // XpAnim::XpAnim
    {0x654a30,0x4a6},                    // FinalAnim::RenderBackground
    {0x7843b0,0xa63},{0x784e20,0x91},    // SoundControl::StartNewBattleTrack, StartBattleMusic
    {0x6470b0,0x3b},{0x942800,0x148}};   // SquadControl/Board::GetRandomVoice
static uint64_t cosmetic_state=0;
static bool cosmetic(){
    void* stack[10];int n=backtrace(stack,10);
    for(int i=1;i<n;++i){uintptr_t a=(uintptr_t)stack[i];
        for(auto& r:COSMETIC)if(a>r[0] && a<=r[0]+r[1])return true;}
    return false;
}
extern "C" int rand(){
    static auto original=(int(*)())dlsym(RTLD_NEXT,"rand");
    if(armed && cosmetic()){
        cosmetic_state=cosmetic_state*6364136223846793005ULL+1442695040888963407ULL;
        return (int)((cosmetic_state>>33)&RAND_MAX);
    }
    return original();
}
// Pre-arm menus run on wall time, so their timing state and RNG consumption
// vary between launches. Reset both at arm: CFPS smoothing as if every prior
// frame took exactly 1/60 s, and libc rand plus the cosmetic stream from the task seed.
static void canonical_arm_state(int seed){
    cosmetic_state=(uint64_t)(uint32_t)seed*0x9E3779B97F4A7C15ULL;
    char* fps=(char*)0xdcc380;double now=CLOCK_ORIGIN_SECONDS*1000.0;
    float factor=(float)((1.0/60)*(float)(7*(*(int*)(fps+0x44))+16));if(factor>.5f)factor=.5f;
    *(float*)fps=0;*(double*)(fps+0x8)=now;*(double*)(fps+0x10)=now;*(float*)(fps+0x18)=factor;
    for(float* p=*(float**)(fps+0x20);p && p<*(float**)(fps+0x28);++p)*p=factor;
    *(int*)(fps+0x38)=0;*(int*)(fps+0x40)=0;
    ((void(*)(int))0x702320)(seed);
}
static std::string path(const char* name){return std::string(directory)+"/"+name;}
static bool exists(const char* name){struct stat s;return stat(path(name).c_str(),&s)==0;}
static bool lua(const char* code){
    void* L=*(void**)0xdbd020; if(!L)return false;
    auto top=(int(*)(void*))0x9ed2a4;
    auto settop=(void(*)(void*,int))0x9ed2cb;
    auto load=(int(*)(void*,const char*))0x9f0e53;
    auto call=(int(*)(void*,int,int,int))0x9eecd5;
    auto str=(const char*(*)(void*,int,size_t*))0x9edaea;
    int n=top(L);int error=load(L,code);if(!error)error=call(L,0,0,0);
    if(error){FILE*f=fopen(path("bridge-error.txt").c_str(),"w");if(f){fprintf(f,"%s",str(L,-1,nullptr));fclose(f);}}
    settop(L,n);return error==0;
}

// X server key auto-repeat runs on wall time while the bridge holds a frame,
// so a held key would repeat a launch- and load-dependent number of times
// (and a repeated weapon key toggles the weapon). Once armed, drop repeated
// key-downs and the text event each one produces; held keys stay held.
extern "C" int SDL_PollEvent(void* event){
    static auto real=(int(*)(void*))dlsym(RTLD_NEXT,"SDL_PollEvent");
    static bool drop_text=false;
    for(;;){
        int n=real(event);
        if(!n || !event || !armed)return n;
        uint32_t type=*(uint32_t*)event;
        if(type==0x300 && *((uint8_t*)event+13)){drop_text=true;continue;} // SDL_KEYDOWN, repeat
        if(type==0x303 && drop_text){drop_text=false;continue;}           // SDL_TEXTINPUT
        drop_text=false;return n;
    }
}
extern "C" unsigned SDL_GetTicks(){
    static auto real=(unsigned(*)())dlsym(RTLD_NEXT,"SDL_GetTicks");
    return armed?(unsigned)ticks:real();
}
extern "C" uint64_t SDL_GetPerformanceCounter(){
    static auto real=(uint64_t(*)())dlsym(RTLD_NEXT,"SDL_GetPerformanceCounter");
    static auto freq=(uint64_t(*)())dlsym(RTLD_NEXT,"SDL_GetPerformanceFrequency");
    return armed?base_counter+(ticks-base_ticks)*freq()/1000:real();
}

extern "C" void SDL_GL_SwapWindow(void* window){
    static auto real=(void(*)(void*))dlsym(RTLD_NEXT,"SDL_GL_SwapWindow");
    real(window);
    if(!directory)directory=getenv("GAMEBENCH_ITB_DIR");
    if(!directory)return;
    static bool seed_bound=false;
    if(!seed_bound && *(void**)0xdbd020){
        void* L=*(void**)0xdbd020;
        ((void(*)(void*,int(*)(void*),int))0x9ee092)(L,seed_from_lua,0);
        ((void(*)(void*,int,const char*))0x9ee726)(L,-10002,"_GB_seed_native");
        seed_bound=true;
    }
    if(!exists("renderer.json")){
        auto get=(const unsigned char*(*)(unsigned))dlsym(RTLD_DEFAULT,"glGetString");
        if(get){const unsigned char*r=get(0x1F01),*v=get(0x1F00);
            if(r && v){FILE*f=fopen(path("renderer.json").c_str(),"w");
                if(f){fprintf(f,"{\"renderer\":\"%s\",\"vendor\":\"%s\"}",r,v);fclose(f);}}}
    }
    if(!armed && exists("native-command")){
        char input[256]={0};FILE*f=fopen(path("native-command").c_str(),"r");
        if(f){fgets(input,sizeof(input),f);fclose(f);unlink(path("native-command").c_str());
            if(strncmp(input,"seed ",5)==0)((void(*)(int))0x702320)(atoi(input+5));
            else if(strncmp(input,"mission ",8)==0){
                *((std::string*)0xdc8f18)=input;
            } else if(strcmp(input,"save")==0){
                void* game=*(void**)0xdb0b80;
                if(game){
                    std::string save=((std::string(*)(void*,bool))0x5e3c40)(game,false);
                    FILE*out=fopen(path("native-save.lua").c_str(),"w");
                    if(out){fwrite(save.data(),1,save.size(),out);fclose(out);}
                }
            }
        }
    }
    if(!armed && exists("arm")){
        static auto realTicks=(unsigned(*)())dlsym(RTLD_NEXT,"SDL_GetTicks");
        static auto realCounter=(uint64_t(*)())dlsym(RTLD_NEXT,"SDL_GetPerformanceCounter");
        int seed=0;FILE*f=fopen(path("arm").c_str(),"r");
        if(!f || fscanf(f,"%d",&seed)!=1){fprintf(stderr,"Arm file lacks the task seed\n");_exit(73);}
        fclose(f);canonical_arm_state(seed);
        base_ticks=ticks=realTicks();base_counter=realCounter();native_elapsed_ns=0;armed=true;frames=0;command=0;
    } else if(armed && remaining>0){--remaining;++frames;if(remaining>0){ticks=base_ticks+(frames+1)*1000/60;native_elapsed_ns=(frames+1)*1000000000ULL/60;}}
    if(!armed || remaining>0)return;
    char code[256];snprintf(code,sizeof(code),"assert(GB); GB.checkpoint(%ld,%ld)",command,frames);
    if(!lua(code))return;
    // Acknowledge only after the original frame has been presented.
    for(;;){
        FILE*f=fopen(path("clock-command").c_str(),"r");
        long id=0,n=0;
        if(f){int ok=fscanf(f,"%ld %ld",&id,&n);fclose(f);
            if(ok==2 && id==command+1 && n>0 && n<=300){command=id;remaining=n;break;}
        }
        usleep(10000);
    }
    ticks=base_ticks+(frames+1)*1000/60;native_elapsed_ns=(frames+1)*1000000000ULL/60;
}
