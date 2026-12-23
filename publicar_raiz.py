#!/usr/bin/env python3
"""Publica o repositório da raiz heverus.github.io (assetlinks.json do TWA + atalho para /splitit/).

O Digital Asset Links do Android precisa ficar na RAIZ do domínio
(https://heverus.github.io/.well-known/assetlinks.json), não em /splitit/.

Uso: python3 publicar_raiz.py [--fingerprint AA:BB:...]
Sem --fingerprint, usa a lista atual de raiz-gh/.well-known/assetlinks.json.
"""
import base64, json, os, subprocess, sys, time, urllib.error, urllib.request

TOKEN_PATHS = [os.path.expanduser("~/YT/segredos/token_github.txt"),
               os.path.expanduser("~/YT/segredos/token_Git.txt")]
SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raiz-gh")
REPO = "heverus.github.io"
API = "https://api.github.com"


def ler_token():
    for p in TOKEN_PATHS:
        try:
            t = open(p, encoding="utf-8").read().strip()
        except OSError:
            continue
        if t.startswith(("ghp_", "github_pat_", "gho_", "ghu_", "ghs_")):
            return t
    return ""


def api(path, token, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "User-Agent": "splitit-raiz", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or "{}")
        except Exception:
            return e.code, {}


def main():
    a = sys.argv[1:]
    fp = a[a.index("--fingerprint") + 1] if "--fingerprint" in a else ""
    if fp:
        arq = os.path.join(SITE, ".well-known", "assetlinks.json")
        lista = json.load(open(arq))
        fps = lista[0]["target"]["sha256_cert_fingerprints"]
        if fp not in fps:
            fps.append(fp)
        json.dump(lista, open(arq, "w"), indent=2)
        print("fingerprint adicionado")

    tk = ler_token()
    code, user = api("/user", tk)
    if code != 200:
        print("TOKEN_INVALIDO"); return 2
    login = user["login"]
    if login != "Heverus":
        print("conta errada:", login); return 2

    code, r = api(f"/repos/{login}/{REPO}", tk)
    if code == 404:
        code, r = api("/user/repos", tk, "POST", {"name": REPO, "private": False,
            "description": "Raiz do heverus.github.io: assetlinks do Splitit (TWA) e atalho para /splitit/"})
        print("repo criado" if code == 201 else f"erro: {code} {r.get('message')}")
        if code != 201:
            return 3
    else:
        print("repo ja existe")

    subprocess.run(["git", "-C", SITE, "init", "-b", "main"], capture_output=True)
    subprocess.run(["git", "-C", SITE, "add", "-A"])
    subprocess.run(["git", "-C", SITE, "-c", "user.name=Heverus", "-c", "user.email=hcp001@gmail.com",
                    "commit", "-q", "-m", "assetlinks do Splitit (TWA) + atalho para /splitit/"], capture_output=True)
    auth = base64.b64encode(f"x-access-token:{tk}".encode()).decode()
    subprocess.run(["git", "-C", SITE, "remote", "remove", "origin"], capture_output=True)
    subprocess.run(["git", "-C", SITE, "remote", "add", "origin", f"https://github.com/{login}/{REPO}.git"], check=True)
    p = subprocess.run(["git", "-C", SITE, "-c", f"http.extraHeader=Authorization: Basic {auth}",
                        "push", "-u", "origin", "main", "--force"], capture_output=True, text=True)
    print("push:", "ok" if p.returncode == 0 else "falhou")
    if p.returncode:
        print((p.stdout + p.stderr).replace(tk, "***")[-400:]); return 4

    code, pg = api(f"/repos/{login}/{REPO}/pages", tk)
    if code == 404:
        code, pg = api(f"/repos/{login}/{REPO}/pages", tk, "POST", {"source": {"branch": "main", "path": "/"}})
        print("pages:", "criado" if code in (201, 409) else f"{code} {pg.get('message')}")
    for _ in range(24):
        code, pg = api(f"/repos/{login}/{REPO}/pages", tk)
        if code == 200 and pg.get("status") == "built":
            break
        time.sleep(10)
    print("raiz: https://heverus.github.io/ | status:", (pg or {}).get("status"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
