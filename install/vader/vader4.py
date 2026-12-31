# Vader, fourth pass: puts his new frames into the Film Duels pack that is installed.   vader4.py install | undo
# Only Vader's own frames change (BOTH_VADER_ONE / _TWO). Every other frame, every file and the game itself stay as they are.
import zipfile, os, sys, struct, zlib, array, re, shutil, random
HERE = os.path.dirname(os.path.abspath(__file__))
GD = os.environ.get('GD') or r'D:\Steam\steamapps\common\Jedi Academy\GameData'
NAME = 'zzz_zz_zz_zz_zz_film_duels_vader.pk3'
PACK = os.path.join(GD, 'MD_FilmDuels', NAME)
BACK = os.path.join(GD, 'backup-before-vader-pass4')
FRAMES = 16435
class Stop(Exception): pass
def say(s): print('  ' + s, flush=True)

def clips(nb):
    p = os.path.join(HERE, 'clips', '%d.vfc' % nb)
    if not os.path.isfile(p): return None
    d = zlib.decompress(open(p, 'rb').read()); _, nb, n, k, _ = struct.unpack_from('<4s4i', d); o = 20; bones = []
    for _ in range(nb): bones.append((d[o:o + 64].split(b'\0')[0].decode('latin1').lower(), struct.unpack_from('<i', d, o + 64)[0], struct.unpack_from('<12f', d, o + 68))); o += 116
    pool = d[o:o + 14 * k]; o += 14 * k; a = array.array('I'); a.frombytes(d[o:])
    if len(a) != n * nb or n != 2 * FRAMES: raise Stop('clips\\%d.vfc is damaged' % nb)
    return bones, a, pool

def widen(b):
    t = bytearray(len(b) // 3 * 4)
    for k in range(3): t[k::4] = b[k::3]
    a = array.array('I'); a.frombytes(bytes(t)); return a
def narrow(a):
    b = a.tobytes(); t = bytearray(len(a) * 3)
    for k in range(3): t[k::3] = b[k::4]
    return bytes(t)

def renew(d, first, new, who):
    """the skeleton file d with frames first .. first + 2 * FRAMES replaced"""
    if d[:4] != b'2LGA': raise Stop(who + ' is no skeleton file')
    n, of, nb, op, os_, oe = struct.unpack_from('<iiiiii', d, 76)
    if not (os_ < of < op <= oe == len(d) and of + n * nb * 3 <= op) or first + 2 * FRAMES > n: raise Stop(who + ' is laid out in a way this program does not know')
    bones, idx, pool = new
    for i in range(nb):
        o = 100 + struct.unpack_from('<i', d, 100 + 4 * i)[0]; q = struct.unpack_from('<12f', d, o + 72)
        if d[o:o + 64].split(b'\0')[0].decode('latin1').lower() != bones[i][0] or struct.unpack_from('<i', d, o + 68)[0] != bones[i][1] or max(abs(x - y) for x, y in zip(q, bones[i][2])) > .01: raise Stop(who + ' has other bones than these clips')
    a = widen(d[of:of + n * nb * 3]); s, e = first * nb, (first + 2 * FRAMES) * nb
    # the bone poses only Vader's old frames used go out, his new ones come in: the file does not grow with every pass
    cnt = (oe - op) // 14; used = bytearray(cnt)
    for part in (a[:s], a[e:]):
        for x in set(part): used[x] = 1
    m = array.array('I', bytes(4 * cnt)); k = 0; keep = []; i = 0
    while i < cnt:
        i = used.find(1, i)
        if i < 0: break
        j = used.find(0, i); j = cnt if j < 0 else j
        m[i:j] = array.array('I', range(k, k + j - i)); keep.append(d[op + 14 * i:op + 14 * j]); k += j - i; i = j
    if k + len(pool) // 14 >= 1 << 24: raise Stop(who + ' has no room for the new frames')
    r = array.array('I')
    for part in (a[:s], None, a[e:]):
        if part is None: r.extend([x + k for x in idx]); continue
        for c in range(0, len(part), 1 << 20): r.extend([m[x] for x in part[c:c + (1 << 20)]])
    head = bytearray(d[:of]) + narrow(r); head += bytes(-len(head) % 4); np_ = len(head); keep.append(pool)
    struct.pack_into('<i', head, 88, np_); body = b''.join(keep); struct.pack_into('<i', head, 96, np_ + len(body)); out = bytes(head) + body
    rnd = random.Random(4)                                      # every kind of old frame is still the same pose
    for f in [0, first - 1, n - 1] + [rnd.randrange(n) for _ in range(4000)]:
        if first <= f < first + 2 * FRAMES: continue
        for b in range(0, nb):
            x, y = a[f * nb + b], r[f * nb + b]
            if d[op + 14 * x:op + 14 * x + 14] != out[np_ + 14 * y:np_ + 14 * y + 14]: raise Stop(who + ': an old frame changed')
    return out

def install():
    if not os.path.isfile(PACK): raise Stop('Vader\'s pack is not in MD_FilmDuels: ' + PACK)
    old = os.path.join(BACK, NAME); tmp = PACK + '.part'
    if shutil.disk_usage(GD).free < 1.5e9: raise Stop('less than 1.5 GB free on the drive of the game')
    if not os.path.exists(old):
        os.makedirs(BACK, exist_ok=True); shutil.copy2(PACK, old + '.part'); os.replace(old + '.part', old)
        say('backup: GameData\\backup-before-vader-pass4')
    done = 0
    try:
        with zipfile.ZipFile(PACK) as Z, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=2) as Y:
            for i in Z.infolist():
                b = Z.read(i)
                if i.filename.lower().endswith('.gla'):
                    c = Z.read(i.filename[:i.filename.rindex('/')] + '/animation.cfg').decode('latin1'); r = {}
                    for q in re.finditer(r'(?mi)^[ \t]*BOTH_VADER_(ONE|TWO)[ \t]+(\d+)[ \t]+(\d+)', c): r[q.group(1).upper()] = (int(q.group(2)), int(q.group(3)))
                    if len(r) == 2:
                        if r['ONE'][1] != FRAMES or r['TWO'] != (r['ONE'][0] + FRAMES, FRAMES): raise Stop('Vader\'s clips are not where they should be in ' + i.filename)
                        nb = struct.unpack_from('<i', b, 84)[0]; v = clips(nb); who = i.filename.split('/')[-2]
                        if not v: raise Stop('there are no clips for ' + who)
                        b = renew(b, r['ONE'][0], v, who); done += 1; say('%-30s new' % who)
                Y.writestr(i.filename, b)
        if not done: raise Stop('there was no Vader in the pack')
        with zipfile.ZipFile(tmp) as Y:
            bad = Y.testzip()
            if bad: raise Stop('the new pack is damaged: ' + bad)
        os.replace(tmp, PACK)
    finally:
        if os.path.exists(tmp): os.remove(tmp)
    say('done: %d skeletons, %d MB' % (done, os.path.getsize(PACK) // 1000000))

def undo():
    old = os.path.join(BACK, NAME)
    if not os.path.isfile(old): raise Stop('there is no backup, so nothing was installed yet')
    shutil.copy2(old, PACK + '.part'); os.replace(PACK + '.part', PACK); say('the pack from before is back')

try: {'install': install, 'undo': undo}[sys.argv[1].strip()]()
except Stop as e: print('\n  ' + str(e)); sys.exit(1)
except PermissionError as e: print('\n  a file is in use: %s\n  Close the game and the launcher, then try again.' % e.filename); sys.exit(1)
