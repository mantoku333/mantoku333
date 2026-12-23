#!/usr/bin/env bash
set -euo pipefail

# Keep the last good image if rendering produced a malformed or empty SVG.
python3 - <<'PY'
from xml.etree import ElementTree as ET

root = ET.parse("trophies.svg").getroot()
ns = "{http://www.w3.org/2000/svg}"
if root.tag != ns + "svg" or root.find(".//" + ns + "text") is None:
    raise SystemExit("Expected a trophy SVG with labels")
if any(int(root.get(key, "0")) <= 0 for key in ("width", "height")):
    raise SystemExit("Invalid trophy dimensions")
PY

# Publish from a separate checkout to keep the workflow source intact.
dest=$(mktemp -d "${RUNNER_TEMP:?}/trophies.XXXXXX")
if git ls-remote --exit-code --heads origin refs/heads/trophies; then
  git fetch --depth=1 origin refs/heads/trophies
  git worktree add --detach "$dest" FETCH_HEAD
else
  status=$?
  # Only create the branch when the remote explicitly reports it missing.
  if [[ $status != 2 ]]; then exit "$status"; fi
  git worktree add --orphan -b trophies "$dest"
fi

cp trophies.svg "$dest/trophies.svg"
# Render the profile header from main and keep daily changes off main.
if python3 scripts/uptime.py; then
  cp header.svg "$dest/header.svg"
  git -C "$dest" add -- header.svg
else
  echo "::error::Uptime render failed, keeping the last header"
  exit 1
fi
cd "$dest"
git add -- trophies.svg
if git diff --cached --quiet; then
  echo "Profile images unchanged."
  exit 0
fi
git -c user.name='github-actions[bot]' \
    -c user.email='41898282+github-actions[bot]@users.noreply.github.com' \
    commit -m 'Refresh profile trophies and uptime'
git push origin HEAD:refs/heads/trophies
