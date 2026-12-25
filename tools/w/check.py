import sys;from lib import *
z=np.load(sys.argv[1]);M=z['M'].astype(float);F=z['F']
for w in(0,1):
    m=M[w];tip=bpt(m)+bdr(m)*38;v=np.linalg.norm(np.diff(tip,axis=0),axis=1)*30/36;print('MS'[w],'tip m/s',np.percentile(v,[50,90,99,100]).round(1))
    for n in('thoracic','rhand','rhumerus','rradius','lhumerus','lradius','lhand','cranium','ltibia','ltalus','pelvis'):
        b=I(n);p=G.par[b];L=np.linalg.inv(m[:,p])@m[:,b] if p>0 else m[:,b];Rm=L[:,:3,:3];d=np.einsum('nji,njk->nik',Rm[:-1],Rm[1:]);a=np.degrees(np.arccos(np.clip((np.trace(d,axis1=1,axis2=2)-1)/2,-1,1)));j=np.where((a[1:-1]>14)&(a[1:-1]>3*np.maximum(a[:-2],a[2:])))[0]+1
        print('  %-9s deg/frame p50 %.1f p99 %.0f max %.0f at %d | jumps %d %s'%(n,np.median(a),np.percentile(a,99),a.max(),F[a.argmax()],len(j),F[j][:8]),end='')
        q=pt(m,b);acc=np.linalg.norm(np.diff(q,2,axis=0),axis=1);print(' acc p99 %.1f'%np.percentile(acc,99))
    for n in('ltalus','rtalus'):
        q=pt(m,I(n));st=q[:,2]<q[:,2].min()+.25;s=np.linalg.norm(np.diff(q[:,:2],axis=0),axis=1);print('  foot slide',n,np.percentile(s[st[1:]&st[:-1]],[50,95,100]).round(2))
