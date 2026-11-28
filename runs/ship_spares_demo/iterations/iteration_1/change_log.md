# Iteration 1 Change Log (ACCEPTED)

## Diagnosis
Dominant failure bucket: retrieval_miss (3 cases)

## Patch Target
`retrieval_config`

## Patch
Raised retrieval.top_k to 4, lowered min_score_threshold to 0.19, shifted hybrid_alpha to 0.4

## Rationale
Targeting retrieval_miss (3 failing cases)

## Fields Changed
- `retrieval.top_k`
- `retrieval.min_score_threshold`
- `retrieval.hybrid_alpha`

## Score Before: 88.9%
## Score After: 100.0%

## Unified Diff
```diff
--- v1
+++ v2
@@ -97,11 +97,11 @@
 - doc_parts_catalogue_3ef634ae
 retrieval:
   method: hybrid
-  top_k: 1
+  top_k: 4
   chunk_size: 512
   chunk_overlap: 64
-  hybrid_alpha: 0.5
-  min_score_threshold: 0.22
+  hybrid_alpha: 0.4
+  min_score_threshold: 0.19
   metadata_filters: {}
 selected_tools:
 - tool_id: csv_lookup
@@ -137,7 +137,7 @@
   output_contract_validity: 1.0
 requirements_version: reqs_68a01611963f
 created_at: '2026-11-28T08:44:53.130455Z'
-version: 1
+version: 2
 generation_trace:
   has_csv: true
   tool_gatekeeper:
```