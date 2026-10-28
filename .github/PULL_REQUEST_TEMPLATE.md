## Public contribution boundary

Do not open a public pull request disclosing a suspected vulnerability. Use the private reporting route in `SECURITY.md`; if it is unavailable, retain the finding privately. A public PR is not a fallback disclosure channel.

Never include taxpayer data, identifiers or amounts from real cases, source documents or source paths, private workspace paths, private screenshots, raw CLI/model logs or narratives, copied return state, private receipts, credentials, ledgers or operational approval plans (including `plan.json`) in a PR, fixture, commit message or attachment. Build independent, wholly synthetic examples instead of redacting real evidence. Do not run a live-copy workflow or model inference to prepare this contribution.

## Change and contract

Describe the problem and the smallest change, referring only to public source files/specifications and generic behavior. Identify any affected command/flag, output/exit contract, approval, full-payload/state-preservation, recovery or private-file boundary. State explicitly if none is affected. Do not include private case history or authorization artifacts.

## Synthetic reproduction and regression

Provide a minimal independent synthetic fixture and steps using generic relative fixture paths in an isolated temporary workspace. Explain expected versus observed behavior in your own words, not raw output. Identify the meaningful behavior/boundary test added or changed; explain when tests are intentionally unchanged. Do not access live returns, download/update OpenTax, install skills, invoke a model or bypass a guard to demonstrate the change.

## Verification evidence and tool versions

List the public source revision, Python/OS versions and applicable non-secret tool versions. State whether a synthetic upstream stand-in was used or OpenTax was not involved. Report only commands actually run, their bounded pass/fail result and any check not run. No raw logs, private paths, environment dumps, screenshots, full reports or operational artifacts are needed. A synthetic pass is not a renewed live evaluation, tax-correctness claim or filing authorization.

## Review checklist

- [ ] All included bytes and this description are public-safe and wholly synthetic where examples or fixtures are involved; no prohibited private material is present.
- [ ] Existing-entry writes remain complete-payload, full-state verified and exact-hash approved; workspace-global single-use approval, conservative typed recovery and exclusive-writer/no-CAS limits are preserved, or are not affected.
- [ ] Source/docs/specs and affected callers are consistent with the change; no unsupported tax capability, completed research or unperformed evaluation is claimed.
- [ ] Any borrowed/adapted material has an identified source, compatible redistribution permission and preserved notices. Git attribution and public availability alone are not ownership evidence. Unresolved provenance is disclosed without private information and blocks inclusion.
- [ ] Verification evidence above separates exercised checks from checks not run; no private live operation or publication authorization is inferred.

---

Original template prose: Copyright (c) 2026 OpenTax AXI contributors, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See `LICENSES/CC-BY-4.0.txt` for the full legal text and disclaimers, and `LICENSING.md` for scope. Original executable examples remain MIT.
