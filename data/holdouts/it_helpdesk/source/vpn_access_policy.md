# Corporate VPN & Remote Access Policy

- All remote employees must connect through **WireGuard-Corp Gateway (vpn.oceanops.internal)** using SSO + FIDO2 or TOTP MFA.
- Idle VPN sessions automatically disconnect after **45 minutes** of inactivity.
- Split tunneling is disabled on engineering laptops; full-tunnel mode is mandatory when accessing production clusters.
- Contractor VPN tokens expire automatically after **90 days** and require sponsor renewal in the IT portal.

