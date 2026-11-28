# Requirements Document: I need an IT helpdesk assistant for new engineers covering laptop provisioning, MFA setup, and hardware stipend rules from our onboarding docs. Refuse personal payroll tax questions and weather.

**ID:** reqs_c15cc77f54b3
**Version:** 1
**Status:** auto_approved
**Created:** 2026-11-28T07:15:07.300721+00:00

## Purpose
I need an IT helpdesk assistant for new engineers covering laptop provisioning, MFA setup, and hardware stipend rules from our onboarding docs. Refuse personal payroll tax questions and weather.

## Audience
new engineers covering laptop provisioning

## Tone
Professional, concise, evidence-grounded

## Scope
I need an IT helpdesk assistant for new engineers covering laptop provisioning, MFA setup, and hardware stipend rules from our onboarding docs. Refuse personal payroll tax questions and weather.

## Exclusions
- personal payroll tax questions
- weather
- mfa setup

## Must-Answer Topics
- laptop provisioning
- hardware stipend rules

## Must-Refuse Topics
- personal payroll tax questions
- weather
- mfa setup

## ⚠️ Unsupported Requirements (Flagged)
- ❌ mfa setup: Insufficient lexical evidence in documents (score=0.37, token_ratio=0.00) [moved to must_refuse]

## Assumptions
- Conservative unattended defaults applied for unanswered clarifications
- All answers must be strictly grounded in the ingested document folder
- Corpus contains 2 source file(s)

## Requirements

### req_b5a96153bdcb: Answer questions about laptop provisioning
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_74c482b5b38c: Answer questions about mfa setup
- Category: must_refuse
- Priority: high
- Support: ❌ unsupported
- Gaps: Insufficient lexical evidence in documents (score=0.37, token_ratio=0.00)

### req_c08151b63158: Answer questions about hardware stipend rules
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_5484795c6dff: Refuse questions about personal payroll tax questions
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_246f8f8795da: Refuse questions about weather
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_41b8c8fa7235: External weather lookup (subject to groundability/scope check)
- Category: tool_requirement
- Priority: low
- Support: ➖ not_applicable