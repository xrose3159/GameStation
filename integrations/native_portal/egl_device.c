/* Headless EGL-device selection for the private 64-bit VirGL bridge. */
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void *real_symbol(const char *name) {
 static void *lib;
 if (!lib) {const char *path=getenv("GAMEBENCH_REAL_EGL");lib=dlopen(path,RTLD_NOW|RTLD_LOCAL|RTLD_DEEPBIND);if(!lib){fprintf(stderr,"EGL bridge: %s\n",dlerror());abort();}}
 void *symbol=dlsym(lib,name);if(!symbol){fprintf(stderr,"Missing EGL symbol %s\n",name);abort();}return symbol;
}
static EGLDisplay device_display(void) {
 typedef __eglMustCastToProperFunctionPointerType (*getproc_t)(const char*);
 getproc_t get=(getproc_t)real_symbol("eglGetProcAddress");
 PFNEGLQUERYDEVICESEXTPROC query=(PFNEGLQUERYDEVICESEXTPROC)get("eglQueryDevicesEXT");
 PFNEGLGETPLATFORMDISPLAYEXTPROC display=(PFNEGLGETPLATFORMDISPLAYEXTPROC)get("eglGetPlatformDisplayEXT");
 EGLDeviceEXT devices[16];EGLint count=0;
 if(!query || !display || !query(16,devices,&count) || count<1){fprintf(stderr,"No EGL GPU device\n");abort();}
 return display(EGL_PLATFORM_DEVICE_EXT,devices[0],NULL);
}
EGLDisplay eglGetDisplay(EGLNativeDisplayType ignored){return device_display();}
EGLDisplay eglGetPlatformDisplay(EGLenum platform, void *native, const EGLAttrib *attrs){return device_display();}
EGLDisplay eglGetPlatformDisplayEXT(EGLenum platform, void *native, const EGLint *attrs){return device_display();}
__eglMustCastToProperFunctionPointerType eglGetProcAddress(const char *name){
 if(!strcmp(name,"eglGetPlatformDisplayEXT"))return (__eglMustCastToProperFunctionPointerType)eglGetPlatformDisplayEXT;
 if(!strcmp(name,"eglGetPlatformDisplay"))return (__eglMustCastToProperFunctionPointerType)eglGetPlatformDisplay;
 typedef __eglMustCastToProperFunctionPointerType (*fn)(const char*);return ((fn)real_symbol("eglGetProcAddress"))(name);
}
EGLBoolean eglChooseConfig(EGLDisplay dpy, const EGLint *attrib_list, EGLConfig *configs, EGLint config_size, EGLint *num_config){typedef EGLBoolean (*fn)(EGLDisplay dpy, const EGLint *attrib_list, EGLConfig *configs, EGLint config_size, EGLint *num_config);return ((fn)real_symbol("eglChooseConfig"))(dpy,attrib_list,configs,config_size,num_config);}
EGLBoolean eglCopyBuffers(EGLDisplay dpy, EGLSurface surface, EGLNativePixmapType target){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSurface surface, EGLNativePixmapType target);return ((fn)real_symbol("eglCopyBuffers"))(dpy,surface,target);}
EGLContext eglCreateContext(EGLDisplay dpy, EGLConfig config, EGLContext share_context, const EGLint *attrib_list){typedef EGLContext (*fn)(EGLDisplay dpy, EGLConfig config, EGLContext share_context, const EGLint *attrib_list);return ((fn)real_symbol("eglCreateContext"))(dpy,config,share_context,attrib_list);}
EGLSurface eglCreatePbufferSurface(EGLDisplay dpy, EGLConfig config, const EGLint *attrib_list){typedef EGLSurface (*fn)(EGLDisplay dpy, EGLConfig config, const EGLint *attrib_list);return ((fn)real_symbol("eglCreatePbufferSurface"))(dpy,config,attrib_list);}
EGLSurface eglCreatePixmapSurface(EGLDisplay dpy, EGLConfig config, EGLNativePixmapType pixmap, const EGLint *attrib_list){typedef EGLSurface (*fn)(EGLDisplay dpy, EGLConfig config, EGLNativePixmapType pixmap, const EGLint *attrib_list);return ((fn)real_symbol("eglCreatePixmapSurface"))(dpy,config,pixmap,attrib_list);}
EGLSurface eglCreateWindowSurface(EGLDisplay dpy, EGLConfig config, EGLNativeWindowType win, const EGLint *attrib_list){typedef EGLSurface (*fn)(EGLDisplay dpy, EGLConfig config, EGLNativeWindowType win, const EGLint *attrib_list);return ((fn)real_symbol("eglCreateWindowSurface"))(dpy,config,win,attrib_list);}
EGLBoolean eglDestroyContext(EGLDisplay dpy, EGLContext ctx){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLContext ctx);return ((fn)real_symbol("eglDestroyContext"))(dpy,ctx);}
EGLBoolean eglDestroySurface(EGLDisplay dpy, EGLSurface surface){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSurface surface);return ((fn)real_symbol("eglDestroySurface"))(dpy,surface);}
EGLBoolean eglGetConfigAttrib(EGLDisplay dpy, EGLConfig config, EGLint attribute, EGLint *value){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLConfig config, EGLint attribute, EGLint *value);return ((fn)real_symbol("eglGetConfigAttrib"))(dpy,config,attribute,value);}
EGLBoolean eglGetConfigs(EGLDisplay dpy, EGLConfig *configs, EGLint config_size, EGLint *num_config){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLConfig *configs, EGLint config_size, EGLint *num_config);return ((fn)real_symbol("eglGetConfigs"))(dpy,configs,config_size,num_config);}
EGLDisplay eglGetCurrentDisplay(void){typedef EGLDisplay (*fn)(void);return ((fn)real_symbol("eglGetCurrentDisplay"))();}
EGLSurface eglGetCurrentSurface(EGLint readdraw){typedef EGLSurface (*fn)(EGLint readdraw);return ((fn)real_symbol("eglGetCurrentSurface"))(readdraw);}
EGLint eglGetError(void){typedef EGLint (*fn)(void);return ((fn)real_symbol("eglGetError"))();}
EGLBoolean eglInitialize(EGLDisplay dpy, EGLint *major, EGLint *minor){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLint *major, EGLint *minor);return ((fn)real_symbol("eglInitialize"))(dpy,major,minor);}
EGLBoolean eglMakeCurrent(EGLDisplay dpy, EGLSurface draw, EGLSurface read, EGLContext ctx){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSurface draw, EGLSurface read, EGLContext ctx);EGLBoolean ok=((fn)real_symbol("eglMakeCurrent"))(dpy,draw,read,ctx);
static int reported=0;if(ok && ctx && !reported){reported=1;typedef const unsigned char*(*gs)(unsigned);gs get=(gs)eglGetProcAddress("glGetString");fprintf(stderr,"GB_GPU_RENDERER %s; vendor=%s\n",get(0x1f01),get(0x1f00));}return ok;}
EGLBoolean eglQueryContext(EGLDisplay dpy, EGLContext ctx, EGLint attribute, EGLint *value){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLContext ctx, EGLint attribute, EGLint *value);return ((fn)real_symbol("eglQueryContext"))(dpy,ctx,attribute,value);}
const char *eglQueryString(EGLDisplay dpy, EGLint name){typedef const char *(*fn)(EGLDisplay,EGLint);return ((fn)real_symbol("eglQueryString"))(dpy,name);}
EGLBoolean eglQuerySurface(EGLDisplay dpy,EGLSurface surface,EGLint attribute,EGLint *value){typedef EGLBoolean (*fn)(EGLDisplay,EGLSurface,EGLint,EGLint*);return ((fn)real_symbol("eglQuerySurface"))(dpy,surface,attribute,value);}
EGLBoolean eglSwapBuffers(EGLDisplay dpy, EGLSurface surface){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSurface surface);return ((fn)real_symbol("eglSwapBuffers"))(dpy,surface);}
EGLBoolean eglTerminate(EGLDisplay dpy){typedef EGLBoolean (*fn)(EGLDisplay dpy);return ((fn)real_symbol("eglTerminate"))(dpy);}
EGLBoolean eglWaitGL(void){typedef EGLBoolean (*fn)(void);return ((fn)real_symbol("eglWaitGL"))();}
EGLBoolean eglWaitNative(EGLint engine){typedef EGLBoolean (*fn)(EGLint engine);return ((fn)real_symbol("eglWaitNative"))(engine);}
EGLBoolean eglBindTexImage(EGLDisplay dpy, EGLSurface surface, EGLint buffer){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSurface surface, EGLint buffer);return ((fn)real_symbol("eglBindTexImage"))(dpy,surface,buffer);}
EGLBoolean eglReleaseTexImage(EGLDisplay dpy, EGLSurface surface, EGLint buffer){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSurface surface, EGLint buffer);return ((fn)real_symbol("eglReleaseTexImage"))(dpy,surface,buffer);}
EGLBoolean eglSurfaceAttrib(EGLDisplay dpy, EGLSurface surface, EGLint attribute, EGLint value){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSurface surface, EGLint attribute, EGLint value);return ((fn)real_symbol("eglSurfaceAttrib"))(dpy,surface,attribute,value);}
EGLBoolean eglSwapInterval(EGLDisplay dpy, EGLint interval){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLint interval);return ((fn)real_symbol("eglSwapInterval"))(dpy,interval);}
EGLBoolean eglBindAPI(EGLenum api){typedef EGLBoolean (*fn)(EGLenum api);return ((fn)real_symbol("eglBindAPI"))(api);}
EGLenum eglQueryAPI(void){typedef EGLenum (*fn)(void);return ((fn)real_symbol("eglQueryAPI"))();}
EGLSurface eglCreatePbufferFromClientBuffer(EGLDisplay dpy, EGLenum buftype, EGLClientBuffer buffer, EGLConfig config, const EGLint *attrib_list){typedef EGLSurface (*fn)(EGLDisplay dpy, EGLenum buftype, EGLClientBuffer buffer, EGLConfig config, const EGLint *attrib_list);return ((fn)real_symbol("eglCreatePbufferFromClientBuffer"))(dpy,buftype,buffer,config,attrib_list);}
EGLBoolean eglReleaseThread(void){typedef EGLBoolean (*fn)(void);return ((fn)real_symbol("eglReleaseThread"))();}
EGLBoolean eglWaitClient(void){typedef EGLBoolean (*fn)(void);return ((fn)real_symbol("eglWaitClient"))();}
EGLContext eglGetCurrentContext(void){typedef EGLContext (*fn)(void);return ((fn)real_symbol("eglGetCurrentContext"))();}
EGLSync eglCreateSync(EGLDisplay dpy, EGLenum type, const EGLAttrib *attrib_list){typedef EGLSync (*fn)(EGLDisplay dpy, EGLenum type, const EGLAttrib *attrib_list);return ((fn)real_symbol("eglCreateSync"))(dpy,type,attrib_list);}
EGLBoolean eglDestroySync(EGLDisplay dpy, EGLSync sync){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSync sync);return ((fn)real_symbol("eglDestroySync"))(dpy,sync);}
EGLint eglClientWaitSync(EGLDisplay dpy, EGLSync sync, EGLint flags, EGLTime timeout){typedef EGLint (*fn)(EGLDisplay dpy, EGLSync sync, EGLint flags, EGLTime timeout);return ((fn)real_symbol("eglClientWaitSync"))(dpy,sync,flags,timeout);}
EGLBoolean eglGetSyncAttrib(EGLDisplay dpy, EGLSync sync, EGLint attribute, EGLAttrib *value){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSync sync, EGLint attribute, EGLAttrib *value);return ((fn)real_symbol("eglGetSyncAttrib"))(dpy,sync,attribute,value);}
EGLImage eglCreateImage(EGLDisplay dpy, EGLContext ctx, EGLenum target, EGLClientBuffer buffer, const EGLAttrib *attrib_list){typedef EGLImage (*fn)(EGLDisplay dpy, EGLContext ctx, EGLenum target, EGLClientBuffer buffer, const EGLAttrib *attrib_list);return ((fn)real_symbol("eglCreateImage"))(dpy,ctx,target,buffer,attrib_list);}
EGLBoolean eglDestroyImage(EGLDisplay dpy, EGLImage image){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLImage image);return ((fn)real_symbol("eglDestroyImage"))(dpy,image);}
EGLSurface eglCreatePlatformWindowSurface(EGLDisplay dpy, EGLConfig config, void *native_window, const EGLAttrib *attrib_list){typedef EGLSurface (*fn)(EGLDisplay dpy, EGLConfig config, void *native_window, const EGLAttrib *attrib_list);return ((fn)real_symbol("eglCreatePlatformWindowSurface"))(dpy,config,native_window,attrib_list);}
EGLSurface eglCreatePlatformPixmapSurface(EGLDisplay dpy, EGLConfig config, void *native_pixmap, const EGLAttrib *attrib_list){typedef EGLSurface (*fn)(EGLDisplay dpy, EGLConfig config, void *native_pixmap, const EGLAttrib *attrib_list);return ((fn)real_symbol("eglCreatePlatformPixmapSurface"))(dpy,config,native_pixmap,attrib_list);}
EGLBoolean eglWaitSync(EGLDisplay dpy, EGLSync sync, EGLint flags){typedef EGLBoolean (*fn)(EGLDisplay dpy, EGLSync sync, EGLint flags);return ((fn)real_symbol("eglWaitSync"))(dpy,sync,flags);}
