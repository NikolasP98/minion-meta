"""Reproduce the lexical import evidence for Hub spec 163 from a local Git tree."""
import collections
import pathlib
import re
import subprocess
import sys

DOMAINS = set("crm pos sales stock scheduling finances team ads memberships support".split())
ALIASES = {"fin": "finances", "finance": "finances", "socials": "ads", "membership": "memberships"}
ROOTS = (
    "src/routes/(app)/", "src/routes/api/", "src/lib/components/",
    "src/lib/modules/", "src/lib/state/features/", "src/server/modules/",
    "src/server/services/",
)
IMPORT = re.compile(r"""\b(?:from\s+|import\s*\(\s*|import\s+)['"](\$(?:lib|server)/[^'"]+)['"]""")


def domain(path):
    for root in ROOTS:
        if path.startswith(root):
            base = re.split(r"[/.-]", path.removeprefix(root), maxsplit=1)[0]
            name = ALIASES.get(base, base)
            return name if name in DOMAINS else None
    return None


def scan(repo, commit):
    def git(*args, input=None):
        return subprocess.check_output(["git", "-C", str(repo), *args], input=input)

    files = []
    # Resolve a commit first; do not scan a dirty worktree or invoke its code.
    tree = git("rev-parse", "--verify", "--end-of-options", commit + "^{commit}").decode().strip()
    for name in git("ls-tree", "-rz", "--name-only", tree).decode().split("\0"):
        if (name.endswith((".ts", ".svelte")) and domain(name)
                and not re.search(r"\.(test|spec|stories)\.", name)):
            files.append(name)
    requests = "".join(f"{tree}:{name}\n" for name in files).encode()
    batch = git("cat-file", "--batch", input=requests)
    offset = 0
    edges = collections.Counter()
    source_files = set()
    for name in files:
        end = batch.index(b"\n", offset)
        size = int(batch[offset:end].split()[-1])
        contents = batch[end + 1:end + 1 + size].decode("utf-8", errors="replace")
        offset = end + size + 2
        for target in set(IMPORT.findall(contents)):
            peer = domain("src/" + target[1:])
            home = domain(name)
            if peer and peer != home:
                edges[home, peer] += 1
                source_files.add(name)

    print(f"{sum(edges.values())} imports, {len(source_files)} files, {len(edges)} directed pairs")
    for (source, target), count in edges.most_common():
        print(f"{source} -> {target}: {count}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("Usage: scan-module-imports.py HUB_GIT_REPO COMMIT")
    scan(pathlib.Path(sys.argv[1]), sys.argv[2])
