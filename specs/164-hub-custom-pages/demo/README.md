# Portable interaction demo

Open custom-pages.html directly. It uses Minion's GitHub Light semantic tokens and a simplified Hub page shell. No dependency, login, model, HTTP route or database is needed. It is a design example, not a deployed renderer or authorization proof.

Create a blank page. Stage the sample agent response, discard it once, stage it again and Apply. Choose Supplies and verify the Table narrows without an action call. Activate Refresh. “Procedure trays” appears under the selected category. To observe a refused refresh, open “Simulate dataset permission,” select its checkbox and press Refresh again. It leaves the current results visible.

Browser Harness verifies trusted keyboard input, draft discard versus apply, revision restoration, local state, a simulated async result/refusal and no horizontal document overflow at 390 px. The workflow uses the browser's native Select for portability. The Hub implementation will use the catalog's named Select adapter with its own keyboard contract. Run the fixture from the meta root with Browser Harness available.

```sh
BU_NAME=minion-item96-demo BU_CDP_URL=http://127.0.0.1:9223 \
  ITEM96_DEMO="$PWD/specs/164-hub-custom-pages/demo/custom-pages.html" \
  ITEM96_PROOF="$PWD/.local/item-96" \
  browser-harness < specs/164-hub-custom-pages/demo/verify-demo.py
```

The actual Hub path, server action, legacy route and non-mocked role checks remain acceptance gates in the spec.
