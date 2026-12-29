#!/bin/bash
# Sign an unsigned APK after compilation. The calling step selects one set
# of secrets. Never pass credentials to build tools or write to GITHUB_ENV.
set -euo pipefail
umask 077
input=${1:?unsigned APK required}
output=${2:?signed APK required}
signer="${ANDROID_SDK_ROOT:?}/build-tools/36.0.0/apksigner"
fail() { echo "::error::$1" >&2; exit 1; }
[[ -s "$input" && "$input" != "$output" ]] || fail "Invalid unsigned APK."
if [[ ${KIOKU_FLAVOR:-} == a57 && -n ${TAG:-} ]]; then
    fail "The A57 app cannot be released."
fi
work=$(mktemp -d "${RUNNER_TEMP:?}/kioku-sign.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
store="$work/key.jks"
if [[ -n ${KEYSTORE_BASE64:-} ]]; then
    [[ -n ${KEYSTORE_PASSWORD:-} && -n ${KEY_ALIAS:-} ]] || fail "Missing keystore password or alias."
    printf '%s' "$KEYSTORE_BASE64" | tr -d '\r\n' | base64 --decode > "$store" || fail "Invalid Base64 keystore."
    [[ -s "$store" ]] || fail "Empty keystore."
    unset KEYSTORE_BASE64
    export KEY_PASSWORD=${KEY_PASSWORD:-$KEYSTORE_PASSWORD}
    mode=persistent
else
    [[ -z ${KEYSTORE_PASSWORD:-}${KEY_ALIAS:-}${KEY_PASSWORD:-} ]] || fail "Incomplete signing configuration."
    req=${REQUIRE_SIGNING:-false}
    [[ -z ${TAG:-} && ${req,,} != true && $req != 1 ]] || fail "Persistent signing key required."
    echo "::warning::Temporary debug signature. A later build may require a separate installation."
    export KEYSTORE_PASSWORD=android KEY_PASSWORD=android
    KEY_ALIAS=androiddebugkey
    keytool -genkeypair -keystore "$store" -storepass:env KEYSTORE_PASSWORD \
        -alias "$KEY_ALIAS" -keypass:env KEY_PASSWORD -keyalg RSA -keysize 2048 \
        -validity 10000 -dname "CN=Android Debug,O=Android,C=US"
    mode=debug
fi
"$signer" sign --ks "$store" --ks-pass env:KEYSTORE_PASSWORD \
    --ks-key-alias "$KEY_ALIAS" --key-pass env:KEY_PASSWORD \
    --out "$work/signed.apk" "$input" > "$work/sign.log" 2>&1 || fail "Could not sign APK. Check the keystore, alias and passwords."
unset KEYSTORE_PASSWORD KEY_PASSWORD KEY_ALIAS
"$signer" verify --verbose --print-certs "$work/signed.apk" > "$work/verification"
grep -F 'certificate SHA-256 digest:' "$work/verification"
mv "$work/signed.apk" "$output"
echo "Verified APK signature ($mode)."
