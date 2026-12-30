import json, time
from solid import *

from hippy_motion.modal import ModalHip

def landmarks(X):
    from hippy_motion import HipModel
    P=np.array([v for side in 'LR' for v in HipModel(side,adult=True).rest.values()])
    # Project each landmark to the posterior boundary at its nearest grid column.
    return np.array([np.argmin(((X[:,:2]-p[:2])**2).sum(1)+.004*X[:,2]) for p in P])

def simulate(model,d):
    model.reset()
    qs=[model.q.copy()]
    model.prime(d[0])
    for row in d[1:]:
        model.step(1/120,row)
        qs.append(model.q.copy())
    return np.array(qs)

if __name__=='__main__':
    g=grid()
    X,T,*_=g
    B,e,L=reduce(g)
    ids=landmarks(X)
    assert len(set(ids))==38
    np.savez('hippy_motion/modal.npz',eig=e,load=L,basis=B[ids].reshape(114,-1),rest=X[ids].reshape(2,19,3),damping=DAMP)
    model=ModalHip(adult=True)
    np.savez('volume.npz',X=X,T=T,fixed=g[-1],ids=ids)
    report={}
    for kind in ('run','shift','jump'):
        pos,R,d=drive(kind)
        t=time.perf_counter()
        full_u,j=full(g,d)
        t1=time.perf_counter()
        q=simulate(model,d)
        t2=time.perf_counter()
        lite=q@B.reshape(-1,len(e)).T
        lite=lite.reshape(full_u.shape)
        err=np.linalg.norm((full_u-lite)[:,ids],axis=2)*1000
        report[kind]=dict(rms_mm=float(np.sqrt(np.mean(err**2))),max_mm=float(err.max()),min_J=j,
              peak_mm=float(np.linalg.norm(full_u[:,ids],axis=2).max()*1000),
              fem_ms=(t1-t)*1000/480,lite_ms=(t2-t1)*1000/480)
        print(kind,report[kind],flush=True)
        np.savez(kind+'.npz',pos=pos,R=R,d=d,fem=full_u.astype('f4'),lite=lite.astype('f4'))
        np.savetxt(kind+'.csv',np.c_[np.arange(len(d))/120,d,full_u[:,ids].reshape(len(d),-1),lite[:,ids].reshape(len(d),-1)],delimiter=',',fmt='%.9g',
            header=','.join(['time_s']+['drive'+str(i) for i in range(9)]+[f'{a}_{s}{i:02}_{c}_m' for a in ['FEM','Lite'] for s in 'LR' for i in range(19) for c in 'xyz']),comments='')
    u=np.load('run.npz')
    fine,j=full(g,u['d'][:121],steps=80)
    report['half_dt_rms_mm']=float(np.sqrt(np.mean(np.sum((fine[:,ids]-u['fem'][:121,ids])**2,axis=-1)))*1000)
    print(report['half_dt_rms_mm'])
    Path('report.json').write_text(json.dumps(report,indent=2))
