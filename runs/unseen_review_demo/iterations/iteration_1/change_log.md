# Iteration 1 Change Log (ACCEPTED)

## Diagnosis
Dominant failure bucket: retrieval_miss (2 cases)

## Patch Target
`retrieval_config`

## Patch
Raised retrieval.top_k to 4, lowered min_score_threshold to 0.19, shifted hybrid_alpha to 0.4

## Rationale
Targeting retrieval_miss (2 failing cases)

## Fields Changed
- `retrieval.top_k`
- `retrieval.min_score_threshold`
- `retrieval.hybrid_alpha`

## Score Before: 90.0%
## Score After: 100.0%

## Unified Diff
```diff
--- v1
+++ v2
@@ -85,11 +85,11 @@
 - doc_it_onboarding_guide_c576ae5a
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
 selected_tools: []
 rejected_tools:
@@ -119,7 +119,7 @@
   output_contract_validity: 1.0
 requirements_version: reqs_2d5ec09abc67
 created_at: '2026-11-27T21:42:42.563529Z'
-version: 1
+version: 2
 generation_trace:
   has_csv: true
   tool_gatekeeper:
```