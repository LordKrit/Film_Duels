import zipfile,glob,re,sys
P=sorted(glob.glob('/tmp/gd/MD/*.pk3')+glob.glob('/mnt/user-data/uploads/**/*.pk3',recursive=True))
pat=re.compile(sys.argv[1],re.I)
for p in P:
    try:z=zipfile.ZipFile(p)
    except Exception as e:print('bad',p);continue
    r=[n for n in z.namelist() if pat.search(n)]
    if r:print(p,len(r),r[:14])
