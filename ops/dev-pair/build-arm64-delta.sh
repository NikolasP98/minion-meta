set -eu
export HOME=/tmp
tools=$(mktemp -d)
mkdir "$tools/bin"
tar -xf /inputs/pnpm.tgz -C "$tools"
ln -s "$tools/package/bin/pnpm.cjs" "$tools/bin/pnpm"
export PATH="$tools/bin:$PATH" NODE_OPTIONS=--max-old-space-size=4096
test "$(node -v)" = v22.22.2
test "$(pnpm -v)" = 10.29.3
cd "$(mktemp -d)"
ln -s /app/node_modules node_modules
tar -xzf /inputs/source.tgz
export GIT_COMMIT=$(cat /inputs/revision)
printf 'phase=focused-source-check state=start at=%s revision=%s\n' "$(date -u +%FT%T.%NZ)" "$GIT_COMMIT"
pnpm exec vitest run src/version.test.ts
printf 'phase=focused-source-check state=end at=%s\n' "$(date -u +%FT%T.%NZ)"
printf 'phase=compile state=start at=%s\n' "$(date -u +%FT%T.%NZ)"
timeout 480 pnpm build
printf 'phase=compile state=end at=%s\n' "$(date -u +%FT%T.%NZ)"
node -e 'if (require("./dist/build-info.json").commit !== process.env.GIT_COMMIT) process.exit(1)'
grep -qrF --include='*.js' .s1-fast dist
printf 'cumulative cgroup peak '; cat /sys/fs/cgroup/memory.peak
cat /sys/fs/cgroup/memory.events
cp -a dist /exports/
