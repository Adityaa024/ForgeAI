# Requirements Document: I need an IT helpdesk assistant for new engineers covering laptop provisioning, MFA setup, and hardware stipend rules from our onboarding docs. Refuse personal payroll tax questions and weather.

**ID:** reqs_8f3264cdcdce
**Version:** 1
**Status:** auto_approved
**Created:** 2026-11-28T08:44:53.720182+00:00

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

### req_4e65fc2740b2: Answer questions about laptop provisioning
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_8e5a33204021: Answer questions about mfa setup
- Category: must_refuse
- Priority: high
- Support: ❌ unsupported
- Gaps: Insufficient lexical evidence in documents (score=0.37, token_ratio=0.00)

### req_4de46f77c448: Answer questions about hardware stipend rules
- Category: must_answer
- Priority: high
- Support: ✅ supported

### req_0c19099e0e1e: Refuse questions about personal payroll tax questions
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_ea73d7dc8256: Refuse questions about weather
- Category: must_refuse
- Priority: high
- Support: ➖ not_applicable

### req_5a5fc333d444: External weather lookup (subject to groundability/scope check)
- Category: tool_requirement
- Priority: low
- Support: ➖ not_applicable