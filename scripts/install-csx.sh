#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || {
    echo "Python 3.11 or newer is required." >&2
    exit 1
}
case "$(uname -sm)" in
    "Darwin arm64") cpu=arm64 ;;
    "Darwin x86_64") cpu=x64 ;;
    *) echo "Requires macOS." >&2; exit 1 ;;
esac
for version in 0.2.10 0.4.1; do
    prefix="$HOME/.local/share/csx/providers/$version"
    program="$prefix/node_modules/@loongphy/codex-auth-darwin-$cpu/bin/codex-auth"
    if [ ! -x "$program" ]; then
        npm install --prefix "$prefix" --ignore-scripts --no-audit --no-fund \
            --save-exact "@loongphy/codex-auth-darwin-$cpu@$version"
    fi
    [ "$("$program" --version)" = "codex-auth $version" ] || exit 1
done
bin="$HOME/.local/bin"
releases="$HOME/.local/share/csx/releases"
mkdir -p "$bin" "$releases"
if [ -e "$bin/csx" ] || [ -L "$bin/csx" ]; then
    case "$(readlink "$bin/csx" || true)" in
        "$releases"/*/csx) ;;
        *) echo "Refusing to overwrite unrelated $bin/csx" >&2; exit 1 ;;
    esac
fi
version=$(python3 -c 'from console import __version__; print(__version__)')
base=$(mktemp -d "$releases/$version.XXXXXX")
mkdir -p "$base/console"
install -m 755 csx "$base/"
install -m 644 console/*.py "$base/console/"
install -m 644 README.md "$base/"
"$base/csx" --demo </dev/null >/dev/null
ln -s "$base/csx" "$bin/.csx-$$"
mv -fh "$bin/.csx-$$" "$bin/csx"
echo "Installed CSX $version: $bin/csx -> $base/csx"
