#!/usr/bin/env python3
"""Publica o Splitit no GitHub e liga o Pages.

Uso: python3 publicar_github.py [--repo NOME] [--esperar SEGUNDOS]
Lê o token de ~/YT/segredos/token_github.txt (ou token_Git.txt). Nunca imprime o valor.
"""
import base64, json, os, subprocess, sys, time, urllib.error, urllib.request

TOKEN_PATHS = [
    os.path.expanduser("~/YT/segredos/token_github.txt"),
    os.path.expanduser("~/YT/segredos/token_Git.txt"),
]
SITE = os.path.dirname(os.path.abspath(__file__))
API = "https://api.github.com"
DESC = "Splitit - divida a conta do bar pela foto do recibo (PWA offline, sem cadastro)"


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
        "User-Agent": "splitit-deploy", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or "{}")
        except Exception:
            return e.code, {}


def valida(tk):
    if not tk:
        return None
    code, d = api("/user", tk)
    return d if code == 200 else None


def main():
    repo = "splitit"
    esperar = 0
    a = sys.argv[1:]
    for i, x in enumerate(a):
        if x == "--repo": repo = a[i + 1]
        if x == "--esperar": esperar = int(a[i + 1])

    tk = ler_token(); user = valida(tk)
    limite = time.time() + esperar
    while not user and time.time() < limite:
        time.sleep(5); tk = ler_token(); user = valida(tk)
    if not user:
        print("TOKEN_INVALIDO"); return 2

    login = user["login"]; print("autenticado como", login)
    code, r = api(f"/repos/{login}/{repo}", tk)
    if code == 404:
        code, r = api("/user/repos", tk, "POST", {"name": repo, "private": False, "description": DESC})
        print("repositorio criado" if code == 201 else f"erro ao criar: {code} {r.get('message')}")
        if code != 201:
            return 3
    else:
        print("repositorio ja existe")

    url = r.get("html_url") or f"https://github.com/{login}/{repo}"
    auth = base64.b64encode(f"x-access-token:{tk}".encode()).decode()
    subprocess.run(["git", "-C", SITE, "remote", "remove", "origin"], capture_output=True)
    subprocess.run(["git", "-C", SITE, "remote", "add", "origin", f"https://github.com/{login}/{repo}.git"], check=True)
    p = subprocess.run(["git", "-C", SITE, "-c", f"http.extraHeader=Authorization: Basic {auth}",
                        "push", "-u", "origin", "main", "--force"], capture_output=True, text=True)
    print("push:", "ok" if p.returncode == 0 else "falhou")
    if p.returncode:
        print((p.stdout + p.stderr).replace(tk, "***")[-500:]); return 4

    code, pg = api(f"/repos/{login}/{repo}/pages", tk)
    if code == 404:
        code, pg = api(f"/repos/{login}/{repo}/pages", tk, "POST", {"source": {"branch": "main", "path": "/"}})
        print("pages criado" if code in (201, 409) else f"pages: {code} {pg.get('message')}")
    else:
        print("pages ja configurado")

    pagina = f"https://{login.lower()}.github.io/{repo}/"
    for _ in range(24):
        code, pg = api(f"/repos/{login}/{repo}/pages", tk)
        if code == 200 and pg.get("status") == "built":
            break
        time.sleep(10)
    print("repo:", url); print("pages:", pagina, "| status:", (pg or {}).get("status"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
