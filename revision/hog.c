/* Takes a pinned core for (1-share) of every period at real-time priority. usage: hog CORE PERIOD_US SHARE_PERCENT (left to others) */
#define _GNU_SOURCE
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <sys/mman.h>
static long long now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000000000LL+t.tv_nsec;}
int main(int c,char**v){int core=atoi(v[1]);long long P=atoll(v[2])*1000,B=P*(100-atoi(v[3]))/100;cpu_set_t s;CPU_ZERO(&s);CPU_SET(core,&s);struct sched_param p={.sched_priority=50};
 if(sched_setaffinity(0,sizeof s,&s)||sched_setscheduler(0,SCHED_FIFO,&p)){perror("rt");return 1;} mlockall(MCL_CURRENT|MCL_FUTURE);
 long long n=now(); puts("ready");fflush(stdout);
 for(;;){while(now()<n+B);n+=P;if(now()>n)n=now();struct timespec t={n/1000000000LL,n%1000000000LL};clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&t,0);}}
