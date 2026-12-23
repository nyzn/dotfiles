#!/usr/bin/env bash
# Third-party skills and tools for the video editor, each pinned to the commit that was reviewed (see toolbox.md).
#   third-party.sh status                 what is installed, and whether it is the pinned version
#   third-party.sh install [name...]      default: every name listed by `status`
#   third-party.sh uninstall name...      removes only what this script installed
# No repo code runs during an install, except ffmpeg-skill's own file copier (bin/install.js). A folder this script did not create is never touched.
# To update: review the new commit, change its line in repos(), run install again. macOS ships bash 3.2 - keep it compatible.
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
SKILLS=${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}
YT=$HOME/.local/share/video-tools/yt-dlp
YT_VERSION=2026.12.12
MARK=.third-party-pin          # file inside each installed folder: "<name> <commit>"
ALL="ffmpeg-skill motion remotion threejs hyperframes yt-dlp"

# name | repo | commit | version | skill folders inside the repo
repos() { cat <<'R'
ffmpeg-skill|kajisho5/ffmpeg-skill|6e452fe4f3f1d15787a02c061e4a7736bf1fa2b6|v4.40.44|.
motion|iart-ai/motion-skills|eaa73411fc299ef205c89ada88f0d74f018378d1|2026-12-08|skills/animated-infographic skills/animation-principles skills/chart-animation skills/explainer-video skills/javascript-animation skills/lower-thirds skills/motion-art-direction skills/remotion-video skills/repo-launch-video skills/talking-head-b-roll
remotion|remotion-dev/skills|2d814248b8204fd4ee081ec67a8d334f020a3b88|4.0.551|skills/remotion-best-practices
threejs|CloudAI-X/threejs-skills|2c55717e729b93b482b9e194752752a2a3f24533|2026-12-23|skills/threejs-animation skills/threejs-fundamentals skills/threejs-geometry skills/threejs-lighting skills/threejs-loaders skills/threejs-materials skills/threejs-postprocessing skills/threejs-react-three-fiber skills/threejs-shaders skills/threejs-textures
hyperframes|heygen-com/hyperframes|34e84b849afd5c8680e3d087cbe6144eec1f794f|v0.10.65|skills/hyperframes skills/hyperframes-cli skills/hyperframes-registry skills/media-use skills/remotion-to-hyperframes skills/reverse-any-video skills/slideshow skills/style-sampling
R
}

die() { echo "third-party.sh: $*" >&2; exit 1; }

load() {   # load <name> -> REPO SHA VERSION PATHS
  local line; line=$(repos | grep "^$1|") || die "unknown name '$1' (known: $ALL)"
  IFS='|' read -r _ REPO SHA VERSION PATHS <<<"$line"
}

folder() { [ "$1" = . ] && echo ffmpeg-skill || basename "$1"; }

state() {  # state <name> <folder> -> missing | pinned | older | foreign
  local d=$SKILLS/$2
  if [ ! -e "$d" ] && [ ! -L "$d" ]; then echo missing
  elif [ ! -f "$d/$MARK" ]; then echo foreign
  elif [ "$(cat "$d/$MARK")" = "$1 $SHA" ]; then echo pinned
  else echo older; fi
}

install_skills() {
  local name=$1 p f todo=""; load "$name"
  for p in $PATHS; do
    f=$(folder "$p")
    case $(state "$name" "$f") in
      pinned)  echo "ok       $f ($VERSION)";;
      foreign) echo "skipped  $f: already there and not installed by this script - left as it is";;
      *)       todo="$todo $p";;
    esac
  done
  [ -n "$todo" ] || return 0

  tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
  git init -q "$tmp"
  # only the folders needed; fetching by commit id means git itself verifies the content
  [ "$PATHS" = . ] || { git -C "$tmp" sparse-checkout init --cone; git -C "$tmp" sparse-checkout set $PATHS; }
  git -C "$tmp" -c core.hooksPath=/dev/null fetch -q --depth 1 --filter=blob:none "https://github.com/$REPO" "$SHA"
  git -C "$tmp" remote add origin "https://github.com/$REPO"
  git -C "$tmp" config remote.origin.promisor true
  git -C "$tmp" -c core.hooksPath=/dev/null checkout -q --detach "$SHA"
  [ "$(git -C "$tmp" rev-parse HEAD)" = "$SHA" ] || die "$REPO: got another commit than $SHA"

  mkdir -p "$SKILLS"
  for p in $todo; do
    f=$(folder "$p")
    rm -rf "${SKILLS:?}/.$f.new"
    if [ "$p" = . ]; then   # ffmpeg-skill ships its own copier: it leaves tests, demos and site out
      node "$tmp/bin/install.js" --dir "$tmp/out" >/dev/null
      cp -R "$tmp/out/$f" "$SKILLS/.$f.new"
    else
      cp -R "$tmp/$p" "$SKILLS/.$f.new"
    fi
    [ -f "$SKILLS/.$f.new/SKILL.md" ] || die "$REPO: no SKILL.md in $p"
    echo "$name $SHA" >"$SKILLS/.$f.new/$MARK"
    rm -rf "${SKILLS:?}/$f"
    mv "$SKILLS/.$f.new" "$SKILLS/$f"
    echo "installed $f ($VERSION)"
  done
  rm -rf "$tmp"; trap - EXIT
}

install_ytdlp() {
  local have py c
  have=$(command -v yt-dlp || true)
  if [ -n "$have" ] && [ "$(readlink "$have" || true)" != "$YT/bin/yt-dlp" ]; then
    echo "skipped  yt-dlp: already there ($have) - left as it is"; return 0
  fi
  if [ -x "$YT/bin/yt-dlp" ] && [ "$("$YT/bin/yt-dlp" --version)" = "$YT_VERSION" ]; then
    echo "ok       yt-dlp ($YT_VERSION)"
  else
    for c in python3 python3.14 python3.13 python3.12 python3.11; do
      if command -v $c >/dev/null && $c -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then py=$c; break; fi
    done
    [ -n "${py:-}" ] || { echo "skipped  yt-dlp: needs Python 3.11+ (macOS: brew install python)"; return 0; }
    rm -rf "$YT"; mkdir -p "${YT%/*}"
    $py -m venv "$YT"
    "$YT/bin/pip" install -q --disable-pip-version-check --require-hashes --only-binary :all: -r "$HERE/yt-dlp.lock"
    echo "installed yt-dlp ($YT_VERSION)"
  fi
  mkdir -p ~/.local/bin && ln -sfn "$YT/bin/yt-dlp" ~/.local/bin/yt-dlp
  command -v yt-dlp >/dev/null || echo "         call it as ~/.local/bin/yt-dlp (~/.local/bin is not on PATH)"
}

uninstall() {
  local name=$1 p f
  if [ "$name" = yt-dlp ]; then
    [ "$(readlink ~/.local/bin/yt-dlp 2>/dev/null || true)" != "$YT/bin/yt-dlp" ] || rm ~/.local/bin/yt-dlp
    rm -rf "$YT"; echo "removed  yt-dlp"; return 0
  fi
  load "$name"
  for p in $PATHS; do
    f=$(folder "$p")
    case $(state "$name" "$f") in
      missing) ;;
      foreign) echo "skipped  $f: not installed by this script";;
      *) rm -rf "${SKILLS:?}/$f"; echo "removed  $f";;
    esac
  done
}

status() {
  local n p f c v
  for n in $ALL; do
    [ "$n" != yt-dlp ] || continue
    load "$n"
    for p in $PATHS; do f=$(folder "$p"); printf '%-9s %-12s %s\n' "$(state "$n" "$f")" "$n" "$f"; done
  done
  echo "(pinned = reviewed version, older = other pin, foreign = there, but not from this script)"
  for c in yt-dlp ffmpeg whisper-cli whisper node python3 git; do
    v=$(command -v $c || true); printf '%-12s %s\n' "$c" "${v:--}"
  done
}

cmd=${1:-status}; [ $# -eq 0 ] || shift
case $cmd in
  status) status;;
  install)
    for n in ${@:-$ALL}; do if [ "$n" = yt-dlp ]; then install_ytdlp; else install_skills "$n"; fi; done;;
  uninstall)
    [ $# -gt 0 ] || die "uninstall needs a name (known: $ALL)"
    for n in "$@"; do uninstall "$n"; done;;
  *) die "usage: third-party.sh status | install [name...] | uninstall name...";;
esac
