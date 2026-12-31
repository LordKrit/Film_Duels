import numpy as np
def local(v):C=v['Rc'];sm=v['sm'];return np.einsum('nji,nj->ni',C,v['g']-sm),np.einsum('nji,nj->ni',C,v['u'])
