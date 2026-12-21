# Security policy

## Supported versions
Only the latest pre-release on the development branch receives fixes.

## Reporting a vulnerability
Report privately to the maintainer through GitHub's private vulnerability reporting for this repository (Security tab), not in public issues. Include steps to reproduce with invented text only.

## Design commitments
- No network access and no subprocess calls in the package (enforced by tests).
- Documents are data, never instructions; embedded instructions are reported, not followed.
- Reports escape document content; HTML reports forbid scripts via Content-Security-Policy.
- Voice profiles store aggregate metrics only and are deletable.
See `docs/security-privacy-ip.md` for the full review.
