"""Draws the Ripcord cursor: a symmetrical glass arrow. Writes cursor.svg (the picture) and glow.svg (its soft outline, white, tinted by the app)."""
from math import cos, sin, radians as r
AXIS, HALF, WING, TAIL = 51, 25, 372, 452
def at(d, a): return 70 + d * cos(r(a)), 62 + d * sin(r(a))
def shape(tip, wing, tail, half, waist, bow):
    p = [at(tip, AXIS), at(wing, AXIS - half), at(tail, AXIS), at(wing, AXIS + half)]
    q = [at(wing * .56, AXIS - half + bow), at(waist, AXIS - 9.5), at(waist, AXIS + 9.5), at(wing * .56, AXIS + half - bow)]
    f = lambda c: "%.1f %.1f" % c
    return f"M{f(p[0])}Q{f(q[0])} {f(p[1])}Q{f(q[1])} {f(p[2])}Q{f(q[2])} {f(p[3])}Q{f(q[3])} {f(p[0])}Z"
OUT, IN = shape(0, WING, TAIL, HALF, 292, 4.2), shape(38, WING - 34, TAIL - 52, HALF - 3.6, 272, 3.6)
SVG = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 480"><defs>
<linearGradient id="body" x1=".1" y1="0" x2=".75" y2="1"><stop offset="0" stop-color="#FFD2A0"/><stop offset=".38" stop-color="#FF9A4D"/><stop offset=".72" stop-color="#F9731F"/><stop offset="1" stop-color="#E4570F"/></linearGradient>
<linearGradient id="rim" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F58A3C"/><stop offset=".5" stop-color="#D9500F"/><stop offset="1" stop-color="#C2410C"/></linearGradient>
<linearGradient id="lit" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".45" stop-color="#FFE3C2" stop-opacity=".55"/><stop offset="1" stop-color="#FFD166" stop-opacity=".9"/></linearGradient>
<linearGradient id="gloss" x1="0" y1="0" x2=".6" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<radialGradient id="warm" cx=".62" cy=".66" r=".32"><stop offset="0" stop-color="#FFB454" stop-opacity=".85"/><stop offset="1" stop-color="#FFB454" stop-opacity="0"/></radialGradient>
<filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="7"/></filter><clipPath id="in"><path d="{OUT}"/></clipPath></defs>
<path d="{OUT}" fill="url(#body)" stroke="url(#rim)" stroke-width="13" stroke-linejoin="round"/>
<g clip-path="url(#in)"><path d="{OUT}" fill="url(#warm)"/><path d="{OUT}" fill="none" stroke="#B93A06" stroke-opacity=".55" stroke-width="26" filter="url(#soft)"/>
<path d="M{70+20} {62+22}L{at(330,AXIS-HALF)[0]:.0f} {at(330,AXIS-HALF)[1]:.0f}Q{at(215,AXIS-3)[0]:.0f} {at(215,AXIS-3)[1]:.0f} {at(250,AXIS+HALF)[0]:.0f} {at(250,AXIS+HALF)[1]:.0f}Z" fill="url(#gloss)" filter="url(#soft)" opacity=".7"/></g>
<path d="{IN}" fill="none" stroke="url(#lit)" stroke-width="5" stroke-linejoin="round"/></svg>'''
GLOW = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 480"><defs><filter id="a" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="17"/></filter><filter id="b" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter></defs>
<g fill="#fff" stroke="#fff" stroke-linejoin="round"><path d="{OUT}" stroke-width="42" filter="url(#a)" opacity=".85"/><path d="{OUT}" stroke-width="22" filter="url(#b)" opacity=".8"/></g></svg>'''
if __name__ == "__main__":
    open("cursor.svg", "w").write(SVG); open("glow.svg", "w").write(GLOW)
