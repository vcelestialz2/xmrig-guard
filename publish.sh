#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
repo=vcelestialz2/xmrig-guard
tag=v0.1.0
test "$(gh api user --jq .login)" = "${repo%/*}"
test "$(git rev-parse HEAD)" = "$(git rev-parse "$tag^{commit}")"
git diff --quiet HEAD
python3 -m unittest
mkdir -p dist
archive="xmrig-guard-$tag.tar.gz"
git archive --prefix="xmrig-guard-$tag/" --format=tar.gz -o "dist/$archive" "$tag"
(cd dist && sha256sum "$archive" > SHA256SUMS)
url="https://github.com/$repo.git"
if ! gh repo view "$repo" >/dev/null 2>&1; then
    gh repo create "$repo" --public --description 'Thermal watchdog for XMRig on Linux'
elif ! git ls-remote --exit-code "$url" "refs/tags/$tag" | grep -q "^$(git rev-parse "$tag")"; then
    echo "Existing repository without matching tag. Check $url before pushing." >&2
    exit 1
fi
git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push --atomic "$url" HEAD:refs/heads/main "refs/tags/$tag"
gh release create "$tag" --repo "$repo" --verify-tag --title "xmrig-guard $tag" \
    --notes-file RELEASE.md "dist/$archive" dist/SHA256SUMS
