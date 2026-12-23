"""Quick offscreen pictures of meshes, for checking work between steps."""
import moderngl,numpy as np
from PIL import Image
ctx=moderngl.create_standalone_context(); ctx.enable(moderngl.DEPTH_TEST)
VS='''#version 330
uniform mat4 m; in vec3 p; in vec3 n; in vec3 c; in vec2 t; out vec3 N,C; out vec2 T; void main(){gl_Position=m*vec4(p,1);N=n;C=c;T=t;}'''
FS='''#version 330
uniform sampler2D s; uniform float tex; uniform float lit; uniform vec3 L; in vec3 N,C; in vec2 T; out vec4 o;
void main(){vec3 a=mix(C,texture(s,T).rgb,tex); float k=mix(1.,.25+.75*max(dot(normalize(gl_FrontFacing?N:-N),L),0.),lit); o=vec4(a*k,1);}'''
P=ctx.program(vertex_shader=VS,fragment_shader=FS)
def tex(img,mip=True):
    a=np.asarray(img); t=ctx.texture((a.shape[1],a.shape[0]),3,a[::-1].tobytes(),alignment=1)
    if mip: t.build_mipmaps()
    t.anisotropy=8; return t
def mesh(v,f,n=None,c=None,t=None,g=None,tx=None,lit=1.):
    from scan import normals
    if n is None: n=normals(v,f)
    if c is None: c=np.full((len(v),3),.75)
    if g is None: g=f; t=np.zeros((len(v),2)) if t is None else t
    a=np.concatenate([v[f],n[f],np.asarray(c)[f],t[g]],2).astype('f4')
    b=ctx.buffer(a.tobytes()); return ctx.vertex_array(P,[(b,'3f 3f 3f 2f','p','n','c','t')]),tx,lit
def draw(ms,yaw,at,half,size=(600,900),pitch=0.):
    w,h=size; fb=ctx.framebuffer(ctx.renderbuffer((w*2,h*2)),ctx.depth_renderbuffer((w*2,h*2))); fb.use(); fb.clear(.12,.12,.13,1)
    cy,sy,cp,sp=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch)
    r=np.array([cy,0,-sy]); fw=np.array([sy*cp,sp,cy*cp]); u=np.cross(fw,r); R=np.stack([r,u,fw])
    M=np.eye(4); M[:3,:3]=np.diag([h/w/half,1/half,-1/3.])@R; M[:3,3]=-M[:3,:3]@np.array(at)
    P['m'].write(M.T.astype('f4').tobytes()); L=r*-.45+u*.55+fw*.7; P['L'].value=tuple(L/np.linalg.norm(L))
    for va,tx,lit in ms:
        P['tex'].value=1. if tx else 0.; P['lit'].value=lit
        if tx: tx.use()
        va.render()
    im=Image.frombytes('RGB',(w*2,h*2),fb.read(components=3)).transpose(Image.FLIP_TOP_BOTTOM).resize((w,h),Image.LANCZOS); fb.release(); return im
def sheet(ims,out,cols=99):
    """Pictures side by side, in rows of `cols`."""
    rows=[ims[i:i+cols] for i in range(0,len(ims),cols)]; W=Image.new('RGB',(max(sum(i.width for i in r) for r in rows),sum(max(i.height for i in r) for r in rows))); y=0
    for r in rows:
        x=0
        for i in r: W.paste(i,(x,y)); x+=i.width
        y+=max(i.height for i in r)
    W.save(out)
FP=ctx.program(vertex_shader=VS,fragment_shader='''#version 330
in vec3 N,C; in vec2 T; out vec4 o; void main(){o=vec4(C,1);}''')
def positions(v,f,yaw,at,half,size,pitch=0.):
    """World position under every pixel, nan where nothing is drawn."""
    w,h=size; ct=ctx.texture((w,h),4,dtype='f4'); fb=ctx.framebuffer(ct,ctx.depth_renderbuffer((w,h))); fb.use(); fb.clear(0,0,0,0)
    cy,sy,cp,sp=np.cos(yaw),np.sin(yaw),np.cos(pitch),np.sin(pitch); r=np.array([cy,0,-sy]); fw=np.array([sy*cp,sp,cy*cp]); u=np.cross(fw,r); R=np.stack([r,u,fw])
    M=np.eye(4); M[:3,:3]=np.diag([h/w/half,1/half,-1/3.])@R; M[:3,3]=-M[:3,:3]@np.array(at); FP['m'].write(M.T.astype('f4').tobytes())
    a=np.concatenate([v[f],v[f]],2).astype('f4'); va=ctx.vertex_array(FP,[(ctx.buffer(a.tobytes()),'3f 3f','p','c')]); va.render()
    o=np.frombuffer(ct.read(),'f4').reshape(h,w,4)[::-1]; fb.release(); return np.where(o[...,3:]>0,o[...,:3],np.nan)
