# Legacy page retirement is a cutover, not a rename

P1 is additive. The old UI, its reads, its tools and its HTTP/MCP namespaces stay where they are. No source has been moved or inspected in a production database.

| Synthetic page | Archive only, with typed rendering | Native conversion on the new route | Legacy raw compatibility on a separate origin |
| --- | --- | --- | --- |
| default: Select `category` → Table with two tied-order UUIDs | A native read-through view could reuse the old variable rules. No authoring migration. | Map the publisher UUID to a typed port, retain source UUIDs and layout in the conversion receipt, and validate sample result parity. | Unnecessary. |
| "Q4 / Sur": chart and Table plus raw status widget | Typed visuals work. The custom status widget is only downloadable and loses its behavior. | Port the status widget to a typed Status/Text adapter and explicit dataset inputs. Retain the original as provenance. Compare labelled output and error behavior before switch. | Raw compatibility would need a fixed data entitlement per version. A same-origin iframe plus connect-src cannot establish that boundary. |
| Raw-only widget using bespoke layouts and client logic | No functioning visual. The bytes, order, authorship and ID are retained. | Keep the legacy widget available while an equivalent typed graph or separately reviewed safe runtime is built. Preserve render behavior on representative fixtures before adopting it. | An isolated renderer without authenticated data or arbitrary outbound destinations might preserve data-independent widgets. Dynamic data and network/effect surfaces require a separate review and containment proof. No current authorization. |
| Private/published component library | List only entries the viewer already may see. Preserve exact source attachment and IDs, never render HTML. | Keep original sharing semantics while copying only supported declarative definitions into the new namespace by explicit action. | Out of scope. |

## Recommended migration

Build a no-write compiler for supported legacy blocks first. Give each candidate an explicit state (equivalent, manual port needed, unsupported). Preserve the mapping from legacy group and component UUID to new document and port. A legacy key stays a raw key and never becomes a path fragment. Resolve duplicate compatible publishers with the old shared-value semantics or refuse the automatic port if the graph cannot represent it. Conversion is explicit, idempotent and non-destructive. Synthetic mixed and raw pages make unsupported behavior visible before any release decision.

For example, a publisher with UUID `413081d0-4d81-43fd-bce5-bfd20cee6275` can receive the deterministic new component ID `legacy_413081d04d8143fdbce5bfd20cee6275`. A Table listening to the publisher's legacy variable then binds to that component's value port. Keep the UUID and its original row unchanged. Record both addresses in the conversion receipt. Refuse a port when its old query, dynamic choice source, date/multi-picker, layout or ordering has no equivalent in the candidate parser. Do not replace a legacy live choice source with a snapshot of its values. P1 alone cannot convert every typed page.

After compare-and-accept, point the visible old route at the new collection. Keep authorized source retrieval inert and preserve old API/MCP behavior. For unsupported raw widgets, Home needs an owner choice between porting before cutover and accepting visual loss with recoverable source. Do not re-home the existing viewer-authenticated iframe bridge as a shortcut.

## Capability slices after P1

1. More typed component ports and a versioned client evaluator for expressions and events. Add local derivations, event payloads, guards and scopes with graph/cycle validation, bounded execution, and no ambient state or network. Include testable accessibility adapters and preview states.
2. Server-owned action adapters for domain workflows, including explicitly approved mutations. Give each adapter input/output schemas and an independent viewer authorization policy. Require the domain's record, tenant and confirmation checks, idempotency and result/audit receipts. Never hand page definitions a URL, a generic transport or provider credentials.
3. Independent custom-page view/author grants by org. Viewing a page and invoking an operation are separate grants. A viewer's module, owner and field permissions remain authoritative even on a page created by an admin. Keep template-copy role policy separate.
