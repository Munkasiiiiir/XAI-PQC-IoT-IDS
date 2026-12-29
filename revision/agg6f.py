"""LoRa airtime and frame counts."""
import math
def toa(sf,pl): ts=2**sf/125000; de=sf>=11; return (12.25+8+max(math.ceil((8*pl-4*sf+28+16)/(4*(sf-2*de)))*5,0))*ts
def lora(b,sf,n): full,r=divmod(b,n); return full+(r>0),full*toa(sf,n+13)+(toa(sf,r+13) if r else 0)
