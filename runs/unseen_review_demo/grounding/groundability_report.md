# Groundability Report

## Summary
- Topics checked: 3
- Supported: 2
- Partially supported: 0
- Unsupported: 1

## ⚠️ Unsupported Requirements (Flagged & Moved to Refusal)
- ❌ mfa setup: Insufficient lexical evidence in documents (score=0.37, token_ratio=0.00) [moved to must_refuse]

## Evidence Details

### laptop provisioning
**Status:** supported
**Supporting facts:**
- sku: HW-101 | device_name: ProBook 16 Dev Edition | category: Laptop | cost_usd: 2200 | lead_days: 5
- New engineers receive a 16-inch workstation laptop with 32GB RAM shipped 5 days before start date.
- Hardware FIDO2 security keys are mandatory for production SSH and VPN access within 48 hours of onboarding.

### mfa setup
**Status:** unsupported
**Gaps:**
- Insufficient lexical evidence in documents (score=0.37, token_ratio=0.00)

### hardware stipend rules
**Status:** supported
**Supporting facts:**
- Hardware FIDO2 security keys are mandatory for production SSH and VPN access within 48 hours of onboarding.
- sku: HW-103 | device_name: UltraSharp 27 4K | category: Monitor | cost_usd: 380 | lead_days: 4
- sku: HW-101 | device_name: ProBook 16 Dev Edition | category: Laptop | cost_usd: 2200 | lead_days: 5