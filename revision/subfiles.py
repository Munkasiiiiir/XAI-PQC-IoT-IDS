"""Highlights for Internet of Things. usage: subfiles.py OUTDIR"""
import sys,os; from data import *; from docx_util import *
O=sys.argv[1]; I=json.load(open('iot.json')); fr=I['frames']; e_bat=lambda m,b:[lp(d,t,m,b)['total']['med'] for d in DS for t in T]
HL=["One alert is detected, explained, signed and verified in a single timed loop","Explaining the alert is the largest cost with LightGBM; XGBoost cuts it sharply","Instruction counts for Arm builds keep the order of costs seen on x86-64",f"A post-quantum signed test alert needs {fr['mldsa']['zig']} IEEE 802.15.4 frames; ECDSA needs {fr['ecdsa']['zig']}","Near-copies and capture artefacts carry much of the published detection score"]
assert 3<=len(HL)<=5 and all(len(h)<=85 for h in HL),[len(h) for h in HL]
D=Doc(); D.p('**Highlights**'); [D.p('• '+h,None,3) for h in HL]; D.save(O+'/highlights.docx'); print([len(h) for h in HL])
