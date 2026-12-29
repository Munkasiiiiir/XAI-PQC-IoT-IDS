"""Issues 30-32, 34, 35: one session of interleaved signing/KEM/protocol timings. usage: pqc.py SESSION_ID. Run 10 sessions."""
import sys,os,ctypes,json,time,gc,struct,hashlib,importlib,importlib.util,platform
import numpy as np
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec,utils
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
ROOT=os.environ.get('RXIDS_ROOT',os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); PQ=os.environ.get('RXIDS_PQ',os.path.expanduser('~/pq'))
sp=importlib.util.spec_from_file_location('nat',ROOT+'/src/22_native_pqc_benchmark.py'); N=importlib.util.module_from_spec(sp); sp.loader.exec_module(N)
nc=N.NativeCrypto(os.environ.get('OPENSSL_LIBCRYPTO',PQ+'/openssl/libcrypto.so.3')); L=nc.lib
V,S,Z,P=ctypes.c_void_p,ctypes.c_char_p,ctypes.c_size_t,ctypes.POINTER
def fn(n,r,a): f=getattr(L,n); f.restype=r; f.argtypes=a; return f
sfetch=fn('EVP_SIGNATURE_fetch',V,[V,S,S]); smi=fn('EVP_PKEY_sign_message_init',ctypes.c_int,[V,V,V]); vmi=fn('EVP_PKEY_verify_message_init',ctypes.c_int,[V,V,V]); psign=fn('EVP_PKEY_sign',ctypes.c_int,[V,S,P(Z),S,Z]); pver=fn('EVP_PKEY_verify',ctypes.c_int,[V,S,Z,S,Z]); rawpk=fn('EVP_PKEY_get_raw_public_key',ctypes.c_int,[V,S,P(Z)])
class Pre:
    """OpenSSL ML-DSA / ML-KEM with contexts initialised once."""
    def __init__(s,sig='ML-DSA-44',kem='ML-KEM-768'):
        s.k=nc.keygen(sig); s.K=nc.keygen(kem); a=sfetch(None,sig.encode(),None); s.sc=nc.PKEY_CTX_new_from_pkey(None,s.k,None); s.vc=nc.PKEY_CTX_new_from_pkey(None,s.k,None); assert smi(s.sc,a,None)==1 and vmi(s.vc,a,None)==1
        s.ec=nc.PKEY_CTX_new_from_pkey(None,s.K,None); s.dc=nc.PKEY_CTX_new_from_pkey(None,s.K,None); assert nc.encapsulate_init(s.ec,None)==1 and nc.decapsulate_init(s.dc,None)==1
        s.sl=N.DSA[sig]['sig']; s.cl=N.KEM[kem]['ct']; s.b=ctypes.create_string_buffer(s.sl); s.ct=(ctypes.c_ubyte*s.cl)(); s.ss=(ctypes.c_ubyte*32)()
    def sign(s,m): n=Z(s.sl); assert psign(s.sc,s.b,n,m,len(m))==1; return s.b.raw
    def verify(s,m,g): assert pver(s.vc,g,len(g),m,len(m))==1
    def encaps(s): a,b=Z(s.cl),Z(32); assert nc.encapsulate(s.ec,s.ct,a,s.ss,b)==1; return bytes(s.ct),bytes(s.ss)
    def decaps(s,c): n=Z(32); assert nc.decapsulate(s.dc,s.ss,n,nc._arr(c),len(c))==1; return bytes(s.ss)
    def pk(s): n=Z(1312); b=ctypes.create_string_buffer(1312); assert rawpk(s.k,b,n)==1; return b.raw
D=ctypes.CDLL(PQ+'/libml-dsa-44.so'); M=ctypes.CDLL(PQ+'/libml-kem-768.so')
class C44:
    def __init__(s):
        s.p=ctypes.create_string_buffer(1312); s.s=ctypes.create_string_buffer(2560); assert D.PQCLEAN_MLDSA44_CLEAN_crypto_sign_keypair(s.p,s.s)==0; s.b=ctypes.create_string_buffer(2420); s.kp=ctypes.create_string_buffer(1184); s.ks=ctypes.create_string_buffer(2400); M.PQCLEAN_MLKEM768_CLEAN_crypto_kem_keypair(s.kp,s.ks); s.ct=ctypes.create_string_buffer(1088); s.ss=ctypes.create_string_buffer(32)
    def sign(s,m): n=Z(); D.PQCLEAN_MLDSA44_CLEAN_crypto_sign_signature(s.b,ctypes.byref(n),m,Z(len(m)),s.s); return s.b.raw
    def verify(s,m,g,pk=None): assert D.PQCLEAN_MLDSA44_CLEAN_crypto_sign_verify(g,Z(len(g)),m,Z(len(m)),pk or s.p)==0
    def encaps(s): M.PQCLEAN_MLKEM768_CLEAN_crypto_kem_enc(s.ct,s.ss,s.kp); return s.ct.raw,s.ss.raw
    def decaps(s,c): M.PQCLEAN_MLKEM768_CLEAN_crypto_kem_dec(s.ss,c,s.ks); return s.ss.raw
    def kg(s): D.PQCLEAN_MLDSA44_CLEAN_crypto_sign_keypair(ctypes.create_string_buffer(1312),ctypes.create_string_buffer(2560))
    def kkg(s): M.PQCLEAN_MLKEM768_CLEAN_crypto_kem_keypair(ctypes.create_string_buffer(1184),ctypes.create_string_buffer(2400))
pc=time.perf_counter_ns
def tm(f,*a): t=pc(); r=f(*a); return (pc()-t)/1e6,r
def main(sid,n=100,warm=30):
    if hasattr(os,'sched_setaffinity'): os.sched_setaffinity(0,{max(os.sched_getaffinity(0))})
    try: os.nice(-10)
    except Exception: pass
    out={'session':sid,'utc':time.strftime('%FT%TZ',time.gmtime()),'host':platform.platform(),'openssl':L.OpenSSL_version(0).decode(),'ops':{},'pinned':True}
    msg=b'toniot-pqc-benchmark'; ops={}
    for a in ('44','65','87'):
        m=importlib.import_module('pqcrypto.sign.ml_dsa_'+a); p,s=m.keygen(); g=m.sign(s,msg); q='ML-DSA-'+a; r=Pre(sig=q); h=r.sign(msg); k=r.k
        ops[f'{q}|pqcrypto|keygen']=m.keygen; ops[f'{q}|pqcrypto|sign']=lambda m=m,s=s:m.sign(s,msg); ops[f'{q}|pqcrypto|verify']=lambda m=m,p=p,g=g:m.verify(p,msg,g)
        ops[f'{q}|openssl|keygen']=lambda q=q:nc.free(nc.keygen(q)); ops[f'{q}|openssl setup|sign']=lambda k=k:nc.sign(k,msg); ops[f'{q}|openssl setup|verify']=lambda k=k,h=h:nc.verify(k,msg,h); ops[f'{q}|openssl prebuilt|sign']=lambda r=r:r.sign(msg); ops[f'{q}|openssl prebuilt|verify']=lambda r=r,h=h:r.verify(msg,h)
    for a in ('512','768','1024'):
        m=importlib.import_module('pqcrypto.kem.ml_kem_'+a); p,s=m.keygen(); c,_=m.encaps(p); q='ML-KEM-'+a; r=Pre(kem=q); d,_=r.encaps(); k=r.K
        ops[f'{q}|pqcrypto|keygen']=m.keygen; ops[f'{q}|pqcrypto|encaps']=lambda m=m,p=p:m.encaps(p); ops[f'{q}|pqcrypto|decaps']=lambda m=m,s=s,c=c:m.decaps(s,c)
        ops[f'{q}|openssl|keygen']=lambda q=q:nc.free(nc.keygen(q)); ops[f'{q}|openssl setup|encaps']=lambda k=k:nc.encaps(k); ops[f'{q}|openssl setup|decaps']=lambda k=k,d=d:nc.decaps(k,d); ops[f'{q}|openssl prebuilt|encaps']=r.encaps; ops[f'{q}|openssl prebuilt|decaps']=lambda r=r,d=d:r.decaps(d)
    c=C44(); g=c.sign(msg); ct,_=c.encaps(); ops['ML-DSA-44|scalar C|keygen']=c.kg; ops['ML-DSA-44|scalar C|sign']=lambda:c.sign(msg); ops['ML-DSA-44|scalar C|verify']=lambda:c.verify(msg,g); ops['ML-KEM-768|scalar C|keygen']=c.kkg; ops['ML-KEM-768|scalar C|encaps']=c.encaps; ops['ML-KEM-768|scalar C|decaps']=lambda:c.decaps(ct)
    e=ec.generate_private_key(ec.SECP256R1()); ep=e.public_key(); e2=ec.generate_private_key(ec.SECP256R1()); H=ec.ECDSA(hashes.SHA256()); eg=e.sign(msg,H)
    ops['ECDSA-P256|classical|keygen']=lambda:ec.generate_private_key(ec.SECP256R1()); ops['ECDSA-P256|classical|sign']=lambda:e.sign(msg,H); ops['ECDSA-P256|classical|verify']=lambda:ep.verify(eg,msg,H); ops['ECDH-P256|classical|exchange']=lambda:e.exchange(ec.ECDH(),e2.public_key())
    x=Pre(); y=x.sign(msg); c.verify(msg,y,x.pk()); out['crosscheck_openssl_sig_verified_by_pqclean']=True
    T={k:[] for k in ops}; r=np.random.default_rng(sid)
    for k in ops:
        for _ in range(warm//10+3): ops[k]()
    ks=list(ops)
    for i in range(n):
        for j in r.permutation(len(ks)): T[ks[j]].append(tm(ops[ks[j]])[0])
    out['ops']=T
    # envelope variants (34)
    env=lambda i:dict(schema='ids-alert/1',dataset='ton_iot',seed=42,task='multiclass',model_sha256='ab'*32,alert_id=i,timestamp_ms=int(time.time()*1000),class_id=3,class_name='injection',confidence=.998123,feature_digest_sha256='cd'*32,top_k_shap=[dict(feature=f,value=v) for f,v in [('src_ip_bytes',3.141593),('conn_state',-2.718282),('duration',1.414214),('src_bytes',.577216),('dst_ip_bytes',-.301030)]])
    canon=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    SG={'ecdsa':(lambda m:e.sign(m,H),lambda m,g:ep.verify(g,m,H)),'mldsa':(x.sign,x.verify)}; info=b'ids-alert-session'
    def ses(kind):
        t={}; ss=b''; w=0
        if 'ecdh' in kind: t['ec_keygen'],a=tm(lambda:ec.generate_private_key(ec.SECP256R1())); t['ecdh'],z=tm(lambda:a.exchange(ec.ECDH(),e2.public_key())); t['ecdh_gw'],_=tm(lambda:e2.exchange(ec.ECDH(),a.public_key())); ss+=z; w+=65
        if 'mlkem' in kind: t['encaps'],(q,z)=tm(x.encaps); t['decaps'],z2=tm(x.decaps,q); assert z==z2; ss+=z; w+=1088
        t['hkdf'],key=tm(lambda:HKDF(algorithm=hashes.SHA256(),length=32,salt=b'ids-alert/1',info=info).derive(ss)); t['hkdf']*=2; return t,key,w
    VR={'a ECDSA+ECDH':(['ecdsa'],['ecdh']),'b ECDSA+ML-KEM':(['ecdsa'],['mlkem']),'c ML-DSA+ECDH':(['mldsa'],['ecdh']),'d ML-DSA+ML-KEM':(['mldsa'],['mlkem']),'e hybrid':(['ecdsa','mldsa'],['ecdh','mlkem'])}
    R={k:dict(alert=[],stages=[],session=[],wire=0,setup_wire=0) for k in VR}
    for i in range(n+10):
        for k in r.permutation(list(VR)):
            sg,kx=VR[k]; t,key,w=ses(kx); aes=AESGCM(key); a0=pc(); m=canon(env(i)); a1=pc(); gs=[SG[s][0](m) for s in sg]; a2=pc(); nn=os.urandom(12); wi=nn+aes.encrypt(nn,struct.pack('>I',len(m))+m+b''.join(gs),b'ids-alert/1'); a3=pc(); aes.decrypt(nn,wi[12:],b'ids-alert/1'); a4=pc(); [SG[s][1](m,q) for s,q in zip(sg,gs)]; a5=pc()
            if i>=10: st=np.diff([a0,a1,a2,a3,a4,a5])/1e6; R[k]['stages'].append(st.tolist()); R[k]['session'].append(sum(t.values())); R[k]['wire']=len(wi); R[k]['setup_wire']=w
    out['variants']=R
    # Merkle (35) and binary envelope
    MK={}; h=lambda b:hashlib.sha256(b).digest()
    for B in (1,8,32,128):
        A,Vv=[],[]
        for q in range(max(4,n//10)):
            ms=[canon(env(i)) for i in range(B)]; t=pc(); lv=[[h(b'\0'+m) for m in ms]]
            while len(lv[-1])>1: u=lv[-1]; lv.append([h(b'\1'+u[i]+u[i+1]) for i in range(0,len(u),2)])
            g=x.sign(lv[-1][0]); A.append((pc()-t)/1e6/B); pth=[]; ix=B//3; j=ix
            for u in lv[:-1]: pth.append(u[j^1]); j//=2
            t=pc(); z=h(b'\0'+ms[ix]); j=ix
            for s in pth: z=h(b'\1'+(z+s if j%2==0 else s+z)); j//=2
            assert z==lv[-1][0]; x.verify(z,g); Vv.append((pc()-t)/1e6)
        MK[B]=dict(sign_per_alert=A,verify=Vv,proof_bytes=32*int(np.log2(B)))
    out['merkle']=MK; bj,bb=[],[]
    pk=lambda v:struct.pack('>B B I B 32s I Q B f 32s '+'Bf'*5,1,0,v['seed'],1,bytes.fromhex(v['model_sha256']),v['alert_id'],v['timestamp_ms'],v['class_id'],v['confidence'],bytes.fromhex(v['feature_digest_sha256']),*sum([[i,q['value']] for i,q in enumerate(v['top_k_shap'])],[]))
    for i in range(n): v=env(i); bj.append(tm(canon,v)[0]); bb.append(tm(pk,v)[0])
    out['binary_envelope']=dict(json_ms=bj,struct_ms=bb,json_bytes=len(canon(env(1))),struct_bytes=len(pk(env(1))))
    if sid==0: # item 30 diagnostics
        m=importlib.import_module('pqcrypto.sign.ml_dsa_44'); p,s=m.keygen(); f=lambda k:[tm(m.sign,s,msg)[0] for _ in range(k)]; a=f(1000); gc.disable(); b=f(300); gc.enable(); cc=[tm(c.sign,msg)[0] for _ in range(1000)]; out['diag']=dict(wrapper=a,first100=float(np.median(a[:100])),last100=float(np.median(a[-100:])),gc_off=float(np.median(b)),scalar_c=cc,distinct_sigs=len({m.sign(s,msg) for _ in range(20)}))
    json.dump(out,open(f'tim/pqc_{sid:02d}.json','w')); return out
if __name__=='__main__': main(int(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 100)
