#!/bin/bash
# Bucle: intenta el build offline; si faltan artefactos, los descarga con
# curl (via fetch-pom-chain.py / descarga directa) y reintenta.
# Uso: ./build-loop.sh [max_intentos]
set -u
cd ~/workspace/electiva-drive/soap-billing-service
export MAVEN_OPTS="-Xmx512m -Djava.net.preferIPv6Addresses=true -Duser.home=/home/hatch"
MVN=~/workspace/tools/apache-maven-3.9.11/bin/mvn
MAX=${1:-12}

fetch_one() {
  local spec="$1"  # g:a:tipo:v
  local g a t v d base
  IFS=: read -r g a t v <<< "$spec"
  base="https://repo.maven.apache.org/maven2/${g//.//}/$a/$v"
  d="/home/hatch/.m2/repository/${g//.//}/$a/$v"
  mkdir -p "$d"
  curl -sL --fail -o "$d/$a-$v.pom" "$base/$a-$v.pom" || echo "  FALLO pom $spec"
  if [ "$t" = "jar" ]; then
    curl -sL --fail -o "$d/$a-$v.jar" "$base/$a-$v.jar" || echo "  FALLO jar $spec"
  fi
}

for i in $(seq 1 "$MAX"); do
  echo "=== intento $i ==="
  "$MVN" -o clean install > build-offline.log 2>&1
  if grep -q "BUILD SUCCESS" build-offline.log; then
    echo "BUILD SUCCESS en intento $i"
    tail -15 build-offline.log
    exit 0
  fi
  # Artefactos que faltan segun el log (dos formatos de error)
  MISSING=$( { grep -o "artifact [A-Za-z0-9._-]*:[A-Za-z0-9._-]*:[a-z]*:[A-Za-z0-9._-]* has not been downloaded" build-offline.log \
    | sed 's/^artifact //; s/ has not been downloaded//';
    grep -o "Failed to read artifact descriptor for [A-Za-z0-9._-]*:[A-Za-z0-9._-]*:[a-z]*:[A-Za-z0-9._-]*" build-offline.log \
    | sed 's/^Failed to read artifact descriptor for //'; } | sort -u)
  if [ -z "$MISSING" ]; then
    echo "Sin artefactos faltantes detectados; el fallo es otro:"
    tail -25 build-offline.log
    exit 1
  fi
  echo "Faltan:"
  echo "$MISSING"
  while IFS= read -r spec; do
    [ -z "$spec" ] && continue
    # Bajar la cadena de padres/imports del POM (vale para pom y jar)
    GAV=$(echo "$spec" | awk -F: '{print $1":"$2":"$4}')
    python3 fetch-pom-chain.py "$GAV"
    fetch_one "$spec"
  done <<< "$MISSING"
done
echo "Se acabaron los intentos"
tail -25 build-offline.log
exit 1
