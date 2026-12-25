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
struct Arr:IGhoul2InfoArray{std::vector<CGhoul2Info> v[64];int n=1;
 int New()override{return n++;} void Delete(int)override{} bool IsValid(int h)const override{return h>0&&h<n;} std::vector<CGhoul2Info>&Get(int h)override{return v[h];} const std::vector<CGhoul2Info>&Get(int h)const override{return v[h];}} arr;
IGhoul2InfoArray& TheGameGhoul2InfoArray(){return arr;}
struct Anim{int first=0;float at=0,speed=0;int time=0,blend=0;} an[8];
static int entOf(CGhoul2Info*g){for(int i=0;i<8;i++)if(g_entities[i].inuse&&g_entities[i].ghoul2.size()&&&g_entities[i].ghoul2[0]==g)return i;return -1;}
static int B=0;static int disarmed=0;cvar_t* g_spskill;static int kills[2],hitsOn[2];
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
static const char* clips[]={"models/players/_humanoid_mace/macewindu/model.glm","models/players/palpatine/model.glm"};
int main(int c,char**v){
 int seed=atoi(v[1]),mode=atoi(v[2]),secs=atoi(v[3]);B=mode==2;if(B)g_entities[0].client=(gclient_t*)calloc(1,sizeof(gclient_t));lg=fopen(v[4],"w");srand(seed);for(int i=0;i<seed*7;i++)Q_irand(0,9);
 globals.num_entities=2+B;level.time=1000;gi.cvar=cvarf;gi.FS_ReadFile=(decltype(gi.FS_ReadFile))rd;gi.FS_FreeFile=(decltype(gi.FS_FreeFile))+[](void*p){free(p);};gi.Printf=(decltype(gi.Printf))pr;gi.trace=(decltype(gi.trace))trc;gi.linkentity=(decltype(gi.linkentity))+[](gentity_t*){};gi.G2API_SetAnimIndex=(decltype(gi.G2API_SetAnimIndex))+[](CGhoul2Info*,int)->qboolean{return qtrue;};gi.G2API_SetBoneAnimIndex=(decltype(gi.G2API_SetBoneAnimIndex))setBone;
 cvarf("g_filmCombat","1",0);if(c>5)cvarf("g_filmDamage",v[5],0);static cvar_t em;em.integer=c>6?atoi(v[6]):1;g_SerenityJediEngineMode=&em;static cvar_t sk;sk.integer=c>7?atoi(v[7]):2;g_spskill=&sk;cvarf("g_filmRest","1.5",0);g_saberFlashTime=0;
 // clips as the game reads them from animation.cfg
 level.numKnownAnimFileSets=1;auto&set=level.knownAnimFileSets[0];FILE*f=fopen("Z:/tmp/duel/out/models/players/_humanoid/animation.cfg","rb");char line[512];int id=0;while(fgets(line,512,f)){char n[128];int a,b,l,s;if(sscanf(line,"%127s %d %d %d %d",n,&a,&b,&l,&s)==5&&(strstr(n,"FILMDUEL")||strstr(n,"BOTH_STRIKES_"))){animTable[id].name=_strdup(n);animTable[id].id=id;set.animations[id].firstFrame=a;set.animations[id].numFrames=b;id++;}}animTable[id].name=nullptr;printf("clips %d\n",id);
 for(int i=0;i<2;i++){gentity_t*e=&g_entities[B+i];e->inuse=qtrue;e->s.number=B+i;e->client=(gclient_t*)calloc(1,sizeof(gclient_t));e->health=100;e->playerModel=0;e->ghoul2.resize(1);strcpy(e->ghoul2[0].mFileName,clips[i]);e->rootBone=0;e->lowerLumbarBone=1;e->motionBone=2;auto&ps=e->client->ps;ps.weapon=WP_SABER;ps.saber[0].numBlades=1;ps.saber[0].blade[0].active=qtrue;ps.saber[0].blade[0].length=40;ps.saber[0].type=SABER_SINGLE;ps.groundEntityNum=ENTITYNUM_WORLD;ps.blockPoints=100;ps.forcePower=100;e->currentOrigin[0]=i*80;e->currentOrigin[2]=24;ps.viewangles[YAW]=i?180:0;e->client->playerTeam=i?TEAM_ENEMY:TEAM_PLAYER;e->client->ps.clientNum=B+i;if(i||mode==2)e->NPC=(gNPC_t*)calloc(1,sizeof(gNPC_t));}
 g_entities[B].enemy=&g_entities[B+1];g_entities[B+1].enemy=&g_entities[B];
 vec3_t po[2];VectorCopy(g_entities[B].currentOrigin,po[0]);VectorCopy(g_entities[B+1].currentOrigin,po[1]);float maxstep=0;int act=0,tot=0,starts=0;bool was=false;float dmin=1e9,dmax=0;int nextAct=1200;usercmd_t cmd{};
 for(int t=1000;t<1000+secs*1000;t+=16){level.previousTime=level.time;level.time=t;cg.time=t;if(!MD_FilmDuel_Active(&g_entities[B])&&t%700<16){g_saberFlashTime=t-50;for(int i=0;i<3;i++)g_saberFlashPos[i]=.5f*(g_entities[B].currentOrigin[i]+g_entities[B+1].currentOrigin[i]);fprintf(lg,"C %d\n",t);}MD_FilmDuel_Frame();bool on=MD_FilmDuel_Active(&g_entities[B]);if(on&&!was){starts++;fprintf(lg,"S %d\n",t);}if(!on&&was)fprintf(lg,"E %d\n",t);
  for(int i=0;i<2;i++){gentity_t*e=&g_entities[B+i];e->client->ps.saberMove=on?e->client->ps.saberMove:LS_READY;if(!on&&e->client->ps.blockPoints<100&&t%64<16)e->client->ps.blockPoints++;}
  if(!on){ // they close in again
   vec3_t d;VectorSubtract(g_entities[B+1].currentOrigin,g_entities[B].currentOrigin,d);d[2]=0;float l=VectorNormalize(d);if(l>78)for(int i=0;i<2;i++)VectorMA(g_entities[B+i].currentOrigin,i?-1.6f:1.6f,d,g_entities[B+i].currentOrigin);
   vec3_t a={0,(float)(atan2f(d[1],d[0])*57.29578f),0};VectorCopy(a,g_entities[B].client->ps.viewangles);a[1]+=180;VectorCopy(a,g_entities[B+1].client->ps.viewangles);}
  // what the hands do: mode 0 player attacks with changing keys, 1 player only defends, 3 player attacks and blocks in time
  memset(&cmd,0,sizeof cmd);cmd.serverTime=t;static int key=0,hold=0;
  if(mode==0||mode==3){int ph=(t/16)%26;if(ph==0)key=Q_irand(0,7);if(ph<4)cmd.buttons|=BUTTON_ATTACK;{static const int fx[8]={127,127,0,-127,-127,-127,0,127},rx[8]={0,-127,-127,-127,0,127,127,127};cmd.forwardmove=fx[key];cmd.rightmove=rx[key];}if(!on&&ph==0)g_entities[B].client->ps.saberMove=LS_S_T2B;g_entities[B].client->usercmd=cmd;}
  if(mode==1||mode==3){if((t/16)%14<9)cmd.buttons|=BUTTON_BLOCK;{static int ev=0;int q=(t/16)%83;if(q==0)ev=Q_irand(0,6);if(q<9){cmd.buttons&=~(BUTTON_BLOCK|BUTTON_ATTACK);cmd.forwardmove=cmd.rightmove=cmd.upmove=0;if(ev<2)cmd.forwardmove=-127;if(ev==2)cmd.upmove=-127;if(ev==3)cmd.upmove=127;if(ev==4)cmd.rightmove=127;if(ev==5){cmd.forwardmove=-127;cmd.rightmove=127;}if(ev==6)cmd.buttons|=Q_irand(0,1)?BUTTON_KICK:BUTTON_USE;}if((t/16)%211<4)cmd.generic_cmd=GENCMD_FORCE_THROW;}}
  if(mode>=4&&mode<=8){static int nl=0;cmd.forwardmove=cmd.rightmove=cmd.upmove=0;cmd.buttons=0;int f16=t/16;
   static const int fx[8]={127,127,0,-127,-127,-127,0,127},rx[8]={0,-127,-127,-127,0,127,127,127};
   if(mode==4){if(f16%18<4){cmd.buttons|=BUTTON_ATTACK;cmd.rightmove=127;}else if(f16%18<14)cmd.buttons|=BUTTON_BLOCK;}
   if(mode==5){if(f16%60<4){cmd.buttons|=BUTTON_ATTACK;if(f16%60==0)nl=Q_irand(0,7);cmd.forwardmove=fx[nl];cmd.rightmove=rx[nl];}else cmd.buttons|=BUTTON_BLOCK;}
   if(mode==6){if(f16%20==0)nl=Q_irand(0,7);if(f16%20<4){cmd.buttons|=BUTTON_ATTACK;cmd.forwardmove=fx[nl];cmd.rightmove=rx[nl];}else if(f16%20>6)cmd.buttons|=BUTTON_BLOCK;}
   if(mode==8){int q=f16%90;if(q<45){if(f16%22<4){cmd.buttons|=BUTTON_ATTACK;cmd.rightmove=(f16/22)%2?127:-127;}else if(f16%22<14){cmd.buttons|=BUTTON_BLOCK;cmd.rightmove=(f16/44)%2?127:-127;}}else{cmd.rightmove=(f16/90)%2?127:-127;if(q>70)cmd.buttons|=BUTTON_BLOCK;}}
   if(mode==7){if(f16%22<4){cmd.buttons|=BUTTON_ATTACK;if(f16%22==0)nl=Q_irand(0,7);cmd.forwardmove=fx[nl];cmd.rightmove=rx[nl];}else if(f16%22<13){int q=(f16/22)%3;if(q==0)cmd.forwardmove=-127;if(q==1)cmd.upmove=-127;if(q==2)cmd.rightmove=127;}else cmd.buttons|=BUTTON_BLOCK;}
  }
  if((mode==1||mode==2)&&!on&&t>nextAct){g_entities[B+1].client->ps.saberMove=LS_S_T2B;nextAct=t+400;}
  g_entities[B].client->usercmd=cmd;if(on)MD_FilmDuel_ClientThink(&g_entities[B],&cmd);
  for(int i=0;i<2;i++){float s=Distance(po[i],g_entities[B+i].currentOrigin);if(on&&s>maxstep)maxstep=s;if(on&&s>9){fprintf(lg,"# jump %d %.1f\n",i,s);}VectorCopy(g_entities[B+i].currentOrigin,po[i]);}
  float dd=Distance(po[0],po[1]);if(on){dmin=fmin(dmin,dd);dmax=fmax(dmax,dd);act++;}tot++;was=on;
  fprintf(lg,"P %d %d",t,on);for(int i=0;i<2;i++)fprintf(lg," %.2f %.2f %.2f %.1f %d %d",g_entities[B+i].currentOrigin[0],g_entities[B+i].currentOrigin[1],g_entities[B+i].currentOrigin[2],g_entities[B+i].client->ps.viewangles[YAW],g_entities[B+i].client->ps.blockPoints,g_entities[B+i].health);fprintf(lg," %d %d\n",key,cmd.buttons);
  for(int i=0;i<2;i++)if(g_entities[B+i].health<=0){fprintf(lg,"K %d %d\n",t,i);g_entities[B+i].health=100;}
 }
 printf("mode %d seed %d: exchanges %d, in them %.0f%% of the time, biggest move in 16 ms %.1f units, distance %.0f..%.0f, disarmed %d, hits on %d %d, dead %d %d, trouble %d\n",mode,seed,starts,100.*act/tot,maxstep,dmin,dmax,disarmed,hitsOn[0],hitsOn[1],kills[0],kills[1],trouble);fclose(lg);}
void Com_Error(int,const char*f,...){va_list a;va_start(a,f);vprintf(f,a);va_end(a);exit(3);} void Com_Printf(const char*f,...){}
float vectoyaw(const vec3_t v){float y=atan2f(v[1],v[0])*57.29578f;return y<0?y+360:y;}
