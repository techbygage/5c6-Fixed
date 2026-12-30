#!/usr/bin/env python3
"""Download the fix packages (and dependencies) to build into the firmware."""
import bz2, gzip, hashlib, io, os, re, sys, tarfile, urllib.parse, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'resources/jailbreak/extras')
REPOS = [('http://cydia.skyglow.es/', ''),
         ('http://apt.thebigboss.org/repofiles/cydia/', 'dists/stable/main/binary-iphoneos-arm/')]
WANTED = ['preferenceloader', 'TLSFix', 'Weather & Stocks|WeatherX', 'MapsX', 'iTunesStoreX', 'AssistantX']
HEADERS = {'User-Agent': 'Telesphoreo APT-HTTP/1.0.592', 'X-Firmware': '6.1.4',
           'X-Machine': 'iPhone5,3', 'X-Unique-ID': '0' * 40}
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60).read()

def stanzas(text):
    for block in re.split(r'\n\s*\n', text):
        d = dict(re.findall(r'^([A-Za-z0-9-]+): *(.*)$', block, re.M))
        if 'Package' in d:
            yield d

def index(base, path):
    for name, unpack in (('Packages.bz2', bz2.decompress), ('Packages.gz', gzip.decompress), ('Packages', bytes)):
        try:
            return list(stanzas(unpack(get(base + path + name)).decode('utf-8', 'replace')))
        except Exception as e:
            error = e
    sys.exit('Could not read %s: %s' % (base, error))

def installed():
    """Packages the Cydia bootstrap already provides."""
    have = {'firmware', 'cydia'}
    with tarfile.open(os.path.join(ROOT, 'resources/jailbreak/cydia.tar.gz')) as tar:
        for m in tar:
            if m.name.endswith('var/lib/dpkg/status'):
                for d in stanzas(tar.extractfile(m).read().decode('utf-8', 'replace')):
                    have.add(d['Package'])
            elif 'AutoInstall/' in m.name and m.name.endswith('.deb'):
                have.add(os.path.basename(m.name).split('_')[0])
    with tarfile.open(os.path.join(ROOT, 'resources/jailbreak/substrate.tar')) as tar:
        if any('substrate' in n.lower() for n in tar.getnames()):
            have.add('mobilesubstrate')
    return have

def version_key(v):
    return [(0, int(x), '') if x.isdigit() else (1, 0, x) for x in re.findall(r'\d+|\D+', v)]

def main():
    packages = {}
    for base, path in REPOS:
        for d in index(base, path):
            old = packages.get(d['Package'])
            if not old or (old['base'] == base and version_key(d['Version']) > version_key(old['Version'])):
                packages[d['Package']] = dict(d, base=base)
    queue, missing = [], []
    for want in WANTED:
        names = {norm(n) for n in want.split('|')}
        hits = [p for p, d in packages.items() if norm(p) in names or norm(d.get('Name', '')) in names]
        queue.append(hits[0]) if hits else missing.append(want)
    have, chosen = installed(), {}
    while queue:
        name = queue.pop(0)
        if name in chosen or (name in have and name != 'preferenceloader'):
            continue
        if name not in packages:
            missing.append(name)
            continue
        d = chosen[name] = packages[name]
        for group in filter(None, (d.get('Pre-Depends', '') + ',' + d.get('Depends', '')).split(',')):
            options = [o.split('(')[0].strip() for o in group.split('|') if o.strip()]
            if options and not any(o in have or o in chosen for o in options):
                queue.append(next((o for o in options if o in packages), options[0]))
    if missing:
        sys.exit('Not found: %s\nSkyGlow has: %s' % (', '.join(missing), ', '.join(
            sorted(d.get('Name', p) for p, d in packages.items() if d['base'] == REPOS[0][0]))))
    files = []
    for name, d in chosen.items():
        print('Downloading', name, d['Version'])
        data = get(urllib.parse.urljoin(d['base'], urllib.parse.quote(d['Filename'].lstrip('./'), safe='/%+')))
        for field, algo in (('SHA256', 'sha256'), ('SHA1', 'sha1'), ('MD5sum', 'md5')):
            if field in d:
                if hashlib.new(algo, data).hexdigest() != d[field].lower():
                    sys.exit('Checksum mismatch: ' + name)
                break
        if not data.startswith(b'!<arch>'):
            sys.exit('Not a package file: ' + name)
        files.append(data)
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.deb'):
            os.remove(os.path.join(OUT, f))
    for i, data in enumerate(files):
        with open(os.path.join(OUT, 'extra-%02d.deb' % i), 'wb') as f:
            f.write(data)
    print('Saved %d packages to %s' % (len(files), OUT))

if __name__ == '__main__':
    main()
