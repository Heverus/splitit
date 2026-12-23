#!/usr/bin/env bash
# Gera o pacote Android (TWA) do Splitit: loja/android/splitit-<versao>.aab + .apk
#
# Pré-requisitos (já instalados nesta máquina):
#   ~/.hermes/tools/android-toolchain/jdk-17.0.21.1+2   (JDK 17 Temurin)
#   ~/.hermes/tools/android-toolchain/sdk               (cmdline-tools + platform 34 + build-tools)
#   ~/.bubblewrap/config.json                           (aponta jdkPath/androidSdkPath)
#   ~/YT/segredos/splitit-upload.jks + splitit-upload.pass   (chave de upload; NUNCA versionar)
#   bubblewrap CLI (npm i -g @bubblewrap/cli)
#
# Uso: bash tools/gerar_aab.sh            (versão vem de appVersionName/appVersionCode do twa-manifest.json)
set -euo pipefail

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
TWA="$RAIZ/loja/android"
WORK="${HOME}/.hermes/tools/android-toolchain/build-twa"
export JAVA_HOME="${HOME}/.hermes/tools/android-toolchain/jdk-17.0.21.1+2"
export ANDROID_HOME="${HOME}/.hermes/tools/android-toolchain/sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$JAVA_HOME/bin:$PATH"
KEY="${HOME}/YT/segredos/splitit-upload.jks"
PASSFILE="${HOME}/YT/segredos/splitit-upload.pass"

[ -f "$KEY" ] || { echo "falta a chave $KEY"; exit 1; }
[ -f "$PASSFILE" ] || { echo "falta $PASSFILE"; exit 1; }
[ -f "${HOME}/.bubblewrap/config.json" ] || echo "{\"jdkPath\":\"$JAVA_HOME\",\"androidSdkPath\":\"$ANDROID_HOME\"}" > "${HOME}/.bubblewrap/config.json"
# o bubblewrap exige sdk/bin ou sdk/tools
[ -e "$ANDROID_HOME/bin" ] || ln -sfn cmdline-tools/latest/bin "$ANDROID_HOME/bin"
[ -e "$ANDROID_HOME/tools" ] || ln -sfn cmdline-tools/latest "$ANDROID_HOME/tools"

mkdir -p "$WORK" && cd "$WORK"
cp "$TWA/twa-manifest.json" twa-manifest.json
python3 - "$PASSFILE" <<'PY'
import json, sys
pw = open(sys.argv[1]).read().strip()
m = json.load(open("twa-manifest.json"))
m.setdefault("signingKey", {})["password"] = pw
m["signingKey"]["keyPassword"] = pw
json.dump(m, open("twa-manifest.json", "w"), indent=2)
PY

if [ ! -f manifest-checksum.txt ] || [ "${1:-}" = "--regerar" ]; then
  PTY_ANSWERS="${VERSION_NAME:-1.0.0},${VERSION_CODE:-2}" \
    python3 "${RAIZ}/tools/pty_auto.py" bubblewrap update
fi

export BUBBLEWRAP_KEYSTORE_PASSWORD="$(cat "$PASSFILE")"
export BUBBLEWRAP_KEY_PASSWORD="$(cat "$PASSFILE")"
python3 "${RAIZ}/tools/pty_auto.py" bubblewrap build

VER="$(python3 -c 'import json;print(json.load(open("twa-manifest.json"))["appVersionName"])')"
cp app-release-bundle.aab "$TWA/splitit-${VER}.aab"
cp app-release-signed.apk "$TWA/splitit-${VER}.apk"
# limpa senhas do manifesto local
python3 - "$TWA" <<'PY'
import json, sys, os
src = "twa-manifest.json"
m = json.load(open(src))
m.get("signingKey", {}).pop("password", None)
m.get("signingKey", {}).pop("keyPassword", None)
json.dump(m, open(os.path.join(sys.argv[1], "twa-manifest.json"), "w"), indent=2, ensure_ascii=False)
PY
echo "pronto: $TWA/splitit-${VER}.aab e .apk"
