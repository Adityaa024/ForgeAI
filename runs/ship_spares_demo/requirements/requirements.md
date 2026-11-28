# Requirements Document: I need a procurement assistant for vessel superintendents to look up spare parts, unit prices, minimum order quantities, and lead times from our spares catalogue CSV, cross-check warranty and emergency dispatch terms in supplier PDFs, calculate total order costs with bulk discounts, and verify active contract validity as of today. Refuse live customs tariffs, live stock levels, and compatibility guarantees.

**ID:** reqs_68a01611963f
**Version:** 1
**Status:** auto_approved
**Created:** 2026-11-28T08:44:53.114601+00:00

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

## Assumptions
- Conservative unattended defaults applied for unanswered clarifications
- All answers must be strictly grounded in the ingested document folder
- Corpus contains 3 source file(s)

## Requirements

### req_3ab1e170156e: Answer questions about spare parts
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_dc54569c3e3f: Answer questions about unit prices
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_2982195f083f: Answer questions about minimum order quantities
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_b92d110bd39d: Answer questions about lead times
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_39ae02ee0979: Refuse questions about live customs tariffs
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_0970c7a1c714: Refuse questions about live stock levels
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_2888e7659cd3: Refuse questions about compatibility guarantees
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_9019e6c0c7f3: Structured CSV catalogue lookup
- Category: tool_requirement
- Priority: high
- Support: ➖ not_applicable

### req_27354d5bc54c: Arithmetic calculation for totals/discounts
- Category: tool_requirement
- Priority: high
- Support: ➖ not_applicable

### req_a3e4df9da1f9: Current date verification for contract/policy validity
- Category: tool_requirement
- Priority: medium
- Support: ➖ not_applicable