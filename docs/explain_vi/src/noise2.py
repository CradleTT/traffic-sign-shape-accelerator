from exp import *
for sig in(0.5,1.0):
    for k,s,g,TT in(('cross',cross,l1,range(3,9)),('none',ident,l1,range(3,11)),('full',full,l1,range(2,7)),('cross+sobel',cross,sob,range(10,30,2))):
        rng=np.random.default_rng(1);acc={t:[] for t in TT}
        for rep in range(10):
            for_ds=[g(s(np.clip(np.rint(I[n]+rng.normal(0,sig,(128,128))),0,15).astype(int))) for n,_,_ in S]
            for t in TT: acc[t].append(score([feat(d,t) for d in for_ds]))
        print(sig,k,{t:round(float(np.mean(v)),1) for t,v in acc.items()})
