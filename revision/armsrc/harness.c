/* Scoring and explanation of single alerts through the C interfaces of LightGBM and XGBoost, for instruction counts.
   usage: harness lgb|xgb DIR load|infer|explain N   DIR holds full.<k>, slice_<c>.<k>, rows.bin (double, n x p), meta.txt "n p" and class per row */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef void* H;
#ifdef LGB
#define EXT "lgb"
extern int LGBM_BoosterCreateFromModelfile(const char*,int*,H*); extern const char* LGBM_GetLastError(void);
extern int LGBM_BoosterPredictForMatSingleRow(H,const void*,int,int,int,int,int,int,const char*,int64_t*,double*);
#define OK(x) if(x){fprintf(stderr,"%s\n",LGBM_GetLastError());exit(2);}
static H load(const char*f){int it;H h;OK(LGBM_BoosterCreateFromModelfile(f,&it,&h));return h;}
static double out[4096];
static double run(H h,double*x,int p,int ex){int64_t n;OK(LGBM_BoosterPredictForMatSingleRow(h,x,1,p,1,ex?3:0,0,-1,"num_threads=1",&n,out));return out[0];}
#else
#define EXT "ubj"
typedef uint64_t u64;
extern const char* XGBGetLastError(void); extern int XGBoosterCreate(const H*,u64,H*); extern int XGBoosterLoadModel(H,const char*); extern int XGBoosterSetParam(H,const char*,const char*);
extern int XGDMatrixCreateFromMat(const float*,u64,u64,float,H*); extern int XGDMatrixFree(H); extern int XGBoosterPredictFromDMatrix(H,H,const char*,u64 const**,u64*,const float**);
#define OK(x) if(x){fprintf(stderr,"%s\n",XGBGetLastError());exit(2);}
static H load(const char*f){H h;OK(XGBoosterCreate(NULL,0,&h));OK(XGBoosterLoadModel(h,f));OK(XGBoosterSetParam(h,"nthread","1"));return h;}
static double run(H h,double*x,int p,int ex){float f[512];for(int i=0;i<p;i++)f[i]=x[i];H d;OK(XGDMatrixCreateFromMat(f,1,p,__builtin_nanf(""),&d));const u64*s;u64 n;const float*r;
 OK(XGBoosterPredictFromDMatrix(h,d,ex?"{\"type\":2,\"training\":false,\"iteration_begin\":0,\"iteration_end\":0,\"strict_shape\":false}":"{\"type\":0,\"training\":false,\"iteration_begin\":0,\"iteration_end\":0,\"strict_shape\":false}",&s,&n,&r));double v=r[0];XGDMatrixFree(d);return v;}
#endif
int main(int c,char**a){char q[600];snprintf(q,600,"%s/meta.txt",a[2]);FILE*f=fopen(q,"r");int n,p;if(fscanf(f,"%d %d",&n,&p)!=2)return 1;int*k=malloc(n*4);for(int i=0;i<n;i++)if(fscanf(f,"%d",k+i)!=1)return 1;fclose(f);
 snprintf(q,600,"%s/rows.bin",a[2]);f=fopen(q,"rb");double*x=malloc(8L*n*p);if(fread(x,8,(size_t)n*p,f)!=(size_t)n*p)return 1;fclose(f);
 int N=atoi(a[4]),ex=!strcmp(a[3],"explain");H full=0,sl[64]={0};
 if(!ex){snprintf(q,600,"%s/full.%s",a[2],EXT);full=load(q);}else for(int i=0;i<n;i++)if(!sl[k[i]]){snprintf(q,600,"%s/slice_%d.%s",a[2],k[i],EXT);sl[k[i]]=load(q);}
 if(ex){char w[64]={0};for(int i=0;i<n;i++)if(!w[k[i]]){run(sl[k[i]],x+(long)i*p,p,1);w[k[i]]=1;}}else run(full,x,p,0); /* warm up: lazy initialisation is not charged */
 double s=0;for(int i=0;i<N;i++)s+=run(ex?sl[k[i%n]]:full,x+(long)(i%n)*p,p,ex);printf("sum %.10g\n",s);return 0;}
