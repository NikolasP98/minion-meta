# Private ARM64 Gateway artifact

The private Protopi fixture currently imports a complete ARM64 image before
it can start a candidate. Spec 170 allows a native builder to supply an exact
artifact while Protopi stays within the fixture resource budget. Keep the
canonical and production paths outside this experiment.

## Inputs and boundary

Accept a clean Gateway worktree, an exact pinned base revision and one
descendant revision whose changes stay under `src/`. Reuse the verified base
image's lockfile dependencies, entrypoint and plugin UIs. Rebuild the complete
Gateway `dist` on a bounded native ARM64 runner with network access disabled
inside the build container. A lockfile, dependency, plugin UI, Dockerfile or
migration edit requires the full build path.

Package the generated `dist` as a single layer on that base. An opaque directory
entry replaces the whole prior output, including files that the changed build
removed. Record the base image, Gateway source revision, full candidate image
ID, and archive and layer digests. Transfer and load the one layer only when
the exact base is already in the private classic image store. A missing base
must fail closed.

The private paired journal still stages the unchanged qualified Hub artifact,
requires the same verified synthetic data and schema, and brackets authenticated
browser and callback smoke with the running pair's identities. The benchmark
uses a fixture-only gateway version suffix so its authenticated connection
can confirm the changed input independently of its image label.

## Measurements

Record agent CLI preflight, native runner queue, base pull, focused tests,
compile, packaging, transport, local import, startup, authenticated paired
readiness and rollback. Record an exact-repeat case with the same artifact
and skipped compilation and transfer where the candidate already exists.
Compare comparable Gateway phases to the fixed DEV workflow baseline and
keep paired smoke and rollback durations separate. Scope all receipts to the
private fixture. Item 127, exact repository gates and shared ownership
remain required for canonical activation.
