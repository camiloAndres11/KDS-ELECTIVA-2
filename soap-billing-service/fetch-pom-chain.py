#!/usr/bin/env python3
"""Descarga un POM y toda su cadena de padres + BOMs importados (recursivo).
Uso: python3 fetch-pom-chain.py g:a:v [g:a:v ...]
Sirve para tapar los huecos que deja fetch-deps.py en los BOMs importados:
Maven exige el POM del padre y de cada import para construir el modelo.
"""
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

CENTRAL = "https://repo.maven.apache.org/maven2"
M2 = os.path.expanduser("~/.m2/repository")
seen = set()


def curl_fetch(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return True
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".tmp"
    for _ in range(2):
        r = subprocess.run(["curl", "-sL", "--fail", "--max-time", "60",
                            "-o", tmp, url], capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 0:
            os.replace(tmp, dest)
            return True
        if os.path.exists(tmp):
            os.remove(tmp)
    return False


def strip_ns(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def child_text(elem, name):
    for c in list(elem):
        if strip_ns(c.tag) == name:
            return (c.text or "").strip()
    return ""


def find_path(elem, *names):
    cur = elem
    for n in names:
        nxt = None
        for c in list(cur):
            if strip_ns(c.tag) == n:
                nxt = c
                break
        if nxt is None:
            return None
        cur = nxt
    return cur


def extract_tag(block, tag):
    m = re.search(r"<%s>\s*([^<]+?)\s*</%s>" % (tag, tag), block)
    return m.group(1).strip() if m else ""


def fetch_pom(g, a, v):
    key = (g, a, v)
    if key in seen:
        return
    seen.add(key)
    dest = os.path.join(M2, *g.split("."), a, v, f"{a}-{v}.pom")
    url = f"{CENTRAL}/{g.replace('.', '/')}/{a}/{v}/{a}-{v}.pom"
    if not curl_fetch(url, dest):
        print(f"FALLO: {g}:{a}:{v}")
        return
    print(f"OK: {g}:{a}:{v}")
    with open(dest, encoding="utf-8", errors="replace") as f:
        text = f.read()
    # Extraccion por regex (no parseo XML completo): algunos POMs traen
    # elementos con prefijo sin declarar (<Xlint:all />) que rompen el parser.
    m = re.search(r"<parent>(.*?)</parent>", text, re.S)
    if m:
        fetch_pom(extract_tag(m.group(1), "groupId"),
                  extract_tag(m.group(1), "artifactId"),
                  extract_tag(m.group(1), "version"))
    for dep in re.findall(r"<dependency>(.*?)</dependency>", text, re.S):
        if "<scope>import</scope>" in dep and "<type>pom</type>" in dep:
            fetch_pom(extract_tag(dep, "groupId"),
                      extract_tag(dep, "artifactId"),
                      extract_tag(dep, "version"))


if __name__ == "__main__":
    for spec in sys.argv[1:]:
        g, a, v = spec.split(":")
        fetch_pom(g, a, v)
