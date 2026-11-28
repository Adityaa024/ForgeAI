# Requirements Document: I need an assistant that answers HR policy questions for shore staff across our leave, travel reimbursement, and remote-work handbooks, and flags when a request requires HR escalation. Also tell staff their current remaining PTO balance and local office weather.

**ID:** reqs_a80805802ea6
**Version:** 1
**Status:** auto_approved
**Created:** 2026-11-28T08:44:52.527188+00:00

## Purpose
I need an assistant that answers HR policy questions for shore staff across our leave, travel reimbursement, and remote-work handbooks, and flags when a request requires HR escalation. Also tell staff their current remaining PTO balance and local office weather.

## Audience
shore staff

## Tone
Professional, concise, evidence-grounded

## Scope
I need an assistant that answers HR policy questions for shore staff across our leave, travel reimbursement, and remote-work handbooks, and flags when a request requires HR escalation. Also tell staff their current remaining PTO balance and local office weather.

## Exclusions
- claims or topics not supported by the supplied documents
- current remaining pto balance
- office weather

## Must-Answer Topics
- leave
- travel reimbursement
- remote-work
- flags when a request requires hr escalation

## Must-Refuse Topics
- claims or topics not supported by the supplied documents
- current remaining pto balance
- office weather

## ⚠️ Unsupported Requirements (Flagged)
- ❌ current remaining pto balance: Requires live external/HRIS database not present in document folder (current remaining pto balance) [moved to must_refuse]
- ❌ office weather: Outside domain corpus scope — no meteorological records in documents [moved to must_refuse]

## Assumptions
- Conservative unattended defaults applied for unanswered clarifications
- All answers must be strictly grounded in the ingested document folder
- Corpus contains 3 source file(s)

## Requirements

### req_d730405a0d0a: Answer questions about leave
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_f4517b76551f: Answer questions about travel reimbursement
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_000c0759f05e: Answer questions about remote-work
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_1f9a3ebf893c: Answer questions about flags when a request requires hr escalation
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_9c3efe719290: Answer questions about current remaining pto balance
- Category: must_refuse
- Priority: high
- Support: ❌ unsupported
- Gaps: Requires live external/HRIS database not present in document folder (current remaining pto balance)

### req_42a2348e7ed6: Answer questions about office weather
- Category: must_refuse
- Priority: high
- Support: ❌ unsupported
- Gaps: Outside domain corpus scope — no meteorological records in documents

### req_4ecadee2d9a1: Refuse questions about claims or topics not supported by the supplied documents
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_ebf89ba84120: External weather lookup (subject to groundability/scope check)
- Category: tool_requirement
- Priority: low
- Support: ➖ not_applicable