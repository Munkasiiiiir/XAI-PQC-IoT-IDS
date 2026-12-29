FR2=I2['frames7']
cfg=[]
BKN=(('classical','ECDSA'),('scalar C','ML-DSA-44, portable C'),('OpenSSL','ML-DSA-44, OpenSSL'),('pqcrypto','ML-DSA-44, *pqcrypto*'))
for k in('lgb','xgb'):
    for b,n in BKN:
        L1=[lp(d,t,k,b)['total']['med'] for d,t in CK]; L2=[lp(d,t,k,b,'single')['total']['med'] for d,t in CK]; cfg.append([LN[k],n,rg(L1,1),rg(L2,1),f"{1000/max(L2):,.0f}",f"{(wE if b=='classical' else wM):,}",wc(k)])
D.table('config','**What each configuration delivers.** Ranges over the three datasets and two tasks on one host core.',['Learner','Signature','ms per alert, batched','ms per alert, one at a time','Alerts per second, slowest setting','Bytes per alert','Memory limit that sufficed'],cfg,[2,3,2.5,2.6,2.6,1.9,2.2],8,'Alerts per second is the reciprocal of the slowest median, one alert at a time. At a 25% processor share, expect a quarter of it or slightly less. Memory limits were tested with OpenSSL. Bytes per alert are those of the fixed test alert (Table @@T.env@@).')
D.p("Table @@T.config@@ collects the measured configurations. From it and the sections above we draw the following advice, for systems like the one tested:")
for q in(f"**Select the cryptographic implementation from measured performance** before attributing costs to the underlying scheme. Two ML-DSA-44 implementations signed in {f2(sc['med'])} and {f2(ossl['med'])} ms, a third in {f2(wr['med'])} ms.",
 f"**If every alert must be explained on a small processor share, prefer XGBoost,** and explain only the alerted class. In the multi-class tasks, explaining all classes cost {rg(al('lgb')+al('xgb'),0)} times as much.",
 f"**Do not hold alerts back to fill a batch.** Waiting cost more time than batching saved in {'every' if not qw else 'almost every'} simulated case.",
 "**Check the scheduling period as well as the processor share.** With the Linux default of 100 ms, an alert at a 25% share can wait about 75 ms. Shorter periods remove that wait but make every alert slower.",
 f"**Look at the link first.** On broadband, sign every alert. On IEEE 802.15.4, sign batches of alerts. On LoRaWAN, sign where the traffic reaches a faster network, or use session-only signing: {FR2['tagged']['bytes']} bytes per alert instead of {wM:,}, and {int(86400/FR2['tagged']['sf12']['wait'])} alerts per day instead of {int(86400/FRr['mldsa']['sf12']['wait'])} at the slowest rate. It gives up proof to third parties.",
 "**If the only concern is that recorded traffic could be decrypted later, use ML-KEM-768 and keep ECDSA.** ML-KEM then gives post-quantum confidentiality, at the classical message size. ECDSA still authenticates alerts today, but it does not give post-quantum authenticity, so this is not complete post-quantum protection. Move to ML-DSA-44 or a hybrid when the origin of alerts must remain provable for years.",
 "**Send five SHAP values by default.** Additional values increase only the message size, and beyond five the named features added little on two of the three datasets. Say in the interface that they are pointers and not proof.",
 "**Do not use benchmark scores to size the operator's queue.** Set the threshold on local traffic and count the alerts."): D.p('• '+q,None,3)
