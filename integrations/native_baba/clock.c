#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/time.h>
#include <pthread.h>
#include <time.h>
static int active,id,remaining,ticks;
static const char *dir;
static pthread_t main_thread;
static uint32_t (*real_ticks)(void);static uint64_t (*real_counter)(void),(*frequency)(void);
static void (*real_swap)(void*),(*real_delay)(uint32_t);
static uint64_t paused_ns;
static uint64_t monotonic_ns(){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
// This locked Chowdren build implements both SDL clocks via gettimeofday.
// The main-thread gettimeofday hook below already subtracts the pause once.
// Subtracting again here makes SDL time jump backwards after inference and can
// turn a frame limiter delay into a minute-long sleep (or unsigned wraparound).
static uint32_t get_ticks(){return real_ticks();}
static uint64_t counter(){return real_counter();}
static void delay(uint32_t ms){real_delay(ms);}
int gettimeofday(struct timeval *tv,void *tz){
 static int (*real)(struct timeval*,void*);if(!real)real=dlsym(RTLD_NEXT,"gettimeofday");
 int rc=real(tv,tz);
 if(active && pthread_equal(pthread_self(),main_thread)){
  long long us=(long long)tv->tv_sec*1000000+tv->tv_usec-paused_ns/1000;
  tv->tv_sec=us/1000000;tv->tv_usec=us%1000000;
 }return rc;
}
static void publish(){
 char tmp[4096],path[4096];snprintf(tmp,sizeof(tmp),"%s/clock.tmp",dir);snprintf(path,sizeof(path),"%s/clock.json",dir);
 FILE*f=fopen(tmp,"w");if(!f)_exit(72);
 fprintf(f,"{\"paused\":true,\"command_id\":%d,\"ticks_elapsed\":%d,\"remaining_frames\":0,\"elapsed_game_seconds\":%.9f}",id,ticks,ticks/60.);fclose(f);rename(tmp,path);fflush(NULL);
}
static void swap(void*w){
 real_swap(w);if(!dir)dir=getenv("GAMEBENCH_BABA_CLOCK");if(!dir)return;
 char path[4096];snprintf(path,sizeof(path),"%s/enable",dir);
 if(!active){if(access(path,F_OK))return;main_thread=pthread_self();active=1;}
 else if(remaining>0)remaining--;
 if(remaining==0){
  uint64_t start=monotonic_ns();publish();snprintf(path,sizeof(path),"%s/command.txt",dir);
  while(1){FILE*f=fopen(path,"r");int next,n;int count=f?fscanf(f,"%d,%d",&next,&n):0;if(f)fclose(f);
   if(count==2 && next>id && n>=0 && n<=300){id=next;remaining=n;if(n){paused_ns+=monotonic_ns()-start;break;}publish();}
   usleep(2000);
  }
 }
 ticks++;
}
int SDL_DYNAPI_entry(uint32_t version,void* table,uint32_t size){
 int (*original)(uint32_t,void*,uint32_t)=dlsym(dlopen(NULL,RTLD_NOW),"SDL_DYNAPI_entry");
 if(!original)return -1;
 int rc=original(version,table,size);if(rc)return rc;
 void**t=table;
 if(size<=0x1050)return -1;
 real_ticks=t[0xdc0/8];real_counter=t[0xdc8/8];frequency=t[0xdd0/8];real_delay=t[0xdd8/8];real_swap=t[0x1050/8];
 t[0xdc0/8]=get_ticks;t[0xdc8/8]=counter;t[0xdd8/8]=delay;t[0x1050/8]=swap;
 return 0;
}
