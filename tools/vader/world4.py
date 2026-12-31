# world4.py: Vader is 1.13 times as tall in the game (his npc files), the men around him about 1.0. His clips are drawn 1.13 times larger from the floor up, and the duel code sets the two men 1.065 times as far apart.
# So everything is solved in his own scale: he stays as his skeleton is, the other man, his blade and the way between them shrink accordingly.
import numpy as np
SC=1.13;DS=(SC+1.0)/2;ZF=3.53;K=36.5
def build(B,PT):
    '''B: base arrays in table units (z + 27.53). returns {(role of Vader): dict} : his borrowed bodies in his scale, the other man and all blades mapped'''
    out={}
    for w in(0,1):
        pv=PT[:,w*4:w*4+2];po=PT[:,(1-w)*4:(1-w)*4+2];D={}
        def own(x):y=x.astype(float).copy();y[:,:2]+=pv*DS/SC-pv;return y
        def opp(x):y=x.astype(float).copy();y[:,:2]=(DS*po+(x[:,:2]-po))/SC;y[:,2]=ZF+(x[:,2]-ZF)/SC;return y
        for k in B.files:
            if k=='P':continue
            f,r,n=k.split('_',2);r=int(r);x=B[k]
            if x.ndim>=3 or n=='u':D[k]=x.astype(float);continue
            if n=='g':D[k]=opp(x);D[k+'_own']=own(x) if r==w else None
            else:D[k]=own(x) if r==w else opp(x)
        out[w]=(D,own,opp)
    return out
