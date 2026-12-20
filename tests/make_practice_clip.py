"""Draws app/model/practice.mp4: three drawn cars crossing a virtual camera at EXACTLY 36, 54 and 45 km/h.
A known-answer check anyone can run on their own phone. Drawn, not filmed. Needs cairocffi, numpy, ffmpeg."""
import cairocffi as C,numpy as np,subprocess,math,sys
W,H,FPS,F,HC,BACK=1280,720,30,700.,1.5,12.; HOR=250
P=lambda x,y,z:(W/2+F*x/(y+BACK),HOR+F*(HC-z)/(y+BACK))
CARS=[(36,1,1.5,0.,(.78,.12,.1)),(54,-1,2.4,4.6,(.93,.93,.92)),(45,1,1.4,7.8,(.12,.25,.5))]   # km/h, direction, depth m, enters at s, colour
T=11.6
def poly(c,p,col):
    c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]; c.close_path(); c.set_source_rgb(*col); c.fill()
def bg():
    s=C.ImageSurface(C.FORMAT_RGB24,W,H); c=C.Context(s); g=C.LinearGradient(0,0,0,HOR); g.add_color_stop_rgb(0,.55,.72,.86); g.add_color_stop_rgb(1,.86,.9,.9); c.set_source(g); c.paint()
    c.set_source_rgb(.55,.6,.36); c.rectangle(0,HOR,W,H); c.fill(); r=np.random.default_rng(2)
    for i in range(60): c.set_source_rgb(.2+.1*r.random(),.33+.1*r.random(),.18); c.arc(r.random()*W,HOR-4,14+r.random()*26,0,7); c.fill()
    for x0,w,col in((760,150,(.83,.74,.6)),(960,110,(.75,.5,.42)),(180,120,(.86,.83,.76))): c.set_source_rgb(*col); c.rectangle(x0,HOR-46,w,60); c.fill(); c.set_source_rgb(.45,.25,.2); c.rectangle(x0-8,HOR-60,w+16,16); c.fill(); c.set_source_rgb(.25,.2,.2); c.rectangle(x0+w*.4,HOR-22,w*.18,36); c.fill()
    poly(c,[P(-40,-.8,0),P(40,-.8,0),P(40,4.6,0),P(-40,4.6,0)],(.66,.56,.43)); poly(c,[P(-40,0,0),P(40,0,0),P(40,3.75,0),P(-40,3.75,0)],(.3,.3,.31))
    for x in(-10,10): poly(c,[P(x-.06,0,0),P(x+.06,0,0),P(x+.06,3.75,0),P(x-.06,3.75,0)],(1,1,1))
    return s
def car(c,x,y,d,col):
    k=F/(y+BACK); bx,by=P(x,y,0); c.save(); c.translate(bx,by); c.scale(k*d,-k); dk=tuple(v*.6 for v in col)
    c.set_source_rgba(0,0,0,.45); c.save(); c.scale(1,.06); c.arc(0,0,2.15,0,7); c.restore(); c.fill()
    g=C.LinearGradient(0,1.5,0,.2); g.add_color_stop_rgb(0,*[min(1,v*1.25+.08) for v in col]); g.add_color_stop_rgb(.55,*col); g.add_color_stop_rgb(1,*dk)
    c.move_to(-2.05,.35); c.curve_to(-2.12,.7,-2.08,.92,-1.95,.95); c.line_to(-1.6,1.0); c.curve_to(-1.2,1.42,-.95,1.5,-.4,1.5); c.curve_to(.35,1.5,.55,1.35,1.0,.98); c.curve_to(1.6,.92,2.0,.85,2.08,.62); c.line_to(2.08,.32); c.line_to(-2.05,.28); c.close_path(); c.set_source(g); c.fill()
    c.set_source_rgb(.13,.17,.2); c.move_to(-1.38,1.02); c.curve_to(-1.1,1.36,-.9,1.42,-.42,1.42); c.line_to(-.36,1.02); c.close_path(); c.move_to(-.26,1.02); c.line_to(-.3,1.42); c.curve_to(.25,1.42,.45,1.3,.8,1.02); c.close_path(); c.fill()
    c.set_source_rgb(*dk); c.set_line_width(.025)
    for q in(-1.3,-.3,.75): c.move_to(q,1.); c.line_to(q+.04,.38); c.stroke()
    c.rectangle(-.55,.86,.16,.04); c.rectangle(.48,.86,.16,.04); c.fill()
    c.set_source_rgb(.95,.93,.75); c.move_to(1.82,.8); c.line_to(2.06,.7); c.line_to(2.07,.6); c.line_to(1.8,.66); c.close_path(); c.fill(); c.set_source_rgb(.75,.08,.08); c.rectangle(-2.07,.72,.16,.2); c.fill()
    for q in(-1.28,1.3):
        for rr,cc in((.4,dk),(.335,(.07,.07,.08)),(.21,(.72,.73,.75)),(.07,(.2,.2,.2))): c.set_source_rgb(*cc); c.arc(q,.335,rr,0,7); c.fill()
    c.restore()
out=sys.argv[1]; p=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','bgr0','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','24','-movflags','+faststart',out],stdin=subprocess.PIPE)
B=bg()
for i in range(int(T*FPS)):
    s=C.ImageSurface(C.FORMAT_RGB24,W,H); c=C.Context(s); c.set_source_surface(B); c.paint()
    for v,d,y,t0,col in CARS:
        x=d*(-17+v/3.6*(i/FPS-t0))
        if abs(x)<17: car(c,x,y,d,col)
    p.stdin.write(bytes(s.get_data()))
p.stdin.close(); p.wait(); print('marks',dict(a1=P(-10,0,0),a2=P(-10,3.75,0),b1=P(10,0,0),b2=P(10,3.75,0)))
