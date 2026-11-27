# Requirements Document: I need an assistant that answers HR policy questions for shore staff across our leave, travel reimbursement, and remote-work handbooks, and flags when a request requires HR escalation. Also tell staff their current remaining PTO balance and local office weather.

**ID:** reqs_5743b60d1ebb
**Version:** 1
**Status:** auto_approved
**Created:** 2026-11-27T18:13:33.088777+00:00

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

### req_ea2a6fa56b27: Answer questions about leave
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_692d49363fb3: Answer questions about travel reimbursement
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_51ddfd624c89: Answer questions about remote-work
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_953104ca7a3b: Answer questions about flags when a request requires hr escalation
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_d26a441d5d42: Answer questions about current remaining pto balance
- Category: must_refuse
- Priority: high
- Support: ❌ unsupported
- Gaps: Requires live external/HRIS database not present in document folder (current remaining pto balance)

### req_1cc843a9bcec: Answer questions about office weather
- Category: must_refuse
- Priority: high
- Support: ❌ unsupported
- Gaps: Outside domain corpus scope — no meteorological records in documents

### req_8c85096f2ec8: Refuse questions about claims or topics not supported by the supplied documents
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_d673cd115345: External weather lookup (subject to groundability/scope check)
- Category: tool_requirement
- Priority: low
- Support: ➖ not_applicable