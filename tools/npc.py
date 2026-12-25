import zipfile,glob,re,sys
P=sorted(glob.glob('/mnt/user-data/uploads/**/*.pk3',recursive=True)+glob.glob('/tmp/gd/MD/*.pk3'))
seen=set()
for p in P:
    z=zipfile.ZipFile(p)
    for n in z.namelist():
        if n.lower().endswith('.npc'):
            t=z.read(n).decode('latin1')
            for m in re.finditer(r'(?m)^\s*([\w\-]+)\s*(?://[^\n]*)?\s*\{([^}]*)\}',t):
                if re.search(sys.argv[1],m[1]+' '+' '.join(re.findall(r'(?i)playermodel\s+(\S+)',m[2])),re.I):
                    b=dict((a.lower(),c.strip()) for a,c in re.findall(r'(?m)^\s*(\w+)\s+([^\n/]+)',m[2]))
                    k=(m[1],b.get('playermodel'))
                    if k in seen:continue
                    seen.add(k);print(p.split('/')[-1],n.split('/')[-1],m[1],{x:b.get(x) for x in('playermodel','customskin','saber','sabercolor','saberstyle','class','playerteam','scale','height','surfoff')})
