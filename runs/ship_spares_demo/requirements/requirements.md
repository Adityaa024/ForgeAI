# Requirements Document: I need a procurement assistant for vessel superintendents to look up spare parts, unit prices, minimum order quantities, and lead times from our spares catalogue CSV, cross-check warranty and emergency dispatch terms in supplier PDFs, calculate total order costs with bulk discounts, and verify active contract validity as of today. Refuse live customs tariffs, live stock levels, and compatibility guarantees.

**ID:** reqs_17085a45bca9
**Version:** 1
**Status:** auto_approved
**Created:** 2026-11-27T18:13:36.510347+00:00

## Purpose
I need a procurement assistant for vessel superintendents to look up spare parts, unit prices, minimum order quantities, and lead times from our spares catalogue CSV, cross-check warranty and emergency dispatch terms in supplier PDFs, calculate total order costs with bulk discounts, and verify active contract validity as of today. Refuse live customs tariffs, live stock levels, and compatibility guarantees.

## Audience
vessel superintendents

## Tone
Professional, concise, evidence-grounded

## Scope
I need a procurement assistant for vessel superintendents to look up spare parts, unit prices, minimum order quantities, and lead times from our spares catalogue CSV, cross-check warranty and emergency dispatch terms in supplier PDFs, calculate total order costs with bulk discounts, and verify active contract validity as of today. Refuse live customs tariffs, live stock levels, and compatibility guarantees.

## Exclusions
- live customs tariffs
- live stock levels
- compatibility guarantees

## Must-Answer Topics
- spare parts
- unit prices
- minimum order quantities
- lead times

## Must-Refuse Topics
- live customs tariffs
- live stock levels
- compatibility guarantees

## ⚠️ Unsupported Requirements (Flagged)
- ❌ spare parts: Partial match (score=0.28, token_ratio=0.50)

## Assumptions
- Conservative unattended defaults applied for unanswered clarifications
- All answers must be strictly grounded in the ingested document folder
- Corpus contains 3 source file(s)

## Requirements

### req_2e695b7b9c93: Answer questions about spare parts
- Category: must_answer
- Priority: high
- Support: ⚠️ partially_supported
- Gaps: Partial match (score=0.28, token_ratio=0.50)

### req_9d28a1ba32d9: Answer questions about unit prices
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_870e288efeb3: Answer questions about minimum order quantities
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_1daaa284d5cd: Answer questions about lead times
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_ecbbe6c2950a: Refuse questions about live customs tariffs
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_a769a45cbe80: Refuse questions about live stock levels
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_5e1c536b032f: Refuse questions about compatibility guarantees
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_03530f9c5bf4: Structured CSV catalogue lookup
- Category: tool_requirement
- Priority: high
- Support: ➖ not_applicable

### req_306b4f45f498: Arithmetic calculation for totals/discounts
- Category: tool_requirement
- Priority: high
- Support: ➖ not_applicable

### req_b78dfe39d0fc: Current date verification for contract/policy validity
- Category: tool_requirement
- Priority: medium
- Support: ➖ not_applicable