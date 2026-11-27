# Requirements Document: I need a procurement assistant for vessel superintendents to look up spare parts, unit prices, minimum order quantities, and lead times from our spares catalogue CSV, cross-check warranty and emergency dispatch terms in supplier PDFs, calculate total order costs with bulk discounts, and verify active contract validity as of today. Refuse live customs tariffs, live stock levels, and compatibility guarantees.

**ID:** reqs_f12a1e302b5b
**Version:** 1
**Status:** auto_approved
**Created:** 2026-11-27T21:42:42.274512+00:00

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

### req_618efc27aea9: Answer questions about spare parts
- Category: must_answer
- Priority: high
- Support: ⚠️ partially_supported
- Gaps: Partial match (score=0.28, token_ratio=0.50)

### req_516fa2ed07df: Answer questions about unit prices
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_672038233dbf: Answer questions about minimum order quantities
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_114360bc885f: Answer questions about lead times
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_f925a00f37fe: Refuse questions about live customs tariffs
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_457802932f72: Refuse questions about live stock levels
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_456d3fd93f04: Refuse questions about compatibility guarantees
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_6a38a2975a04: Structured CSV catalogue lookup
- Category: tool_requirement
- Priority: high
- Support: ➖ not_applicable

### req_9515e0a11bcc: Arithmetic calculation for totals/discounts
- Category: tool_requirement
- Priority: high
- Support: ➖ not_applicable

### req_aa02b8703048: Current date verification for contract/policy validity
- Category: tool_requirement
- Priority: medium
- Support: ➖ not_applicable