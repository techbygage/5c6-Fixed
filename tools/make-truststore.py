#!/usr/bin/env python3
"""Build an iOS 6 TrustStore.sqlite3 from the root certificates on tlsroot.litten.ca.

Database layout and subject format follow ADVTOOLS/ADVTrustStore.
usage: python3 tools/make-truststore.py [folder-with-DER-files]
"""
import base64, hashlib, os, sqlite3, sys, urllib.request

BASE = "https://tlsroot.litten.ca/"
NAMES = """AmazonRootCA1.cer AmazonRootCA2.cer AmazonRootCA3.cer AmazonRootCA4.cer
AppleIncRootCertificate.cer AppleRootCA-G2.cer AppleRootCA-G3.cer comodoRSA.cer comodoECC.cer
DigiCertGlobalRootG2.crt DigiCertGlobalRootG3.crt DigiCertHighAssuranceEVRootCA.crt
entrust_ec1_ca.cer entrust_g2_ca.cer GeoTrustPCA.crt GeoTrustPCA-G2.crt GeoTrustPCA-G3.crt
globalsign/roote46.crt globalsign/Root-R3.crt globalsign/gsr4.crt globalsign/Root-R5.crt
globalsign/root-r6.crt globalsign/rootr46.crt gts/r1.crt gts/r2.crt gts/r3.crt gts/r4.crt
isrgrootx1.der isrg-root-x2.der SFSRootCAG2.cer USERTrustRSACertificationAuthority.crt
USERTrustECCCertificationAuthority.crt""".split()
TRUST_ROOT = (b'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
              b'"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0">\n<array/>\n</plist>\n')

def to_der(data, name):
    """Accept DER or PEM; name the file if it is neither."""
    begin, end = b"-----BEGIN CERTIFICATE-----", b"-----END CERTIFICATE-----"
    if begin in data:
        data = base64.b64decode(data.split(begin, 1)[1].split(end, 1)[0])
    try:
        subject(data)
    except (ValueError, IndexError):
        sys.exit("%s is not a certificate. It starts with: %r" % (name, data[:60]))
    return data

def read(data, pos):
    """Return (tag, content, end) of the DER element at pos."""
    tag, length, pos = data[pos], data[pos + 1], pos + 2
    if length & 0x80:
        count = length & 0x7f
        length, pos = int.from_bytes(data[pos:pos + count], "big"), pos + count
    if pos + length > len(data):
        raise ValueError("truncated certificate")
    return tag, data[pos:pos + length], pos + length

def encode(tag, content):
    size = len(content)
    if size < 0x80:
        head = bytes([tag, size])
    else:
        raw = size.to_bytes((size.bit_length() + 7) // 8, "big")
        head = bytes([tag, 0x80 | len(raw)]) + raw
    return head + content

def normalize(content):
    out, pos = b"", 0
    while pos < len(content):
        tag, value, pos = read(content, pos)
        if tag & 0x20:
            value = normalize(value)
        elif tag == 0x13:  # PrintableString
            value = value.upper()
        out += encode(tag, value)
    return out

def subject(der):
    tag, cert, end = read(der, 0)
    if tag != 0x30 or end != len(der):
        raise ValueError("not a DER certificate")
    tbs = read(cert, 0)[1]
    fields, pos = [], 0
    while pos < len(tbs):
        tag, value, pos = read(tbs, pos)
        if tag != 0xa0:  # skip the optional version
            fields.append(value)
    return normalize(fields[4])  # serial, algorithm, issuer, validity, subject

def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    if folder:
        certs = [to_der(open(os.path.join(folder, n), "rb").read(), n) for n in sorted(os.listdir(folder))]
    else:
        certs = []
        for name in NAMES:
            print("Downloading", name)
            certs.append(to_der(urllib.request.urlopen(BASE + name, timeout=30).read(), name))
    rows = [(hashlib.sha1(c).digest(), subject(c), TRUST_ROOT, c) for c in certs]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "jailbreak", "TrustStore.sqlite3")
    if os.path.exists(out):
        os.remove(out)
    db = sqlite3.connect(out)
    db.execute("CREATE TABLE tsettings(sha1 BLOB NOT NULL DEFAULT '', subj BLOB NOT NULL DEFAULT '', tset BLOB, data BLOB, PRIMARY KEY(sha1))")
    db.execute("CREATE INDEX isubj ON tsettings(subj)")
    db.executemany("INSERT OR REPLACE INTO tsettings VALUES(?,?,?,?)", rows)
    db.commit()
    print("Wrote %d certificates to %s" % (db.execute("SELECT count(*) FROM tsettings").fetchone()[0], os.path.normpath(out)))
    db.close()

if __name__ == "__main__":
    main()
