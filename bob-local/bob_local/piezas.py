"""Downloads the pieces: it goes on where it was, checks the fingerprint that each page publishes, and writes down what it installed. Nothing is downloaded until get() is called."""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tarfile, time, urllib.request as U, zipfile
OS = 'nt' if os.name == 'nt' else 'linux' if sys.platform.startswith('linux') else sys.platform
AGENT = {'User-Agent': 'framelore'}


def state(root, new=None):
    f = os.path.join(root, 'installed.json')
    if new is not None:
        os.makedirs(root, exist_ok=True)
        with open(f + '.tmp', 'w', encoding='utf-8') as h: json.dump(new, h, indent=1)
        os.replace(f + '.tmp', f); return new
    try: return json.load(open(f, encoding='utf-8'))
    except (OSError, ValueError): return {}


def ask(url): return json.load(U.urlopen(U.Request(url, headers=AGENT), timeout=30))


def source(f):
    """Address, fingerprint and version of a file as its page publishes them today."""
    if f.get('github'):
        r = ask('https://api.github.com/repos/%s/releases/%s' % (f['github'], 'tags/' + f['tag'] if f.get('tag') else 'latest')); a = next((a for a in r['assets'] if re.search(f['asset'], a['name'])), None)
        if not a: raise ValueError('%s no longer publishes this file' % f['github'])
        return a['browser_download_url'], (a.get('digest') or '').replace('sha256:', '') or None, r['tag_name']
    if f.get('hf'):
        r = next((s for s in ask('https://huggingface.co/api/models/%s?blobs=true' % f['hf'][0])['siblings'] if s['rfilename'] == f['hf'][1]), None)
        if not r: raise ValueError('%s no longer publishes this file' % f['hf'][0])
        return f['url'], (r.get('lfs') or {}).get('sha256'), (r.get('lfs') or {}).get('sha256', '')[:12]
    return f['url'], f.get('sha256'), f.get('version')


class Stopped(Exception): pass


def download(url, to, sha, tell=lambda done, total: 0, stop=lambda: False):
    """To a .part file that goes on where it was. It only takes its real name if the fingerprint is the published one."""
    os.makedirs(os.path.dirname(to), exist_ok=True); part = to + '.part'
    for fresh in (False, True):
        have = os.path.getsize(part) if os.path.exists(part) and not fresh else 0; q = U.Request(url, headers={**AGENT, **({'Range': 'bytes=%d-' % have} if have else {})})
        try: r = U.urlopen(q, timeout=60)
        except U.HTTPError as e:
            if e.code != 416: raise
            r = None   # it was already complete
        if r:
            if have and r.status != 206: have = 0
            total = have + int(r.headers.get('Content-Length') or 0)
            if shutil.disk_usage(os.path.dirname(to)).free < total - have + 2e9: raise OSError('not enough space on this disk')
            with r, open(part, 'ab' if have else 'wb') as h:
                while b := r.read(1 << 20):
                    if stop(): raise Stopped
                    h.write(b); have += len(b); tell(have, total)
            if have < total: raise OSError('the connection was cut; try again and it goes on from there')
        if not sha: break
        d = hashlib.sha256()
        with open(part, 'rb') as h:
            while b := h.read(1 << 22): d.update(b)
        if d.hexdigest() == sha: break
        os.remove(part)   # damaged: once more from the start
    else: raise ValueError('the file arrived damaged twice; nothing was installed')
    os.replace(part, to); return to


def unpack(f, folder):
    os.makedirs(folder, exist_ok=True)
    if f.endswith('.zip'):
        with zipfile.ZipFile(f) as z:
            for i in z.infolist():
                p, m = z.extract(i, folder), i.external_attr >> 16 & 0o777
                if OS != 'nt' and m & 0o111 and not i.is_dir(): os.chmod(p, m)   # zipfile forgets which ones are programs
    elif f.endswith(('.tar.xz', '.tgz')):
        with tarfile.open(f) as t: t.extractall(folder, filter='data')
    elif re.search(r'\.(7z|7z\.exe|tar\.\w+)$', f): subprocess.run([os.path.join(os.environ['SystemRoot'], 'System32', 'tar.exe') if OS == 'nt' else 'tar', '-xf', f, '-C', folder], check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))   # .7z, .zst and the .7z.exe of Git
    else: os.chmod(f, 0o755); return   # a loose program, like Bob
    os.remove(f)


def get(files, root, tell=lambda f, done, total: 0, stop=lambda: False):
    """Downloads the missing files of plan(), one at a time, and writes down each one as soon as it is ready."""
    for f in files:
        if 'ollama' in f:
            exe = shutil.which('ollama') or next(iter(glob.glob(os.path.join(root, 'programs', 'ollama', '*', 'ollama.exe' if OS == 'nt' else 'bin/ollama'))), None)
            if not exe: raise ValueError('Ollama has to be installed first')
            no = {'creationflags': getattr(subprocess, 'CREATE_NO_WINDOW', 0), 'stdout': subprocess.DEVNULL, 'stderr': subprocess.DEVNULL}; own = subprocess.run([exe, 'list'], **no).returncode and subprocess.Popen([exe, 'serve'], **no); own and time.sleep(4)   # without its own installer nobody has started it
            try: subprocess.run([exe, 'pull', f['ollama']], check=True, **no)
            finally: own and own.terminate()
            continue
        url, sha, version = source(f); t = lambda d, n, f=f: tell(f, d, n)
        if not f['to'].startswith('programs/'):
            to = os.path.join(root, *f['to'].split('/')); download(url, to, sha, t, stop); S = state(root); S.setdefault('models', {})[f['to']] = {'sha256': sha, 'hf': f.get('hf')}; state(root, S); continue
        n = f['to'].split('/')[1]; folder = os.path.join(root, 'programs', n, version); a = download(url, os.path.join(folder, url.split('/')[-1]), sha, t, stop)
        if f.get('unpack'): unpack(a, folder)
        S = state(root); o = S.get(n, {}); S[n] = {'version': version, 'folder': folder, 'github': f.get('github'), 'files': [*(o.get('files', []) if o.get('version') == version else []), f.get('asset') or url.split('/')[-1]]}; state(root, S)   # the previous version stays in its folder until the person deletes it
