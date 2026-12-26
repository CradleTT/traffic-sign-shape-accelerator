import os,sys,itertools,numpy as np
# Goc repo (dataset/ chi co tren may tac gia, khong commit)
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'))
sys.path.insert(0,os.path.join(ROOT,'golden_model'))
import stage1_golden as g1, stage2_golden as g2
S=[]
for l in open(os.path.join(ROOT,'dataset','tb_expected.txt')):
    p=l.split(); S.append((p[0],int(p[1]),[int(v) for v in p[2:]]))
I={n:np.array(g1.load_hex(os.path.join(ROOT,'dataset','hex',n+'.hex')),int) for n,_,_ in S}
def sh(a,dy,dx): return np.roll(a,(-dy,-dx),(0,1))
def cross(a): return (4*a+sh(a,-1,0)+sh(a,1,0)+sh(a,0,-1)+sh(a,0,1)+4)>>3
def full(a):
    s=4*a+2*(sh(a,-1,0)+sh(a,1,0)+sh(a,0,-1)+sh(a,0,1))+sum(sh(a,i,j) for i in(-1,1) for j in(-1,1)); return (s+8)>>4
def box(a): return (sum(sh(a,i,j) for i in(-1,0,1) for j in(-1,0,1))*2+9)//18
def med(a): return np.sort(np.stack([sh(a,i,j) for i in(-1,0,1) for j in(-1,0,1)]),0)[4]
ident=lambda a:a
def gxy(a): return sh(a,0,1)-sh(a,0,-1), sh(a,1,0)-sh(a,-1,0)
def l1(a): x,y=gxy(a); return abs(x)+abs(y)
def l2(a): x,y=gxy(a); return np.sqrt(x*x+y*y)
def linf(a): x,y=gxy(a); return np.maximum(abs(x),abs(y))
def sob(a):
    x=sum(w*(sh(a,i,1)-sh(a,i,-1)) for i,w in((-1,1),(0,2),(1,1)))
    y=sum(w*(sh(a,1,i)-sh(a,-1,i)) for i,w in((-1,1),(0,2),(1,1))); return abs(x)+abs(y)
def lap(a): return abs(4*a-sh(a,-1,0)-sh(a,1,0)-sh(a,0,-1)-sh(a,0,1))
def feat(d,t,trim=3,band=2,prof='ext'):
    e=np.zeros((128,128),bool); e[2:126,2:126]=(d>=t)[2:126,2:126]
    ph,pv=e.sum(1),e.sum(0)
    if ph.max()==0: return (0,)
    th=max(1,ph.max()>>trim) if trim is not None else 1; tv=max(1,pv.max()>>trim) if trim is not None else 1
    ys=np.where(ph>=th)[0]; xs=np.where(pv>=tv)[0]; x0,x1,y0,y1=xs[0],xs[-1],ys[0],ys[-1]; w,h=x1-x0+1,y1-y0+1
    if w<16 or h<16: return (0,)
    if w>2*h or h>2*w: return (7,)
    r=[]
    for s in(4,3,2,1):
        yc=y0+(h>>s); b=0
        for j in range(-band,band+1):
            k=np.where(e[min(max(yc+j,y0),y1)])[0]
            if len(k): b=max(b,min(k[-1],x1)-max(k[0],x0)+1)
        r.append(int(b))
    return (None,int(w),*r,(int(x0),int(x1),int(y0),int(y1)))
lab=np.array([l for _,l,_ in S])
Q=np.arange(1,17)
def score(F,q=(13,11,7,14)):
    out=[]
    for f in F:
        if f[0] is not None: out.append(f[0]);continue
        _,w,r1,r2,r4,r8,_b=f
        out.append(1 if 16*r8<q[0]*w else 3 if 16*r1>=q[1]*w else 4 if 16*r2<q[2]*w else 5 if 16*r4<q[3]*w else 2)
    return int((np.array(out)==lab).sum())
def tune(F):
    M=np.zeros((16,16,16,16),int);qm,qt,qd,qo=np.meshgrid(Q,Q,Q,Q,indexing='ij')
    for f,l in zip(F,lab):
        if f[0] is not None: M+=int(f[0]==l);continue
        _,w,r1,r2,r4,r8,_b=f
        c=np.where(16*r8<qm*w,1,np.where(16*r1>=qt*w,3,np.where(16*r2<qd*w,4,np.where(16*r4<qo*w,5,2)))); M+=(c==l)
    return int(M.max())
if __name__=='__main__':
    F=[feat(l1(cross(I[n])),3) for n,_,_ in S]
    bad=0
    for (n,l,e),f in zip(S,F):
        if f[0] is None: bad+= (list(f[6])+list(f[2:6]))!=e[1:]
    print('mismatch vs tb_expected',bad,'base',score(F),tune(F))
    V={'cross+L1':(cross,l1,range(1,9)),'none+L1':(ident,l1,range(1,9)),'full+L1':(full,l1,range(1,9)),'box+L1':(box,l1,range(1,9)),'median+L1':(med,l1,range(1,9)),
       'cross+L2':(cross,l2,[1,1.5,2,2.5,3,3.5,4,5,6]),'cross+Linf':(cross,linf,range(1,8)),'cross+Sobel':(cross,sob,range(4,33)),'none+Sobel':(ident,sob,range(4,33)),'cross+Lap':(cross,lap,range(1,8))}
    for k,(s,g,T) in V.items():
        D=[g(s(I[n])) for n,_,_ in S]; a=[];
        for t in T:
            G=[feat(d,t) for d in D]; a.append((score(G),tune(G),t))
        ep=[ (d>=3)[2:126,2:126].mean() for d in D]
        print(k,'fixed q best',max(a),'| tuned best',max((b,x,t) for x,b,t in a),'|',[(t,x,b) for x,b,t in a][:9] if len(a)<10 else [(t,x,b) for x,b,t in a if t in(10,12,14)], flush=True)
    D=[l1(cross(I[n])) for n,_,_ in S]
    for tr in(None,1,2,3,4,5):
        G=[feat(d,3,trim=tr) for d in D];print('trim',tr,score(G),tune(G))
    for b in(0,1,2,3):
        G=[feat(d,3,band=b) for d in D];print('band',b,score(G),tune(G))
