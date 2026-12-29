/* Signing, verification, AES-GCM and SHA-256 through OpenSSL EVP. usage: crypt OP N LEN */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <openssl/evp.h>
#include <openssl/err.h>
#define A(x) if(!(x)){ERR_print_errors_fp(stderr);exit(2);}
int main(int c,char**a){const char*op=a[1];int N=atoi(a[2]),L=atoi(a[3]);unsigned char m[8192],s[4000],ct[8300],iv[12]={0},tag[16],key[32]={7};memset(m,'x',sizeof m);size_t sl=sizeof s;int l;
 int pq=!strncmp(op,"mldsa",5),ec=!strncmp(op,"ecdsa",5),v=strstr(op,"_verify")!=NULL;unsigned long acc=0;
 if(pq||ec){EVP_PKEY*k=pq?EVP_PKEY_Q_keygen(0,0,"ML-DSA-44"):EVP_PKEY_Q_keygen(0,0,"EC","P-256");A(k);EVP_PKEY_CTX*sc=0,*vc=0;EVP_SIGNATURE*alg=0;unsigned char h[32];unsigned hl;
  if(pq){alg=EVP_SIGNATURE_fetch(0,"ML-DSA-44",0);A(alg);sc=EVP_PKEY_CTX_new_from_pkey(0,k,0);vc=EVP_PKEY_CTX_new_from_pkey(0,k,0);A(EVP_PKEY_sign_message_init(sc,alg,0)>0);A(EVP_PKEY_verify_message_init(vc,alg,0)>0);}
  else{sc=EVP_PKEY_CTX_new_from_pkey(0,k,0);vc=EVP_PKEY_CTX_new_from_pkey(0,k,0);A(EVP_PKEY_sign_init(sc)>0);A(EVP_PKEY_verify_init(vc)>0);}
  for(int i=-1;i<(v?1:N);i++){memcpy(m,&i,4);const unsigned char*t=m;size_t tl=L;if(ec){A(EVP_Digest(m,L,h,&hl,EVP_sha256(),0));t=h;tl=32;}sl=sizeof s;A(EVP_PKEY_sign(sc,s,&sl,t,tl)>0);acc+=s[5];}
  if(v)for(int i=-1;i<N;i++){const unsigned char*t=m;size_t tl=L;if(ec){A(EVP_Digest(m,L,h,&hl,EVP_sha256(),0));t=h;tl=32;}A(EVP_PKEY_verify(vc,s,sl,t,tl)==1);}
 }else{EVP_CIPHER_CTX*e=EVP_CIPHER_CTX_new();for(int i=-1;i<N;i++){memcpy(iv,&i,4);A(EVP_EncryptInit_ex(e,EVP_aes_256_gcm(),0,key,iv));A(EVP_EncryptUpdate(e,ct,&l,m,L));A(EVP_EncryptFinal_ex(e,ct+l,&l));A(EVP_CIPHER_CTX_ctrl(e,EVP_CTRL_GCM_GET_TAG,16,tag));
   if(!strcmp(op,"gcm_dec")){A(EVP_DecryptInit_ex(e,EVP_aes_256_gcm(),0,key,iv));A(EVP_DecryptUpdate(e,ct,&l,ct,L));A(EVP_CIPHER_CTX_ctrl(e,EVP_CTRL_GCM_SET_TAG,16,tag));A(EVP_DecryptFinal_ex(e,ct+l,&l)>0);}acc+=ct[0];}}
 printf("acc %lu\n",acc);return 0;}
