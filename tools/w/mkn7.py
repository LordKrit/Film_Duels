import re,sys
L=open('/tmp/hx9/n7.txt').read().split('\n');o=[];keep=set(eval(sys.argv[1]))
for l in L:
    if l.startswith('shot'):
        i=int(re.search(r'n7_(\d+)',l).group(1))
        if i in keep:o.append(l.replace('n7_','nv_'))
        elif i+1 in keep or i+2 in keep:o.append('frames 1')
        continue
    o.append(l)
open('/tmp/hx9/nv.txt','w').write('\n'.join(o))
