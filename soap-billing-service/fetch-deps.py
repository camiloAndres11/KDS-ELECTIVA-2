#!/usr/bin/env python3
"""Descarga con curl (que SI atraviesa el proxy de salida) todos los
artefactos Maven necesarios para compilar soap-billing-service, y los deja
en ~/.m2/repository con el layout estandar, para luego compilar OFFLINE
con `mvn -o clean install`.

Por que existe: el cliente HTTP de Maven (wagon y transporte nativo) no
logra atravesar el proxy de salida de esta VM (el proxy exige IPv6 y
Maven resuelve el host a IPv4 / ignora el proxy de settings.xml), mientras
que curl si funciona. Este script reimplementa la resolucion minima:
recorre POMs (padres, dependencyManagement/BOM, dependencias y plugins)
y descarga la UNION de todos los (groupId, artifactId, version) alcanzables,
asi la resolucion offline de Maven encuentra la version que elija.

Uso: python3 fetch-deps.py
"""
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import deque

CENTRAL = "https://repo.maven.apache.org/maven2"
M2 = os.path.expanduser("~/.m2/repository")
PROJECT = os.path.expanduser("~/workspace/electiva-drive/soap-billing-service")
MAX_ATTEMPTS = 2

failures = []


def log(msg):
    print(msg, flush=True)


def curl_fetch(url, dest):
    """Descarga url a dest con curl. Devuelve True si ok."""
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return True
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".tmp"
    for _ in range(MAX_ATTEMPTS):
        r = subprocess.run(
            ["curl", "-sL", "--fail", "--max-time", "60", "-o", tmp, url],
            capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 0:
            os.replace(tmp, dest)
            return True
        if os.path.exists(tmp):
            os.remove(tmp)
    return False


def artifact_path(g, a, v, ext):
    return os.path.join(M2, *g.split("."), a, v, f"{a}-{v}.{ext}")


def fetch_pom(g, a, v):
    dest = artifact_path(g, a, v, "pom")
    url = f"{CENTRAL}/{g.replace('.', '/')}/{a}/{v}/{a}-{v}.pom"
    if curl_fetch(url, dest):
        return dest
    failures.append(f"POM {g}:{a}:{v}")
    return None


def fetch_jar(g, a, v):
    dest = artifact_path(g, a, v, "jar")
    url = f"{CENTRAL}/{g.replace('.', '/')}/{a}/{v}/{a}-{v}.jar"
    if curl_fetch(url, dest):
        return True
    failures.append(f"JAR {g}:{a}:{v}")
    return False


def strip_ns(tag):
    return tag.split("}", 1)[-1] if "}" in tag else tag


def children(elem, name):
    return [c for c in list(elem) if strip_ns(c.tag) == name]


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


def resolve_props(text, props):
    if not text:
        return text
    for _ in range(10):
        new = re.sub(r"\$\{([^}]+)\}", lambda m: props.get(m.group(1), m.group(0)), text)
        if new == text:
            return new
        text = new
    return text


def parse_pom(path):
    # Algunos POMs viejos traen entidades HTML sin definir (&copy; etc.)
    # que el parser XML rechaza: se escapan antes de parsear.
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()
    text = re.sub(r"&(?!(amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)([A-Za-z][A-Za-z0-9._-]*);",
                  r"&amp;\2;", text)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        failures.append(f"POM no parseable {path}: {e}")
        return {"parent": None, "properties": {}, "dependencies": [],
                "managed": [], "plugins": [], "plugin_managed": []}
    tree = ET.ElementTree(root)
    out = {"parent": None, "properties": {}, "dependencies": [],
           "managed": [], "plugins": [], "plugin_managed": []}
    parent = find_path(root, "parent")
    if parent is not None:
        out["parent"] = (child_text(parent, "groupId"),
                         child_text(parent, "artifactId"),
                         child_text(parent, "version"))
    props_el = find_path(root, "properties")
    if props_el is not None:
        for c in list(props_el):
            out["properties"][strip_ns(c.tag)] = (c.text or "").strip()
    deps_el = find_path(root, "dependencies")
    if deps_el is not None:
        for d in children(deps_el, "dependency"):
            out["dependencies"].append({
                "g": child_text(d, "groupId"),
                "a": child_text(d, "artifactId"),
                "v": child_text(d, "version"),
                "scope": child_text(d, "scope") or "compile",
                "type": child_text(d, "type") or "jar",
            })
    mgmt = find_path(root, "dependencyManagement", "dependencies")
    if mgmt is not None:
        for d in children(mgmt, "dependency"):
            out["managed"].append({
                "g": child_text(d, "groupId"),
                "a": child_text(d, "artifactId"),
                "v": child_text(d, "version"),
                "scope": child_text(d, "scope") or "",
                "type": child_text(d, "type") or "jar",
            })
    build = find_path(root, "build")
    if build is not None:
        plugins_el = find_path(build, "plugins")
        if plugins_el is not None:
            for p in children(plugins_el, "plugin"):
                out["plugins"].append((child_text(p, "groupId") or "org.apache.maven.plugins",
                                       child_text(p, "artifactId"),
                                       child_text(p, "version")))
        pmgmt = find_path(build, "pluginManagement", "plugins")
        if pmgmt is not None:
            for p in children(pmgmt, "plugin"):
                out["plugin_managed"].append((child_text(p, "groupId") or "org.apache.maven.plugins",
                                              child_text(p, "artifactId"),
                                              child_text(p, "version")))
    return out


managed_versions = {}        # (g, a) -> version
managed_plugin_versions = {}  # (g, a) -> version
processed = set()            # (g, a, v) POMs ya parseados
effective_props = {}         # (g, a, v) -> props efectivas
jar_fetched = set()
queued = set()
queue = deque()


def enqueue(g, a, v, needs_jar):
    if not g or not a or not v:
        return
    key = (g, a, v, needs_jar)
    if key in queued:
        return
    queued.add(key)
    queue.append((g, a, v, needs_jar))


def process_pom(g, a, v, needs_jar, props_chain):
    """Descarga y procesa un POM con su cadena de padres.
    Devuelve las propiedades efectivas del POM."""
    key = (g, a, v)
    if key in processed:
        if needs_jar and key not in jar_fetched:
            if fetch_jar(g, a, v):
                jar_fetched.add(key)
        return effective_props.get(key, {})
    pom_path = fetch_pom(g, a, v)
    if pom_path is None:
        return {}
    processed.add(key)
    if needs_jar:
        if fetch_jar(g, a, v):
            jar_fetched.add(key)
    info = parse_pom(pom_path)
    props = dict(props_chain)
    if info["parent"]:
        pg, pa, pv = (resolve_props(x, props) for x in info["parent"])
        parent_props = process_pom(pg, pa, pv, False, props)
        props.update(parent_props)
    props.update(info["properties"])
    effective_props[key] = props

    for m in info["managed"]:
        mg = resolve_props(m["g"], props)
        ma = resolve_props(m["a"], props)
        mv = resolve_props(m["v"], props)
        if m["scope"] == "import" and m["type"] == "pom" and mv:
            bom_path = fetch_pom(mg, ma, mv)
            if bom_path:
                bom = parse_pom(bom_path)
                bom_props = dict(props)
                bom_props.update(bom["properties"])
                for bm in bom["managed"]:
                    bg = resolve_props(bm["g"], bom_props)
                    ba = resolve_props(bm["a"], bom_props)
                    bv = resolve_props(bm["v"], bom_props)
                    if bv and (bg, ba) not in managed_versions:
                        managed_versions[(bg, ba)] = bv
            continue
        if mv and (mg, ma) not in managed_versions:
            managed_versions[(mg, ma)] = mv

    for pg, pa, pv in info["plugin_managed"]:
        pg = resolve_props(pg, props)
        pa = resolve_props(pa, props)
        pv = resolve_props(pv, props)
        if pv and (pg, pa) not in managed_plugin_versions:
            managed_plugin_versions[(pg, pa)] = pv

    for d in info["dependencies"]:
        dg = resolve_props(d["g"], props)
        da = resolve_props(d["a"], props)
        dv = resolve_props(d["v"], props)
        if not dv:
            dv = managed_versions.get((dg, da), "")
        if not dv:
            failures.append(f"SIN VERSION {dg}:{da} (en {g}:{a}:{v})")
            continue
        enqueue(dg, da, dv, d["type"] != "pom")

    for pg, pa, pv in info["plugins"]:
        pg = resolve_props(pg, props)
        pa = resolve_props(pa, props)
        pv = resolve_props(pv, props)
        if not pv:
            pv = managed_plugin_versions.get((pg, pa), "")
        if not pv:
            failures.append(f"PLUGIN SIN VERSION {pg}:{pa} (en {g}:{a}:{v})")
            continue
        enqueue(pg, pa, pv, True)

    return props


DEFAULT_PLUGINS = [
    ("org.apache.maven.plugins", "maven-clean-plugin", "3.2.0"),
    ("org.apache.maven.plugins", "maven-resources-plugin", "3.3.1"),
    ("org.apache.maven.plugins", "maven-compiler-plugin", "3.11.0"),
    ("org.apache.maven.plugins", "maven-surefire-plugin", "3.0.0"),
    ("org.apache.maven.plugins", "maven-jar-plugin", "3.3.0"),
    ("org.apache.maven.plugins", "maven-install-plugin", "3.1.0"),
]


def main():
    proj = parse_pom(os.path.join(PROJECT, "pom.xml"))
    props = dict(proj["properties"])
    if proj["parent"]:
        pg, pa, pv = proj["parent"]
        process_pom(pg, pa, pv, False, props)

    for m in proj["managed"]:
        mg = resolve_props(m["g"], props)
        ma = resolve_props(m["a"], props)
        mv = resolve_props(m["v"], props)
        if mv and (mg, ma) not in managed_versions:
            managed_versions[(mg, ma)] = mv

    for d in proj["dependencies"]:
        dg = resolve_props(d["g"], props)
        da = resolve_props(d["a"], props)
        dv = resolve_props(d["v"], props)
        if not dv:
            dv = managed_versions.get((dg, da), "")
        if not dv:
            failures.append(f"SIN VERSION {dg}:{da} (proyecto)")
            continue
        enqueue(dg, da, dv, d["type"] != "pom")

    for pg, pa, pv in proj["plugins"]:
        pg = resolve_props(pg, props)
        pa = resolve_props(pa, props)
        pv = resolve_props(pv, props)
        if not pv:
            pv = managed_plugin_versions.get((pg, pa), "")
        if pv:
            enqueue(pg, pa, pv, True)

    for pg, pa, pv in DEFAULT_PLUGINS:
        enqueue(pg, pa, pv, True)

    while queue:
        g, a, v, needs_jar = queue.popleft()
        process_pom(g, a, v, needs_jar, {})

    log(f"\nPOMs procesados: {len(processed)}")
    log(f"JARs descargados: {len(jar_fetched)}")
    uniq_failures = sorted(set(failures))
    log(f"Fallos: {len(uniq_failures)}")
    for f in uniq_failures:
        log(f"  FALLO: {f}")
    return 1 if uniq_failures else 0


if __name__ == "__main__":
    sys.exit(main())
