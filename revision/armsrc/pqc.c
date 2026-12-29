/* ML-DSA-44 from PQClean (portable C, or the package's aarch64 code). usage: pqc sign|verify N LEN */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "api.h"
#define J2(a,b) a##b
#define J(a,b) J2(a,b)
int main(int c,char**a){int N=atoi(a[2]),L=atoi(a[3]),v=a[1][0]=='v';static unsigned char p[1312],s[2560],g[2420],m[8192];size_t n;J(PRE,_crypto_sign_keypair)(p,s);
 for(int i=0;i<(v?1:N);i++){memcpy(m,&i,4);J(PRE,_crypto_sign_signature)(g,&n,m,L,s);}
 if(v)for(int i=0;i<N;i++)if(J(PRE,_crypto_sign_verify)(g,n,m,L,p))return 3;printf("%d\n",g[0]);return 0;}
