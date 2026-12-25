#include <windows.h>
#include <GL/gl.h>
#include <string>
#include <map>
#include <vector>
#include <cstdio>
#include <cstdarg>
#include <algorithm>
#include "qcommon/q_shared.h"
#include "rd-common/tr_public.h"
typedef HGLRC (WINAPI* CCA)(HDC,HGLRC,const int*);
static std::string root="Z:/tmp/root/"; static HWND wnd; static HDC dc; static HGLRC rc; static int W=960,H=600; static std::string shot; static LARGE_INTEGER fr,t0;
static std::map<std::string,cvar_t*> cv; static std::vector<std::string> args; static std::map<std::string,xcommand_t> cmds;
static char low(char c){return c=='\\'?'/':tolower(c);} static std::string L(const char*s){std::string r=s;for(auto&c:r)c=low(c);while(!r.empty()&&r[0]=='/')r.erase(0,1);return r;}
static int ms(){LARGE_INTEGER t;QueryPerformanceCounter(&t);return int((t.QuadPart-t0.QuadPart)*1000/fr.QuadPart);}
static void P(int l,const char*f,...){if(!strncmp(f,"Collaps",7)||strstr(f,"stage order")||!strncmp(f,"->",2)||strstr(f,"redefin")||strstr(f,"uniform")||strstr(f,"GL_EXTENSIONS"))return;va_list a;va_start(a,f);vprintf(f,a);va_end(a);fflush(stdout);}
static void E(int l,const char*f,...){va_list a;va_start(a,f);printf("ERROR %d: ",l);vprintf(f,a);va_end(a);printf("\n");fflush(stdout);ExitProcess(3);}
void QDECL Com_Printf(const char*f,...){va_list a;va_start(a,f);vprintf(f,a);va_end(a);} 
static void setv(cvar_t*c,const char*v){c->string=strdup(v);c->value=atof(v);c->integer=atoi(v);c->modified=qtrue;c->modificationCount++;}
static cvar_t* CG(const char*n,const char*v,int f){auto&c=cv[L(n)];if(!c){c=(cvar_t*)calloc(1,sizeof(cvar_t));c->name=strdup(n);c->resetString=strdup(v);setv(c,v);}else if(!c->resetString)c->resetString=strdup(v);c->flags|=f;return c;}
static void CS(const char*n,const char*v){auto&c=cv[L(n)];if(!c){c=(cvar_t*)calloc(1,sizeof(cvar_t));c->name=strdup(n);}setv(c,v);}
struct F{FILE*f;}; static std::vector<FILE*> fh(64);
static long RF(const char*q,void**b){std::string p=root+L(q);FILE*f=fopen(p.c_str(),"rb");if(!f){if(b)*b=0;return -1;}fseek(f,0,2);long n=ftell(f);if(b){fseek(f,0,0);char*m=(char*)malloc(n+1);fread(m,1,n,f);m[n]=0;*b=m;}fclose(f);return n;}
static char** LF(const char*d,const char*x,int*n){std::string p=root+L(d);std::vector<std::string>r;WIN32_FIND_DATAA fd;HANDLE h=FindFirstFileA((p+"/*").c_str(),&fd);if(h!=INVALID_HANDLE_VALUE){do{std::string s=fd.cFileName;size_t e=strlen(x);if(s.size()>=e&&!_stricmp(s.c_str()+s.size()-e,x)&&!(fd.dwFileAttributes&16))r.push_back(s);}while(FindNextFileA(h,&fd));FindClose(h);}std::sort(r.begin(),r.end());*n=(int)r.size();if(r.empty())return 0;char**o=(char**)calloc(r.size()+1,sizeof(char*));for(size_t i=0;i<r.size();i++)o[i]=strdup(r[i].c_str());return o;}
static std::string argl[32];static int argc_;
static window_t WI(const windowDesc_t*d,glconfig_t*g){
 WNDCLASSA wc{};wc.lpfnWndProc=DefWindowProcA;wc.lpszClassName="h";wc.style=CS_OWNDC;RegisterClassA(&wc);RECT r{0,0,W,H};AdjustWindowRect(&r,WS_POPUP,0);
 wnd=CreateWindowA("h","h",WS_POPUP|WS_VISIBLE,0,0,W,H,0,0,0,0);dc=GetDC(wnd);PIXELFORMATDESCRIPTOR pf{sizeof(pf),1,PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER,0,32};pf.cDepthBits=24;pf.cStencilBits=8;pf.cAlphaBits=8;
 SetPixelFormat(dc,ChoosePixelFormat(dc,&pf),&pf);HGLRC t=wglCreateContext(dc);wglMakeCurrent(dc,t);CCA c=(CCA)wglGetProcAddress("wglCreateContextAttribsARB");
 int at[]={0x2091,d->gl.majorVersion,0x2092,d->gl.minorVersion,0x9126,d->gl.profile==GLPROFILE_CORE?1:2,0};rc=c&&d->gl.majorVersion?c(dc,0,at):t;if(!rc){printf("ctx fail\n");rc=t;}wglMakeCurrent(dc,rc);
 g->vidWidth=W;g->vidHeight=H;g->colorBits=32;g->depthBits=24;g->stencilBits=8;g->isFullscreen=qfalse;g->maxActiveTextures=32;window_t w{};w.handle=wnd;w.api=d->api;printf("ctx rc %p t %p cur %p err %x create %u\n",rc,t,wglGetCurrentContext(),glGetError(),((GLuint(APIENTRY*)(GLenum))wglGetProcAddress("glCreateShader"))(0x8B31));printf("GL %s | %s\n",glGetString(GL_VERSION),glGetString(GL_RENDERER));return w;}
static void PR(const window_t*){ if(!shot.empty()){std::vector<unsigned char>b(W*H*3);glReadBuffer(GL_BACK);glPixelStorei(GL_PACK_ALIGNMENT,1);glReadPixels(0,0,W,H,GL_RGB,GL_UNSIGNED_BYTE,b.data());FILE*f=fopen(shot.c_str(),"wb");fprintf(f,"P6\n%d %d\n255\n",W,H);for(int y=H-1;y>=0;y--)fwrite(&b[y*W*3],1,W*3,f);fclose(f);printf("shot %s %dms\n",shot.c_str(),ms());fflush(stdout);shot.clear();} SwapBuffers(dc);}
static void* PA(const char*n){static HMODULE m=LoadLibraryA("opengl32.dll");void*p=(void*)wglGetProcAddress(n);if(!p||p==(void*)-1)p=(void*)GetProcAddress(m,n);return p;}
static qboolean XS(const char*e){typedef const GLubyte*(APIENTRY*GS)(GLenum,GLuint);static GS gs=(GS)wglGetProcAddress("glGetStringi");GLint n=0;glGetIntegerv(0x821D,&n);for(int i=0;i<n;i++)if(!strcmp((const char*)gs(GL_EXTENSIONS,i),e))return qtrue;return qfalse;}
static CMiniHeap*MH(){static char m[64]{};struct X{char*a,*b;int s;}*x=(X*)m;if(!x->a){x->s=16<<20;x->a=x->b=(char*)malloc(x->s);}return(CMiniHeap*)x;}
static void AV(vec3_t a,vec3_t*x){float y=a[1]*M_PI/180,p=a[0]*M_PI/180,sy=sin(y),cy=cos(y),sp=sin(p),cp=cos(p);x[0][0]=cp*cy;x[0][1]=cp*sy;x[0][2]=-sp;x[1][0]=-sy;x[1][1]=cy;x[1][2]=0;x[2][0]=sp*cy;x[2][1]=sp*sy;x[2][2]=cp;}
static int g_dt=16;static float g_vel[3];static refexport_t*re; IGhoul2InfoArray& _TheGhoul2InfoArray(){return re->TheGhoul2InfoArray();} IGhoul2InfoArray& TheGameGhoul2InfoArray(){return re->TheGhoul2InfoArray();}
static LONG WINAPI UE(EXCEPTION_POINTERS*e){HMODULE m=0;GetModuleHandleExA(6,(LPCSTR)e->ExceptionRecord->ExceptionAddress,&m);char n[260]{};GetModuleFileNameA(m,n,260);printf("CRASH %lx at %s+%llx\n",e->ExceptionRecord->ExceptionCode,n,(unsigned long long)((char*)e->ExceptionRecord->ExceptionAddress-(char*)m));
 CONTEXT c=*e->ContextRecord;if(!c.Rip){c.Rip=*(DWORD64*)c.Rsp;c.Rsp+=8;} HMODULE dm=GetModuleHandleA("new.dll"),wm=GetModuleHandleA("ref.dll");printf("dll base %p %p exe %p\n",dm,wm,GetModuleHandleA(0));m=dm?dm:wm;for(int i=0;i<14;i++){DWORD64 b;auto f=RtlLookupFunctionEntry(c.Rip,&b,0);if(!f)break;void*h;DWORD64 fr;RtlVirtualUnwind(0,b,c.Rip,f,&c,&h,&fr,0);printf("  +%llx (%llx)\n",(unsigned long long)(c.Rip-(DWORD64)m),(unsigned long long)c.Rip);if(!c.Rip)break;}fflush(stdout);ExitProcess(4);return 0;}
int main(int ac,char**av){ // h dll script
 SetUnhandledExceptionFilter(UE);QueryPerformanceFrequency(&fr);QueryPerformanceCounter(&t0);
 refimport_t ri{};ri.Printf=P;ri.Error=(decltype(ri.Error))E;ri.Milliseconds=ms;ri.Hunk_ClearToMark=[](){};
 ri.Z_Malloc=[](const int s,const memtag_t,const qboolean,const int)->void*{size_t*p=(size_t*)calloc(1,(size_t)s+32);p[0]=s;return (char*)p+32;};
 ri.Z_Free=[](void*p)->int{if(p)free((char*)p-32);return 0;};ri.Z_MemSize=[](memtag_t)->int{return 0;};ri.Z_MorphMallocTag=[](void*,memtag_t){};
 ri.Cmd_ExecuteString=[](const char*){};ri.Cmd_Argc=[]()->int{return argc_;};ri.Cmd_Argv=[](int i)->char*{return i<argc_?(char*)argl[i].c_str():(char*)"";};ri.Cmd_ArgsBuffer=[](char*b,int){*b=0;};
 ri.Cmd_AddCommand=[](const char*n,xcommand_t f){cmds[L(n)]=f;};ri.Cmd_RemoveCommand=[](const char*){};ri.Cvar_Set=CS;ri.Cvar_Get=CG;ri.Cvar_SetValue=[](const char*n,float v){char b[64];sprintf(b,"%g",v);CS(n,b);};
 ri.Cvar_CheckRange=[](cvar_t*,float,float,qboolean){};ri.Cvar_VariableStringBuffer=[](const char*n,char*b,int s){auto c=cv[L(n)];Q_strncpyz(b,c?c->string:"",s);};ri.Cvar_VariableString=[](const char*n)->char*{auto c=cv[L(n)];return c?c->string:(char*)"";};
 ri.Cvar_VariableValue=[](const char*n)->float{auto c=cv[L(n)];return c?c->value:0;};ri.Cvar_VariableIntegerValue=[](const char*n)->int{auto c=cv[L(n)];return c?c->integer:0;};
 ri.LowPhysicalMemory=[]()->qboolean{return qfalse;};ri.SE_GetString=[](const char*s)->const char*{return s;};ri.FS_FreeFile=[](void*b){free(b);};ri.FS_FreeFileList=[](char**l){if(l){for(char**p=l;*p;p++)free(*p);free(l);}};
 ri.FS_Read=[](void*b,int n,fileHandle_t f)->int{return (int)fread(b,1,n,fh[f]);};ri.FS_ReadFile=RF;ri.FS_FCloseFile=[](fileHandle_t f){if(f&&fh[f]){fclose(fh[f]);fh[f]=0;}};
 ri.FS_FOpenFileRead=[](const char*q,fileHandle_t*h,qboolean)->long{std::string p=root+L(q);FILE*f=fopen(p.c_str(),"rb");if(!f){if(h)*h=0;return -1;}fseek(f,0,2);long n=ftell(f);fseek(f,0,0);if(!h){fclose(f);return n;}for(int i=1;i<64;i++)if(!fh[i]){fh[i]=f;*h=i;return n;}return -1;};
 ri.FS_FOpenFileWrite=[](const char*,qboolean)->fileHandle_t{return 0;};ri.FS_FOpenFileByMode=[](const char*,fileHandle_t*f,fsMode_t)->int{*f=0;return -1;};ri.FS_FileExists=[](const char*q)->qboolean{return RF(q,0)>=0?qtrue:qfalse;};ri.FS_FileIsInPAK=[](const char*q)->int{return RF(q,0)>=0?1:-1;};
 ri.FS_ListFiles=LF;ri.FS_Write=[](const void*,int n,fileHandle_t)->int{return n;};ri.FS_WriteFile=[](const char*q,const void*b,int n){printf("write %s %d\n",q,n);};
 ri.CM_CullWorldBox=[](const cplane_t*,const vec3pair_t)->bool{return false;};ri.CM_ClusterPVS=[](int)->byte*{static byte b[65536];memset(b,255,sizeof b);return b;};ri.CM_PointContents=[](const vec3_t,clipHandle_t)->int{return 0;};ri.S_RestartMusic=[](){};ri.SND_RegisterAudio_LevelLoadEnd=[](qboolean)->qboolean{return qfalse;};
 ri.CIN_RunCinematic=[](int)->e_status{return FMV_EOF;};ri.CIN_PlayCinematic=[](const char*,int,int,int,int,int,const char*)->int{return -1;};ri.CIN_UploadCinematic=[](int){};
 ri.WIN_Init=WI;ri.WIN_SetGamma=[](const glconfig_t*,byte*,byte*,byte*){};ri.WIN_Present=PR;ri.WIN_Shutdown=[](){wglMakeCurrent(0,0);wglDeleteContext(rc);ReleaseDC(wnd,dc);DestroyWindow(wnd);};ri.GL_GetProcAddress=PA;ri.GL_ExtensionSupported=XS;ri.GetG2VertSpaceServer=MH;
 static const void*pd=0;static size_t pds=0;ri.PD_Store=[](const char*n,const void*d,size_t z)->bool{pd=d;pds=z;printf("PD_Store %s %llu, slots %d free of ?\n",n,(unsigned long long)z,*(const int*)d);return true;};ri.PD_Load=[](const char*,size_t*z)->const void*{const void*d=pd;*z=pds;pd=0;return d;};
 ri.SV_Trace=[](trace_t*r,const vec3_t s,const vec3_t,const vec3_t,const vec3_t e,int,int,EG2_Collision,int){memset(r,0,sizeof*r);r->fraction=1;VectorCopy(e,r->endpos);static std::vector<unsigned short> hh;static int hn;static float hp[5];if(!hn){FILE*q=fopen("Z:\\tmp\\tat\\tatooine.hit","rb");int hd[2];fread(hd,4,2,q);fread(&hn,4,1,q);fread(hp,4,5,q);hh.resize(hn*hn);fread(hh.data(),2,hn*hn,q);fclose(q);printf("ground %d %g %g %g %g %g\n",hn,hp[0],hp[1],hp[2],hp[3],hp[4]);}
float gx=(e[0]-hp[0])/hp[2],gy=(e[1]-hp[1])/hp[2];int ix=std::min(hn-2,std::max(0,(int)gx)),iy=std::min(hn-2,std::max(0,(int)gy));gx-=ix;gy-=iy;auto H=[&](int a,int b){return hh[(iy+b)*hn+ix+a]*hp[4]+hp[3];};float gz=(H(0,0)*(1-gx)+H(1,0)*gx)*(1-gy)+(H(0,1)*(1-gx)+H(1,1)*gx)*gy;if(s[2]>gz&&e[2]<gz){r->fraction=(s[2]-gz)/(s[2]-e[2]);r->endpos[2]=gz;}};ri.SV_PointContents=[](const vec3_t,clipHandle_t)->int{return 0;};
 ri.CM_DeleteCachedMap=[](qboolean)->qboolean{return qtrue;};ri.CL_IsRunningInGameCinematic=[]()->qboolean{return qfalse;};static void*nul=0;static qboolean qf=qfalse;ri.gpvCachedMapDiskImage=[]()->void*{return 0;};ri.gsCachedMapDiskImage=[]()->char*{static char b[64]{};return b;};ri.gbUsingCachedMapDataRightNow=[]()->qboolean*{return &qf;};ri.gbAlreadyDoingLoad=[]()->qboolean*{static qboolean q=qfalse;return &q;};ri.com_frameTime=ms;ri.CL_WriteAVIVideoFrame=[](const byte*,int){};
 FILE*sc=fopen(av[2],"r");char line[1024];HMODULE dll=LoadLibraryA(av[1]);if(!dll){printf("dll %lu\n",GetLastError());return 1;}auto gr=(GetRefAPI_t)GetProcAddress(dll,"GetRefAPI");re=gr(REF_API_VERSION,&ri);if(!re){printf("api\n");return 2;}
 static vec3_t g_po[8],g_pd[8];static int g_has=0;glconfig_t gc{};int time=5000;struct M{std::string p,skn;CGhoul2Info_v g;vec3_t o;float yaw;qhandle_t sk=0;};struct Lt{vec3_t o;float r;vec3_t c;};struct Sab{vec3_t o,d;float len;std::string col,st;vec3_t ax;float sw;};std::vector<M*>ms_;std::vector<Lt>lt;std::vector<Sab>sb;vec3_t eye{},ang{};float fov=80;
 std::string map;
 while(fgets(line,1024,sc)){argc_=0;char*t=strtok(line," \r\n");while(t){argl[argc_++]=t;t=strtok(0," \r\n");}if(!argc_||argl[0][0]=='#')continue;std::string c=argl[0];auto f=[&](int i){return(float)atof(argl[i].c_str());};
  if(c=="size"){W=f(1);H=f(2);}else if(c=="set"){CS(argl[1].c_str(),argc_>2?argl[2].c_str():"");}
  else if(c=="map"){map=argl[1];CS("mapname",map.c_str());re->RegisterMedia_LevelLoadBegin(map.c_str(),eForceReload_NOTHING,qfalse);re->BeginRegistration(&gc);re->LoadWorld(("maps/"+map+".bsp").c_str());re->EndRegistration();printf("loaded %d ms\n",ms());}
  else if(c=="vel"){g_vel[0]=f(1);g_vel[1]=f(2);g_vel[2]=f(3);}else if(c=="g2"){auto m=new M;m->o[0]=f(3);m->o[1]=f(4);m->o[2]=f(5);m->yaw=f(6);std::string p="models/players/"+argl[1];qhandle_t h=re->G2API_PrecacheGhoul2Model((p+"/model.glm").c_str());qhandle_t s=re->RegisterSkin((p+"/model_"+argl[2]+".skin").c_str());int r=re->G2API_InitGhoul2Model(m->g,(p+"/model.glm").c_str(),h,s,0,0,0);printf("g2 %d h%d s%d size %d\n",r,h,s,m->g.size());if(m->g.size()){qhandle_t ml[4]{h};re->G2API_SetSkin(&m->g[0],s,s);int fr0=argc_>7?f(7):0;re->G2API_SetBoneAnim(&m->g[0],"model_root",fr0,fr0+1,BONE_ANIM_OVERRIDE_LOOP,0.0001f,time,-1,-1);}m->p=p;m->skn=argl[2];m->sk=s;m->g[0].mCustomSkin=s;ms_.push_back(m);}
  else if(c=="pose"){auto m=ms_[(int)f(1)];m->o[0]=f(2);m->o[1]=f(3);m->o[2]=f(4);m->yaw=f(5);int fr=(int)f(6);re->G2API_SetBoneAnim(&m->g[0],"model_root",fr,fr+1,BONE_ANIM_OVERRIDE_FREEZE,0.0001f,time,(float)fr,-1);}
  else if(c=="bang"){auto m=ms_[(int)f(1)];vec3_t an={f(3),f(4),f(5)};re->G2API_SetBoneAngles(&m->g[0],argl[2].c_str(),an,BONE_ANGLES_POSTMULT,POSITIVE_X,NEGATIVE_Y,NEGATIVE_Z,0,0,0);}
  else if(c=="swd"){Sab&s=sb[(int)f(1)];VectorCopy(s.o,g_po[(int)f(1)]);VectorCopy(s.d,g_pd[(int)f(1)]);for(int i=0;i<3;i++){s.o[i]=f(2+i);s.d[i]=f(5+i);}VectorNormalize(s.d);s.len=f(8);s.sw=0;g_has=1;}
  else if(c=="light"){Lt l;for(int i=0;i<3;i++){l.o[i]=f(1+i);l.c[i]=f(5+i);}l.r=f(4);lt.push_back(l);}
  else if(c=="saber"){Sab s;for(int i=0;i<3;i++){s.o[i]=f(1+i);s.d[i]=f(4+i);}VectorNormalize(s.d);s.len=f(7);s.col=argl[8];s.st=argc_>9?argl[9]:"ep3";s.sw=0;if(argc_>13){for(int i=0;i<3;i++)s.ax[i]=f(10+i);VectorNormalize(s.ax);s.sw=f(13)*M_PI/180;}sb.push_back(s);}
  else if(c=="clear"){ms_.clear();lt.clear();sb.clear();}
  else if(c=="cam"){for(int i=0;i<3;i++)eye[i]=f(1+i);ang[0]=f(4);ang[1]=f(5);ang[2]=0;if(argc_>6)fov=f(6);}
  else if(c=="cmd"){for(int i=1;i<argc_;i++)argl[i-1]=argl[i];argc_--;auto k=cmds.find(L(argl[0].c_str()));if(k!=cmds.end())k->second();}
  else if(c=="probe"){vec3_t a,d,l;vec3_t p{f(1),f(2),f(3)};re->GetLighting(p,a,d,l);printf("light %g %g %g: amb %g %g %g dir %g %g %g\n",p[0],p[1],p[2],a[0],a[1],a[2],d[0],d[1],d[2]);}
  else if(c=="shutdown"){ms_.clear();re->Shutdown(qfalse,qfalse);printf("shutdown ok\n");}
  else if(c=="switch"){ // what vid_restart does with another cl_renderer: the handles of the game stay
    for(auto m:ms_)printf("before: handle %d models %d\n",*(int*)&m->g,m->g.size());
    re->Shutdown(qtrue,qtrue);cmds.clear();re=0;FreeLibrary(dll);printf("still loaded: new %p orig %p van %p\n",GetModuleHandleA("new.dll"),GetModuleHandleA("orig.dll"),GetModuleHandleA("van.dll"));dll=LoadLibraryA(argl[1].c_str());if(!dll){printf("dll %lu\n",GetLastError());return 1;}re=((GetRefAPI_t)GetProcAddress(dll,"GetRefAPI"))(REF_API_VERSION,&ri);
    re->RegisterMedia_LevelLoadBegin(map.c_str(),eForceReload_NOTHING,qfalse);re->BeginRegistration(&gc);printf("switched to %s\n",argl[1].c_str());
    re->LoadWorld(("maps/"+map+".bsp").c_str());for(auto m:ms_){qhandle_t h=re->G2API_PrecacheGhoul2Model((m->p+"/model.glm").c_str());m->sk=re->RegisterSkin((m->p+"/model_"+m->skn+".skin").c_str());printf("after: handle %d valid %d models %d file %s\n",*(int*)&m->g,(int)re->TheGhoul2InfoArray().IsValid(*(int*)&m->g),m->g.size(),m->g.size()?m->g[0].mFileName:"-");if(m->g.size()){m->g[0].mModel=h;m->g[0].mCustomSkin=m->sk;re->G2API_SetSkin(&m->g[0],m->sk,m->sk);}}re->EndRegistration();}
  else if(c=="churn"){int n=f(1);for(int k=0;k<n;k++){CGhoul2Info_v t;t.resize(1);if(k==n-1)printf("churn last handle %d\n",*(int*)&t);}}
  else if(c=="dt"){g_dt=(int)f(1);}
  else if(c=="frames"||c=="shot"){int n=c=="shot"?(argc_>2?f(2):1):f(1);vec3_t mv{};float ya=0;if(argc_>5){for(int i=0;i<3;i++)mv[i]=f(3+i);if(argc_>6)ya=f(6);}for(int k=0;k<n;k++){if(c=="shot"&&k==n-1)shot=argl[1];time+=g_dt;for(int i=0;i<3;i++)eye[i]+=mv[i];ang[1]+=ya;
    re->BeginFrame(STEREO_CENTER);re->ClearScene();
    for(auto m:ms_){refEntity_t e{};e.reType=RT_MODEL;e.ghoul2=&m->g;e.customSkin=m->sk;{vec3_t q;for(int z=0;z<3;z++)q[z]=m->o[z]+g_vel[z]*(time-5000)*.001f;VectorCopy(q,e.origin);VectorCopy(q,e.oldorigin);VectorCopy(q,e.lightingOrigin);}vec3_t a{0,m->yaw,0};AV(a,e.axis);e.radius=80;e.modelScale[0]=e.modelScale[1]=e.modelScale[2]=0;e.shaderRGBA[0]=e.shaderRGBA[1]=e.shaderRGBA[2]=e.shaderRGBA[3]=255;re->G2API_SetTime(time,0);re->G2API_SetTime(time,1);re->AddRefEntityToScene(&e);}
    int sn=0;for(auto&s:sb){sn++;auto rot=[&](float an){vec3_t v,cr;VectorCopy(s.d,v);CrossProduct(s.ax,v,cr);float dt=DotProduct(s.ax,v),c=cos(an),q=sin(an);for(int i=0;i<3;i++)s.d[i]=v[i]*c+cr[i]*q+s.ax[i]*dt*(1-c);VectorNormalize(s.d);};
      vec3_t was;VectorCopy(s.d,was);if(s.sw)rot(s.sw);
      static const std::map<std::string,std::string> dir{{"jka","gfx/effects/sabers/"},{"ep1","gfx/effects/sabers_ep1/"},{"ep2","gfx/effects/sabers_ep2/"},{"ep3","gfx/effects/sabers_ep3/"},{"rotj","gfx/effects/sabers_rotj/"},{"tfa","gfx/effects/sabers_tfa/"},{"tcw","gfx/effects/sabers_tcw/"},{"maul","gfx/effects/sabers_maul/"},{"rebels","gfx/effects/sabers_rebels/"}};
      std::string core=s.st=="anh"?"SFX_Sabers/saber_blade":s.st=="ot"?"gfx/effects/sabers_ot/ot_saberCore":s.st=="kylo"?"gfx/effects/sabers_tfa/red_unstable_line":dir.at(s.st)+(s.st=="ep3"||s.st=="tfa"||s.st=="jka"||s.st=="tcw"||s.st=="maul"||s.st=="rebels"?s.col:"rgb")+"_line";
      float gc=s.st=="ep1"?1.4f:s.st=="ep2"?1.3f:s.st=="ep3"?.85f:s.st=="anh"?1.15f:s.st=="ot"?.5f:s.st=="rotj"?.7f:1;
      for(int pass=0;pass<2;pass++){const float*d=pass?was:s.d;refEntity_t e{};e.reType=RT_SABER_GLOW;VectorCopy(s.o,e.origin);VectorCopy(d,e.axis[0]);e.saberLength=s.len-2;e.radius=5;e.customShader=re->RegisterShader(("gfx/effects/sabers/"+s.col+"_glow").c_str());for(int i=0;i<4;i++)e.shaderRGBA[i]=255;re->AddRefEntityToScene(&e);
      refEntity_t b{};b.reType=RT_LINE;VectorMA(s.o,s.len,d,b.origin);VectorMA(s.o,-1,d,b.oldorigin);b.customShader=re->RegisterShader(core.c_str());b.radius=1.2f*gc+sn*.001f;for(int i=0;i<4;i++)b.shaderRGBA[i]=255;re->AddRefEntityToScene(&b);if(s.st=="jka"||s.st=="tcw"||s.st=="maul"||s.st=="rebels")break;}
      if(g_has&&sn<=2){vec3_t ta,tb;VectorMA(s.o,s.len,s.d,ta);VectorMA(g_po[sn-1],s.len,g_pd[sn-1],tb);float mvd=Distance(ta,tb);int st=0;for(int q=1;q<=st;q++){float u=.62f*q/(st+1);vec3_t oo,dd;for(int i=0;i<3;i++){oo[i]=s.o[i]+(g_po[sn-1][i]-s.o[i])*u;dd[i]=s.d[i]+(g_pd[sn-1][i]-s.d[i])*u;}VectorNormalize(dd);refEntity_t b{};b.reType=RT_LINE;VectorMA(oo,s.len,dd,b.origin);VectorMA(oo,-1,dd,b.oldorigin);b.customShader=re->RegisterShader(core.c_str());b.radius=1.0f*gc+q*.001f;int v=(int)(fmin(46.f,150.f/st)*(1-.7f*u));for(int i=0;i<4;i++)b.shaderRGBA[i]=v;re->AddRefEntityToScene(&b);}}
      vec3_t col{.2f,.4f,1};if(s.col=="red")VectorSet(col,1,.2f,.2f);if(s.col=="green")VectorSet(col,.2f,1,.2f);vec3_t mid;VectorMA(s.o,s.len*.5f,s.d,mid);re->AddLightToScene(mid,s.len*1.4f,col[0]*.66f,col[1]*.66f,col[2]*.66f);}
    for(auto&l:lt)re->AddLightToScene(l.o,l.r,l.c[0],l.c[1],l.c[2]);
    refdef_t rd{};rd.width=W;rd.height=H;rd.fov_x=fov;rd.fov_y=atan(tan(fov*M_PI/360)*H/W)*360/M_PI;VectorCopy(eye,rd.vieworg);VectorCopy(ang,rd.viewangles);AV(ang,rd.viewaxis);rd.time=time;re->RenderScene(&rd);int a,b;re->EndFrame(&a,&b);}printf("%s done %d ms\n",c.c_str(),ms());fflush(stdout);}
 }
 fflush(stdout);TerminateProcess(GetCurrentProcess(),0);}
