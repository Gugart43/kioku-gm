#!/bin/bash
# Test Android signing with disposable keys and a non-launchable fixture.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
tools="${ANDROID_SDK_ROOT:?}/build-tools/36.0.0"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
export RUNNER_TEMP="$work"
unset KEYSTORE_BASE64 KEYSTORE_PASSWORD KEY_ALIAS KEY_PASSWORD REQUIRE_SIGNING TAG KIOKU_FLAVOR
cat > AndroidManifest.xml <<'XML'
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="io.ankidesk.signingtest">
  <uses-sdk android:minSdkVersion="28" android:targetSdkVersion="35"/>
  <application android:hasCode="false"/>
</manifest>
XML
"$tools/aapt2" link -I "$ANDROID_SDK_ROOT/platforms/android-36/android.jar" \
    --manifest AndroidManifest.xml -o unsigned.apk
sign() {
    bash "$here/sign_ci.sh" unsigned.apk "$1.apk" > "$1.log" 2>&1
}
reject() {
    if sign "$1" || [[ -e "$1.apk" ]]; then echo "Unexpected acceptance: $1" >&2; exit 1; fi
}
export KIOKU_FLAVOR=a57
sign debug
grep -q '(debug)' debug.log
REQUIRE_SIGNING=true reject required
KEY_ALIAS=incomplete reject partial
KEYSTORE_BASE64='not.valid' KEYSTORE_PASSWORD=example KEY_ALIAS=test reject invalid
KIOKU_FLAVOR=regular TAG=v1 reject release
export KEY_ALIAS=test KEYSTORE_PASSWORD=store-test-only KEY_PASSWORD=key-test-only
keytool -genkeypair -keystore test.jks -storetype JKS -storepass:env KEYSTORE_PASSWORD \
    -keypass:env KEY_PASSWORD -alias test -keyalg RSA -keysize 2048 -validity 1 \
    -dname "CN=Signing test" > keytool.log 2>&1
KEYSTORE_BASE64=$(base64 -w0 test.jks)
export KEYSTORE_BASE64
TAG=v1 reject a57-release
KEY_PASSWORD=invalid reject bad-password
REQUIRE_SIGNING=true sign first
sign second
KIOKU_FLAVOR=regular TAG=v1 sign regular
KIOKU_FLAVOR=rwkv TAG=v1 sign rwkv
for name in first second regular rwkv; do
    "$tools/apksigner" verify --print-certs "$name.apk" | grep 'certificate SHA-256 digest:' > "$name.sha"
    cmp first.sha "$name.sha"
    grep -q '(persistent)' "$name.log"
done
# The documented PKCS12 setup uses one password for both entries.
keytool -genkeypair -storetype PKCS12 -keystore test.p12 -storepass:env KEYSTORE_PASSWORD \
    -alias test -keyalg RSA -keysize 2048 -validity 1 -dname "CN=A57 fixture" >>keytool.log 2>&1
KEYSTORE_BASE64=$(base64 -w0 test.p12)
KEY_PASSWORD='' sign pkcs12
grep -q '(persistent)' pkcs12.log
if grep -qF -e "$KEY_PASSWORD" -e "$KEYSTORE_PASSWORD" -e "$KEYSTORE_BASE64" -- *.log; then
    echo "Credential found in log" >&2
    exit 1
fi
if compgen -G "$work/kioku-sign.*" > /dev/null; then exit 1; fi
echo 'Android signing tests passed.'
