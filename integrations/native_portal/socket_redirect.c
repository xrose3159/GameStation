/* Give each trusted local VTest client/server pair its own Unix socket. */
extern void *dlsym(void *,const char *);
extern char *getenv(const char *);
extern int strcmp(const char *,const char *);
extern unsigned long strlen(const char *);
extern void *memcpy(void *,const void *,unsigned long);
struct unix_address {unsigned short family;char path[108];};
static const char *path(const char *p){const char *v=getenv("GAMEBENCH_VTEST_SOCKET");return v && !strcmp(p,"/tmp/.virgl_test") ? v : p;}
int unlink(const char *p){typedef int(*F)(const char*);return ((F)dlsym((void*)-1,"unlink"))(path(p));}
static int socket_call(const char *name,int fd,const void *address,unsigned length){
 typedef int(*F)(int,const void*,unsigned);F f=(F)dlsym((void*)-1,name);
 const struct unix_address *a=address;
 if(length>2 && a->family==1 && a->path[0] && !strcmp(a->path,"/tmp/.virgl_test")){
  struct unix_address b={0};b.family=1;const char *p=path(a->path);unsigned n=strlen(p);if(n>=108)return -1;
  memcpy(b.path,p,n+1);return f(fd,&b,2+n+1);
 }
 return f(fd,address,length);
}
int bind(int fd,const void *a,unsigned n){return socket_call("bind",fd,a,n);}
int connect(int fd,const void *a,unsigned n){return socket_call("connect",fd,a,n);}
