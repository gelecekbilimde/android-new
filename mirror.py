#!/usr/bin/env python3
"""Gelecek Bilimde F-Droid deposunu yeni adresinden (gelecekbilimde.github.io/Android) kopyalar.

Depo android-new'den Android'e taşındı; eski adresi ekleyen F-Droid kullanıcıları güncelleme almaya
devam etsin diye bu depo aynı dosyaları eski adreste (gelecekbilimde.github.io/android-new) yayımlar.
Kullanım: mirror.py çıktı_klasörü
"""
import json
import os
import sys
import urllib.request

SOURCE = "https://gelecekbilimde.github.io/Android/"
REPO = "fdroid/repo/"
INDEX_FILES = ["entry.jar", "entry.json", "index-v2.json", "index-v1.jar", "index-v1.json", "index.jar", "index.xml"]
ICON_DIRS = ["icons", "icons-120", "icons-160", "icons-240", "icons-320", "icons-480", "icons-640"]


def get(path):
    with urllib.request.urlopen(SOURCE + path, timeout=60) as response:
        return response.read()


def save(out, path, data):
    target = os.path.join(out, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "wb") as f:
        f.write(data)


def names(node, found):
    """index-v2'deki tüm dosya adları ({"name": "/…", "sha256": …})."""
    if isinstance(node, dict):
        name = node.get("name")
        if isinstance(name, str) and name.startswith("/") and "sha256" in node:
            found.add(name.lstrip("/"))
        for value in node.values():
            names(value, found)
    elif isinstance(node, list):
        for value in node:
            names(value, found)


def main(out):
    files = set()
    for name in INDEX_FILES:
        try:
            data = get(REPO + name)
        except Exception as error:  # eski biçim dosyaları olmayabilir
            print("atlandı:", name, error)
            continue
        save(out, REPO + name, data)
        if name == "index-v2.json":
            names(json.loads(data), files)
        if name == "entry.json":
            entry = json.loads(data)
            for diff in (entry.get("diffs") or {}).values():
                if isinstance(diff, dict) and diff.get("name"):
                    files.add(diff["name"].lstrip("/"))
        if name == "index-v1.json":
            v1 = json.loads(data)
            for versions in (v1.get("packages") or {}).values():
                for version in versions:
                    if version.get("apkName"):
                        files.add(version["apkName"])
            for app in v1.get("apps") or []:
                if app.get("icon"):
                    for folder in ICON_DIRS:
                        files.add(f"{folder}/{app['icon']}")
            if (v1.get("repo") or {}).get("icon"):
                files.add("icons/" + v1["repo"]["icon"])
    copied = 0
    for name in sorted(files):
        try:
            save(out, REPO + name, get(REPO + name))
            copied += 1
        except Exception as error:
            print("atlandı:", name, error)
    for page in ["index.html", "fdroid/fingerprint.txt", "fdroid/index.html"]:
        try:
            save(out, page, get(page))
        except Exception:
            pass
    if not os.path.exists(os.path.join(out, REPO, "index-v1.json")):
        sys.exit("Depo kopyalanamadı")
    print(f"{copied} dosya kopyalandı")


if __name__ == "__main__":
    main(sys.argv[1])
