#!/usr/bin/env python3
"""Roda um comando interativo num pseudo-terminal e responde aos prompts com o valor padrão (Enter).

Uso: python3 pty_auto.py <comando> [args...]
"""
import os, pty, select, sys, time

cmd = sys.argv[1:]
pid, fd = pty.fork()
if pid == 0:
    os.execvp(cmd[0], cmd)

buf = bytearray()
respostas = 0
inicio = time.time()
fila = [x for x in os.environ.get("PTY_ANSWERS", "").split(",") if x != ""]
while True:
    if time.time() - inicio > 1500:
        print("\n[pty_auto] tempo esgotado")
        break
    try:
        r, _, _ = select.select([fd], [], [], 90)
        if not r:
            break
        data = os.read(fd, 4096)
    except OSError:
        break
    if not data:
        break
    buf += data
    sys.stdout.write(data.decode("utf-8", "replace"))
    sys.stdout.flush()
    rabicho = bytes(buf[-40:]).strip()
    if rabicho.endswith((b"?", b":", b"(Y/n)", b"(y/N)", b"(Y/n) ")) or b"(Y/n)" in rabicho or b"(y/N)" in rabicho:
        time.sleep(0.25)
        resp = fila.pop(0) if fila else ""
        sys.stdout.write("\n[pty_auto] respondendo (oculto)\n")
        sys.stdout.flush()
        os.write(fd, resp.encode() + b"\n")
        respostas += 1
        buf.clear()

try:
    _, status = os.waitpid(pid, 0)
except ChildProcessError:
    status = 0
print(f"\n[pty_auto] respostas automaticas: {respostas} | status={status >> 8}")
sys.exit(status >> 8)
