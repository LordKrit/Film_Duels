#include "../cgame/cg_local.h"
#include "g_local.h"
#include "b_local.h"
#include "g_functions.h"
#include "wp_saber.h"
#include "bg_local.h"
#include "../cgame/cg_media.h"
#include "md_filmduel.h"
#include <vector>
#include <cstdio>
#include <string>
#include <cmath>
#include <memory>
// ---- the few engine parts that md_filmduel.cpp needs
gentity_t g_entities[MAX_GENTITIES]; level_locals_t level; game_import_t gi; game_export_t globals; cg_t cg; cvar_t* g_SerenityJediEngineMode; int g_saberFlashTime; vec3_t g_saberFlashPos; bool in_camera=false;
#undef ANIM_VARIANT
static std::vector<std::string> names; stringID_table_t animTable[MAX_ANIMATIONS+1];
static FILE* lg; static int trouble=0;
struct Arr:IGhoul2InfoArray{g2vec<CGhoul2Info> v[64];int n=1;
 int New()override{return n++;} void Delete(int)override{} bool IsValid(int h)const override{return h>0&&h<n;} g2vec<CGhoul2Info>&Get(int h)override{return v[h];} const g2vec<CGhoul2Info>&Get(int h)const override{return v[h];}} arr;
IGhoul2InfoArray& TheGameGhoul2InfoArray(){return arr;}
struct Anim{int first=0;float at=0,speed=0;int time=0,blend=0;} an[8];
static int entOf(CGhoul2Info*g){for(int i=0;i<8;i++)if(g_entities[i].inuse&&g_entities[i].ghoul2.size()&&&g_entities[i].ghoul2[0]==g)return i;return -1;}
static int B=0;static int disarmed=0;cvar_t* g_spskill;static int kills[4],hitsOn[4];
void SabBeh_SaberShouldBeDisarmedBlocker(gentity_t*e,int){disarmed++;fprintf(lg,"X %d %d\n",level.time,e->s.number-B);}
void G_StartStasisEffect_FORCE_LEVEL_1(const gentity_t*,int,int,float,int){}
static qboolean setBone(CGhoul2Info*g,const int b,const int s,const int e,const int fl,const float sp,const int t,const float at,const int bl){int i=entOf(g);if(i>=0&&b==0){an[i]={s,at,sp,t,bl};fprintf(lg,"A %d %d %.1f %.3f %d\n",i-B,level.time,at,sp,bl);if(at<s||at>=e){printf("BAD frame %f of %d..%d\n",at,s,e);trouble++;}}return qtrue;}
void G_AddEvent(gentity_t*,int,int){} void CGCam_Shake(float,int){} void G_SetOrigin(gentity_t*,const vec3_t){} void ChangeWeapon(const gentity_t*,int){}
void G_PlayEffect(const char*n,const vec3_t p){fprintf(lg,"F %d %s %.1f %.1f %.1f\n",level.time,n,p[0],p[1],p[2]);} int G_SoundIndex(const char*){return 0;} void G_SoundOnEnt(const gentity_t*,soundChannel_t,const char*){} void G_Sound(const gentity_t*,int){}
qboolean PM_InKnockDown(const playerState_t*){return qfalse;} qboolean PM_InRoll(const playerState_t*){return qfalse;} qboolean PM_SaberInStart(int m){return (qboolean)(m==LS_S_T2B);} qboolean PM_SaberInAttack(int m){return qfalse;}
void SetClientViewAngle(gentity_t*e,vec3_t a){VectorCopy(a,e->client->ps.viewangles);} void WP_BlockPointsDrain(const gentity_t*e,int f){e->client->ps.blockPoints-=f;if(e->client->ps.blockPoints<0)e->client->ps.blockPoints=0;}
void PlayerStateToEntityState(playerState_t*,entityState_t*){} static int stag=0; void G_Stagger(gentity_t*e){stag++;fprintf(lg,"G %d %d\n",level.time,e->s.number-B);}
void G_Damage(gentity_t*t,gentity_t*,gentity_t*a,const vec3_t,const vec3_t,int d,int,int m,int){t->health-=d;hitsOn[t->s.number-B]++;if(t->health<=0)kills[t->s.number-B]++;fprintf(lg,"D %d %d %d %d\n",level.time,t->s.number-B,d,m);if(t->health<=0)t->health=0;}
static cvar_t cv[32];static int cn=0; static cvar_t* cvarf(const char*n,const char*v,int){for(int i=0;i<cn;i++)if(!strcmp(cv[i].name,n))return&cv[i];cvar_t*c=&cv[cn++];c->name=_strdup(n);c->string=_strdup(v);c->value=atof(v);c->integer=atoi(v);return c;}
static int rd(const char*n,void**b){std::string p=std::string("Z:/tmp/duel/out/")+n;FILE*f=fopen(p.c_str(),"rb");if(!f)return -1;fseek(f,0,2);int l=ftell(f);rewind(f);char*q=(char*)malloc(l+1);fread(q,1,l,f);q[l]=0;fclose(f);*b=q;return l;}
static void pr(const char*f,...){va_list a;va_start(a,f);vprintf(f,a);va_end(a);}
static void trc(trace_t*t,const vec3_t a,const vec3_t,const vec3_t,const vec3_t b,int,int,EG2_Collision,int){memset(t,0,sizeof*t);t->fraction=1;VectorCopy(b,t->endpos);if(b[2]<a[2]-10){float z=24;t->fraction=(a[2]-z)/(a[2]-b[2]);t->endpos[2]=z;if(t->fraction>1||t->fraction<0)t->fraction=1;}}

void G_SetOriginX(){} 
qboolean WP_SaberStyleValidForSaber(const gentity_t*,int){return qtrue;} qboolean WP_UseFirstValidSaberStyle(const gentity_t*,int*){return qtrue;} void WP_SetSaberEntModelSkin(const gentity_t*,gentity_t*){}
void WP_RemoveSaber(gentity_t*e,int){memset(&e->client->ps.saber[0],0,sizeof e->client->ps.saber[0]);}
void WP_SetSaber(gentity_t*e,int,const char*n){auto&s=e->client->ps.saber[0];s.numBlades=1;s.type=!strcmp(n,"single_maul")?SABER_SINGLE_MAUL:SABER_SINGLE;s.blade[0].active=qtrue;s.blade[0].length=36;fprintf(lg,"B %d %d %s\n",level.time,e->s.number-B,n);}
char*G_NewString(const char*a){return _strdup(a);}
static const struct{const char*n,*m;int blades;}who[]={{"mace","models/players/macewindu/model.glm",1},{"sidious","models/players/palpatine/model.glm",1},{"dooku","models/players/dooku/model.glm",1},{"anakin","models/players/anakin/model.glm",1},{"obiwan","models/players/obiwan_ep3/model.glm",1},{"obi1","models/players/obiwan_ep1/model.glm",1},{"quigon","models/players/quigon/model.glm",1},{"maul","models/players/darthmaul/model.glm",2},{"mauls","models/players/darthmaul/model.glm",1},{"vader","models/players/vader_kenobi/model.glm",1},{"luke","models/players/luke_rotj/model.glm",1}};
static char* gla(CGhoul2Info*g){return strstr(g->mFileName,"maul")||strstr(g->mFileName,"Maul")?(char*)"models/players/_humanoid/pal_f9":(char*)"models/players/_humanoid/_humanoid";}
static FILE* gf_=0;static int fop(const char*n,fileHandle_t*h,fsMode_t){const char*p=getenv("PALF");gf_=fopen(strstr(n,"pal_f9")&&p?p:"","rb");*h=gf_?1:0;if(!gf_)return -1;fseek(gf_,0,2);int l=ftell(gf_);fseek(gf_,0,0);return l;}static int frd(void*b,int n,fileHandle_t){return (int)fread(b,1,n,gf_);}static void fcl(fileHandle_t){if(gf_)fclose(gf_);}
// sim2 seed secs log damage enginemode skill player(-1 none,0,1,2) a b [c]
int main(int c,char**v){
 int seed=atoi(v[1]),secs=atoi(v[2]),pl=atoi(v[7]),n=c-8;B=pl<0;if(B)g_entities[0].client=(gclient_t*)calloc(1,sizeof(gclient_t));lg=fopen(v[3],"w");srand(seed);for(int i=0;i<seed*7;i++)Q_irand(0,9);
 // the player is entity 0: he comes first in the list
 int ord[3]={0,1,2};if(pl>0){ord[0]=pl;for(int i=1,k=0;i<n;i++,k++){if(k==pl)k++;ord[i]=k;}}
 int at[3];for(int i=0;i<n;i++)at[ord[i]]=i;
 globals.num_entities=n+B;level.time=1000;gi.cvar=cvarf;gi.FS_FOpenFile=(decltype(gi.FS_FOpenFile))fop;gi.FS_Read=(decltype(gi.FS_Read))frd;gi.FS_FCloseFile=(decltype(gi.FS_FCloseFile))fcl;gi.FS_ReadFile=(decltype(gi.FS_ReadFile))rd;gi.FS_FreeFile=(decltype(gi.FS_FreeFile))+[](void*p){free(p);};gi.Printf=(decltype(gi.Printf))pr;gi.trace=(decltype(gi.trace))trc;gi.linkentity=(decltype(gi.linkentity))+[](gentity_t*){};gi.G2API_SetAnimIndex=(decltype(gi.G2API_SetAnimIndex))+[](CGhoul2Info*,int)->qboolean{return qtrue;};gi.G2API_SetBoneAnimIndex=(decltype(gi.G2API_SetBoneAnimIndex))setBone;gi.G2API_GetGLAName=(decltype(gi.G2API_GetGLAName))gla;
 cvarf("g_filmCombat","1",0);cvarf("g_filmDamage",v[4],0);static cvar_t em;em.integer=atoi(v[5]);g_SerenityJediEngineMode=&em;static cvar_t sk;sk.integer=atoi(v[6]);g_spskill=&sk;cvarf("g_filmRest","1.5",0);cvarf("g_filmDebug","1",0);
 level.numKnownAnimFileSets=1;auto&set=level.knownAnimFileSets[0];FILE*f=fopen("Z:/tmp/duel/out/models/players/_humanoid/animation.cfg","rb");char line[512];int id=0;while(fgets(line,512,f)){char m[128];int a,b,l,s;if(sscanf(line,"%127s %d %d %d %d",m,&a,&b,&l,&s)==5&&(strstr(m,"FILMDUEL")||strstr(m,"BOTH_STRIKES_")||strstr(m,"_ONE")||strstr(m,"_TWO"))){animTable[id].name=_strdup(m);animTable[id].id=id;set.animations[id].firstFrame=a;set.animations[id].numFrames=b;id++;}}
 {bool have=false;for(int i=0;i<id;i++)have|=!strcmp(animTable[i].name,"BOTH_MAKASHI_ONE");if(!have){int base=400000;for(const char*q:{"BOTH_MAKASHI_ONE","BOTH_MAKASHI_TWO","BOTH_DJEMSO_ONE","BOTH_DJEMSO_TWO","BOTH_SORESU_ONE","BOTH_SORESU_TWO","BOTH_MAULSTAFF_ONE","BOTH_MAULSTAFF_TWO","BOTH_MAULBROKEN_ONE","BOTH_MAULBROKEN_TWO"}){animTable[id].name=_strdup(q);animTable[id].id=id;set.animations[id].firstFrame=base;set.animations[id].numFrames=16435;base+=16435;id++;}}}animTable[id].name=nullptr;
 for(int i=0;i<n;i++){int r=ord[i];gentity_t*e=&g_entities[B+i];e->inuse=qtrue;e->s.number=B+i;{float q=!strcmp(v[8+r],"vader")?1.13f:!strcmp(v[8+r],"luke")?.95f:1.01f;VectorSet(e->s.modelScale,q,q,q);}e->client=(gclient_t*)calloc(1,sizeof(gclient_t));e->health=100;e->playerModel=0;e->ghoul2.resize(1);int w=0;for(int k=0;k<11;k++)if(!strcmp(who[k].n,v[8+r]))w=k;strcpy(e->ghoul2[0].mFileName,who[w].m);fprintf(lg,"W %d %d %s\n",i,r,v[8+r]);e->rootBone=0;e->lowerLumbarBone=1;e->motionBone=2;auto&ps=e->client->ps;ps.weapon=WP_SABER;ps.saber[0].numBlades=who[w].blades;for(int b=0;b<2;b++){ps.saber[0].blade[b].active=b<who[w].blades?qtrue:qfalse;ps.saber[0].blade[b].length=36;}ps.saber[0].type=who[w].blades==2?SABER_STAFF_MAUL:!strcmp(v[8+r],"mauls")?SABER_SINGLE_MAUL:SABER_SINGLE;if(who[w].blades==2)ps.saber[0].brokenSaber1=_strdup("single_maul");ps.groundEntityNum=ENTITYNUM_WORLD;ps.blockPoints=100;ps.forcePower=100;static const float px[3]={0,80,60},py[3]={0,0,90};e->currentOrigin[0]=px[r];e->currentOrigin[1]=py[r];e->currentOrigin[2]=24;ps.viewangles[YAW]=r?180:0;e->client->playerTeam=r?TEAM_ENEMY:TEAM_PLAYER;ps.clientNum=B+i;if(B||i)e->NPC=(gNPC_t*)calloc(1,sizeof(gNPC_t));}
 gentity_t*hub=&g_entities[B+at[0]];for(int i=0;i<n;i++)if(i!=at[0])g_entities[B+i].enemy=hub;hub->enemy=&g_entities[B+at[1]];
 vec3_t po[3];float py_[3];for(int i=0;i<n;i++){VectorCopy(g_entities[B+i].currentOrigin,po[i]);py_[i]=g_entities[B+i].client->ps.viewangles[YAW];}float maxstep=0,maxturn=0;int act=0,tot=0,starts=0,both=0,relays=0,lastThird=-2;bool was=false;float dmin=1e9,dmax=0,tmin=1e9;usercmd_t cmd{};
 for(int t=1000;t<1000+secs*1000;t+=16){level.previousTime=level.time;level.time=t;cg.time=t;if(!MD_FilmDuel_Active(hub)&&t%700<16){gentity_t*o=&g_entities[B+at[1]];if(o->health<=0&&n>2)o=&g_entities[B+at[2]];g_saberFlashTime=t-50;for(int i=0;i<3;i++)g_saberFlashPos[i]=.5f*(hub->currentOrigin[i]+o->currentOrigin[i]);fprintf(lg,"C %d\n",t);}
  MD_FilmDuel_Frame();bool on=MD_FilmDuel_Active(hub);if(on&&!was){starts++;fprintf(lg,"S %d\n",t);}if(!on&&was)fprintf(lg,"E %d\n",t);
  int cnt=0;for(int i=0;i<n;i++)cnt+=MD_FilmDuel_Active(&g_entities[B+i]);if(cnt==3)both++;
  gentity_t*op=on?MD_FilmDuel_Opponent(hub):nullptr;int ln=op?op->s.number-B:-1;if(on&&ln!=lastThird){if(lastThird>=0)relays++;lastThird=ln;}
  for(int i=0;i<n;i++){gentity_t*e=&g_entities[B+i];if(!on){e->client->ps.saberMove=LS_READY;if(e->client->ps.blockPoints<100&&t%64<16)e->client->ps.blockPoints++;}
   if(!MD_FilmDuel_Active(e)&&e!=hub&&e->health>0){vec3_t d;VectorSubtract(hub->currentOrigin,e->currentOrigin,d);d[2]=0;float l=VectorNormalize(d);if(l>78)VectorMA(e->currentOrigin,2.2f,d,e->currentOrigin);vec3_t a={0,(float)(atan2f(d[1],d[0])*57.29578f),0};VectorCopy(a,e->client->ps.viewangles);}}
  if(!on){gentity_t*o=&g_entities[B+at[1]];vec3_t d;VectorSubtract(o->currentOrigin,hub->currentOrigin,d);vec3_t a={0,(float)(atan2f(d[1],d[0])*57.29578f),0};VectorCopy(a,hub->client->ps.viewangles);}
  if(pl>=0){memset(&cmd,0,sizeof cmd);cmd.serverTime=t;static int nl=0;static const int fx[8]={127,127,0,-127,-127,-127,0,127},rx[8]={0,-127,-127,-127,0,127,127,127};int f16=t/16;if(f16%20==0)nl=Q_irand(0,7);if(f16%20<4){cmd.buttons|=BUTTON_ATTACK;cmd.forwardmove=fx[nl];cmd.rightmove=rx[nl];}else if(f16%20>6)cmd.buttons|=BUTTON_BLOCK;gentity_t*p=&g_entities[0];if(!MD_FilmDuel_ClientThink(p,&cmd))p->client->usercmd=cmd;p->client->ps.commandTime=t;}
  fprintf(lg,"P %d %d %d",t,on,ln);for(int i=0;i<n;i++){gentity_t*e=&g_entities[B+i];float s=Distance(po[i],e->currentOrigin);float tr=fabsf(AngleNormalize180(e->client->ps.viewangles[YAW]-py_[i]));bool a=MD_FilmDuel_Active(e);if(a&&was&&s>maxstep)maxstep=s;if(a&&was&&tr>maxturn)maxturn=tr;if(a&&was&&s>7)fprintf(lg,"\n# jump %d %.1f\n",i,s);if(a&&was&&tr>25)fprintf(lg,"\n# turn %d %.1f\n",i,tr);VectorCopy(e->currentOrigin,po[i]);py_[i]=e->client->ps.viewangles[YAW];fprintf(lg," %.2f %.2f %.2f %.1f %d %d %d",e->currentOrigin[0],e->currentOrigin[1],e->currentOrigin[2],e->client->ps.viewangles[YAW],e->client->ps.blockPoints,e->health,e->client->ps.saber[0].numBlades);}fprintf(lg,"\n");
  if(on){float dd=op?Distance(hub->currentOrigin,op->currentOrigin):70;dmin=fmin(dmin,dd);dmax=fmax(dmax,dd);act++;if(cnt==3)for(int i=0;i<n;i++)for(int k=0;k<i;k++)tmin=fmin(tmin,Distance(g_entities[B+i].currentOrigin,g_entities[B+k].currentOrigin));}tot++;was=on;
  for(int i=0;i<n;i++)if(g_entities[B+i].health<=0){fprintf(lg,"K %d %d\n",t,i);g_entities[B+i].health=100;}
 }
 printf("%s: duels %d, %.0f%% of the time, three in it %.0f%%, change of man %d, biggest move %.1f, turn %.0f, pair %.0f..%.0f, nearest of three %.0f, hits %d %d, dead %d %d, trouble %d\n",v[8],starts,100.*act/tot,100.*both/tot,relays,maxstep,maxturn,dmin,dmax,tmin,hitsOn[0],hitsOn[1],kills[0],kills[1],trouble);fclose(lg);}
void Com_Error(int,const char*f,...){va_list a;va_start(a,f);vprintf(f,a);va_end(a);exit(3);} void Com_Printf(const char*f,...){}
float vectoyaw(const vec3_t v){float y=atan2f(v[1],v[0])*57.29578f;return y<0?y+360:y;}
