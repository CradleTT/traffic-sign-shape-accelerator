from exp import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
plt.rcParams.update({'font.family':'Liberation Sans','font.size':10})
B,G,Rr='#1f5f99','#2e7d5b','#c0392b'
a=I['tri_03'];g=cross(a);d=l1(g);e=(d>=3).copy();v=np.zeros_like(e);v[2:126,2:126]=1;e&=v
f=feat(d,3);x0,x1,y0,y1=f[6]
# fig stage by stage
fig,ax=plt.subplots(1,4,figsize=(10,2.9))
for A,m,t,vm in zip(ax,(a,np.where(v,g,0),np.where(v,d,0),e),('Ảnh vào (4 bit)','Sau Gaussian cross','Gradient d (0..30)','edge_pixel (d ≥ 3)'),(15,15,15,1)):
    A.imshow(m,cmap='gray',vmin=0,vmax=vm,interpolation='nearest');A.set_title(t);A.set_xticks([]);A.set_yticks([])
fig.tight_layout();fig.savefig('f_stage1.png',dpi=200);plt.close()
# projections
ph,pv=e.sum(1),e.sum(0)
fig=plt.figure(figsize=(7.6,5.4));gs=fig.add_gridspec(2,2,width_ratios=[2.2,1],height_ratios=[2.6,1],wspace=.06,hspace=.08)
A=fig.add_subplot(gs[0,0]);A.imshow(~e,cmap='gray',interpolation='nearest',aspect='auto');A.add_patch(Rectangle((x0-.5,y0-.5),x1-x0+1,y1-y0+1,fill=0,ec=Rr,lw=1.6));A.set_xticks([]);A.set_ylabel('y')
A=fig.add_subplot(gs[0,1]);th=ph.max()>>3;A.barh(range(128),ph,1,color=[G if q>=th else '#bbb' for q in ph]);A.axvline(th,color=Rr,ls='--',lw=1);A.set_ylim(127.5,-.5);A.set_yticks([]);A.set_title(f'P_H[y]: max = {ph.max()}, ngưỡng = {th}',fontsize=10);A.set_xlabel('số pixel edge')
A=fig.add_subplot(gs[1,0]);tv=pv.max()>>3;A.bar(range(128),pv,1,color=[G if q>=tv else '#bbb' for q in pv]);A.axhline(tv,color=Rr,ls='--',lw=1);A.set_xlim(-.5,127.5);A.set_xlabel(f'x      P_V[x]: max = {pv.max()}, ngưỡng = {tv}')
fig.savefig('f_proj.png',dpi=200,bbox_inches='tight');plt.close()
print('proj',ph.max(),th,pv.max(),tv,f)
# row widths of 5 shapes
fig,ax=plt.subplots(1,5,figsize=(10,2.75))
vals=[]
for A,(n,t) in zip(ax,(('tri_03','Tam giác'),('sq_01','Vuông'),('dia_01','Thoi'),('oct_01','Bát giác'),('cir_01','Tròn'))):
    d_=l1(cross(I[n]));e_=(d_>=3)&(v>0);q=feat(d_,3);X0,X1,Y0,Y1=q[6];h=Y1-Y0+1
    A.imshow(~e_,cmap='gray',interpolation='nearest');A.add_patch(Rectangle((X0-.5,Y0-.5),X1-X0+1,h,fill=0,ec=Rr,lw=1))
    for s,c in zip((4,3,2,1),('#e67e22','#8e44ad','#1f77b4','#16a085')):
        yc=Y0+(h>>s);best=(0,0,0)
        for j in range(-2,3):
            y=min(max(yc+j,Y0),Y1);k=np.where(e_[y])[0]
            if len(k): l,r=max(k[0],X0),min(k[-1],X1);best=max(best,(r-l+1,l,r))
        A.plot([best[1],best[2]],[yc,yc],color=c,lw=2.4)
    A.set_title(t,fontsize=11);A.set_xticks([]);A.set_yticks([])
    A.set_xlabel('  '.join(f'{r/q[1]:.2f}' for r in q[2:6]),fontsize=9);vals.append((n,q))
fig.tight_layout();fig.savefig('f_widths.png',dpi=200);plt.close();print(vals)
# ideal profiles
t=np.linspace(0,.6,400);fig,A=plt.subplots(figsize=(7.4,3.7))
A.plot(t,np.ones_like(t),color='#7f8c8d',ls='--',label='Vuông');A.plot(t,np.where(t<=.293,.4142+2*t,1),color=G,ls='-.',label='Bát giác đều');A.plot(t,2*np.sqrt(t*(1-t)),color='#e67e22',label='Tròn');A.plot(t,np.where(t<=.5,2*t,2-2*t),color='#8e44ad',ls=':',lw=2,label='Thoi');A.plot(t,t,color=Rr,label='Tam giác')
for x,q,l in((1/16,11,'r1'),(1/8,7,'r2'),(1/4,14,'r4'),(1/2,13,'r8')):
    A.axvline(x,color='#ccc',lw=.8,zorder=0);A.plot([x-.018,x+.018],[q/16]*2,color='k',lw=3);A.text(x+.022,q/16-.015,f'{q}/16',fontsize=9,weight='bold');A.text(x,1.06,l,ha='center',weight='bold')
A.set_xlabel('vị trí tính từ đỉnh, t = (y − y0) / H');A.set_ylabel('độ rộng hàng / W');A.set_xlim(0,.6);A.set_ylim(0,1.05);A.legend(loc='center left',bbox_to_anchor=(1.01,.5),frameon=False)
for s in('top','right'):A.spines[s].set_visible(False)
fig.savefig('f_prof.png',dpi=200,bbox_inches='tight');plt.close()
# confusion
F=[feat(l1(cross(I[n])),3) for n,_,_ in S]
out=[int(s[2][0]) for s in S]
from collections import Counter;print(sorted(Counter(zip(lab.tolist(),out)).items()))
print('q',[(n,round(q[4]/q[1],3)) for (n,l,_),q in zip(S,F) if l in(2,5)])
