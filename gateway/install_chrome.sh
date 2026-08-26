#!/bin/sh
set -eu

if command -v google-chrome >/dev/null 2>&1 || [ -x /opt/google/chrome/chrome ]; then
  echo "Google Chrome already installed"
  exit 0
fi

if playwright install chrome; then
  echo "Installed Google Chrome via Playwright"
  exit 0
fi

echo "Playwright channel=chrome unavailable; installing Chrome for Testing"
apt-get update
apt-get install -y --no-install-recommends unzip wget ca-certificates
rm -rf /var/lib/apt/lists/*

arch="$(uname -m)"
if [ "$arch" = "aarch64" ] || [ "$arch" = "arm64" ]; then
  plat="linux-arm64"
  folder="chrome-linux-arm64"
else
  plat="linux64"
  folder="chrome-linux64"
fi

# Chrome for Testing linux-arm64 starts at 153 (Beta+). Pin a known-good build.
version="${CHROME_FOR_TESTING_VERSION:-153.0.8010.5}"
url="https://storage.googleapis.com/chrome-for-testing-public/${version}/${plat}/${folder}.zip"

wget -q -O /tmp/chrome-cft.zip "$url"
unzip -q /tmp/chrome-cft.zip -d /tmp
mkdir -p /opt/google/chrome
cp -a "/tmp/${folder}/." /opt/google/chrome/
chmod +x /opt/google/chrome/chrome
rm -rf /tmp/chrome-cft.zip "/tmp/${folder}"
echo "Installed Chrome for Testing ${version} at /opt/google/chrome/chrome"
