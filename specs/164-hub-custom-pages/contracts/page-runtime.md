# Page and action contract

## Identity, persistence and edit lifecycle

| Object | Identity | Runtime contract |
| --- | --- | --- |
| Custom page | Current org and server UUID | Title plus current revision and strict JSON document. A named empty page is revision 1 with no component or action. No raw script or HTML column. |
| Component | Immutable ID within the page, independent of order/label | Expose only declared ports. Existing IDs and kinds survive successive commits in S1. Rename and reorder only change display metadata; no component removal or kind replacement. New IDs use short safe strings compatible with JSON/agent tooling. Reject duplicates and missing or incompatible references. |
| Draft | Active route instance, current org, tab and base revision | Assistant can stage checked JSON only through the accepted turn binding. Preview gets no added data authority and no backend action execution. Discard or navigate away with no write. Human Apply posts the staged document at base revision. Concurrent apply rejects as 409 and leaves the draft available for review. |
| Action | Declared action ID inside a committed document version | Server resolves path UUID, current org, expected revision, action and target. Request carries action ID and revision, not a client-supplied query, URL, credential, identity or target. |

## Runtime ports and mapping

| ID in example | Kind / catalog adapter | Ports |
| --- | --- | --- |
| category | Select / primitive.select | Writes value on a trusted interaction. A choice is a short string. No selection is null. |
| products | Table / data.table | Reads rows from the committed dataset result. Its explicit filterEq reads category.value and filters category by exact equality. Null shows all loaded rows. |
| refresh | Button / primitive.button | Emits press on activation. Maps to the configured reload-products action. Owns busy/error feedback for that call. |

The draft proposes category choices such as Supplies and Equipment, the display columns code/name/category, and an action of kind dataset.read using the existing finance.products dataset and those approved column names. The dataset, fields, choice labels, component IDs and mappings are document values, not a hard-coded route for the sample. The first load uses the Table's declared read. The explicit Refresh action re-runs the same bounded source and replaces products.rows on success. Changing selection never calls Refresh. The selected value is reapplied to each result.

All document sizes, component counts, query columns and literals are bounded. S1 permits only the closed filterEq expression and user press → dataset.read binding. Text is passed as text, not interpreted. Unknown keys, operators, sources, unexpected props, server action kinds or incompatible ports are rejected by the server before persistence or execution. A suggestion to fetch, run script, redirect, or change records is not expressible.

## Server authorization and errors

Use existing authenticated SvelteKit routes and requireOrgCapability with settings:manage, then requireCoreCtx. Validate the path page ID. Look up under the org RLS context and exact org predicate. Missing or wrong-org pages return the same not-found result. Version mismatches return conflict before provider work, and unknown action/target is refused. Invoke sandbox.service runQuery with the current request locals. It establishes dataset view, if-owner and field scope, uses only compiler-defined tables/columns and executes under org RLS/timeout. Masked or personal-data columns are not eligible filter sources. No domain writes happen on Refresh.

Client scope is keyed by org, page and revision. Starting a load keeps previous valid rows visible, announces progress and suppresses duplicate activation. An error does not clear selection or the last good result. Ignore canceled and out-of-order responses. Preview shows sample or already-fetched authorized data with a visible Draft label and disabled server action. Page load, review and commit use normal accessible controls and focus targets. Retry is an explicit user action.
