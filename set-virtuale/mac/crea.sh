#!/bin/bash
# Uso: crea.sh cartella-con-Electron.app pagina.html rcodesign icona.icns uscita.zip — crea l'app per Mac anche da Linux.
set -euo pipefail
qui=$(cd "$(dirname "$0")" && pwd); el=$1; pagina=$2; firma=$3; icona=$4; zip=$(realpath -m "$5"); t=$(mktemp -d); A="$t/Studio AI copia.app"; C="$A/Contents"
cp -a "$el/Electron.app" "$A"; rm "$C/Resources/default_app.asar"
mkdir "$C/Resources/app"; cp "$qui/main.cjs" "$C/Resources/app/"; cp "$pagina" "$C/Resources/app/index.html"; cp "$icona" "$C/Resources/electron.icns"; cp "$el/LICENSE" "$C/Resources/LICENZA-Electron.txt"; cp "$el/LICENSES.chromium.html" "$C/Resources/"
echo '{"name":"studio-ai-copia","productName":"Studio AI copia","version":"1.0.0","main":"main.cjs"}' > "$C/Resources/app/package.json"
# restano solo italiano e inglese
find "$A" -name '*.lproj' -type d ! -name 'it.lproj' ! -name 'en.lproj' -prune -exec rm -rf {} +
python3 -I - "$C/Info.plist" <<'P'
import plistlib, sys
p = sys.argv[1]; d = plistlib.load(open(p, 'rb'))
d.update(CFBundleName='Studio AI copia', CFBundleDisplayName='Studio AI copia', CFBundleIdentifier='local.studioaicopia.app', CFBundleShortVersionString='1.0.0', CFBundleVersion='1', LSApplicationCategoryType='public.app-category.video')
d.pop('ElectronAsarIntegrity', None)
for k in [k for k in d if k.endswith('UsageDescription')]: d.pop(k)
plistlib.dump(d, open(p, 'wb'))
P
printf '%s' '<?xml version="1.0" encoding="UTF-8"?><!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd"><plist version="1.0"><dict><key>com.apple.security.cs.allow-jit</key><true/></dict></plist>' > "$t/ent.xml"
"$firma" sign --entitlements-xml-file "$t/ent.xml" "$A" >/dev/null 2>"$t/firma.log" || { tail -20 "$t/firma.log"; exit 1; }
rm -f "$zip"; (cd "$t" && zip -qry -9 "$zip" "Studio AI copia.app"); du -h "$zip"; rm -rf "$t"
