"""Offline, private filing queue view. It cannot approve or submit a return."""

import html
import re


def render(assessment, source_sha256):
    if assessment.get("schema") != "filing-assessment/1" or not re.fullmatch(
        "[a-f0-9]{64}", source_sha256
    ):
        raise ValueError("INVALID_FILING_VIEW_CONTEXT")

    def esc(value):
        return html.escape(str(value), quote=True)

    cards = []
    for row in assessment["rows"]:

        def items(values):
            return (
                "<ul>" + "".join("<li>" + esc(v) + "</li>" for v in values) + "</ul>"
                if values
                else '<p class="muted">None recorded.</p>'
            )

        checks = "".join(
            "<li>" + esc(k) + ": <strong>" + esc(v) + "</strong></li>"
            for k, v in row["checks"].items()
        )
        cards.append(
            '<article><p class="eyebrow">'
            + esc(row["tax_year"])
            + " · "
            + esc(row["jurisdiction"])
            + "</p><h2>"
            + esc(row["decision"].replace("_", " "))
            + "</h2><p>Filing status: "
            + esc(row["filing_state"].replace("_", " "))
            + "</p><h3>Next actions</h3>"
            + items(row["next_actions"])
            + "<details><summary>Material blockers and dependencies</summary><h4>Blocking issue IDs</h4>"
            + items(row["blocking_issue_ids"])
            + "<h4>Explicit dependencies</h4>"
            + items(row["dependencies"])
            + "</details><details><summary>Documented residuals</summary>"
            + items(row["residual_issue_ids"])
            + "</details><details><summary>Recorded checks</summary><ul>"
            + checks
            + "</ul></details></article>"
        )
    return (
        """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"><title>Private filing queue</title><style>*{box-sizing:border-box}body{background:#f2f5f8;color:#16283a;font:16px/1.6 system-ui;margin:0}main{max-width:1120px;margin:auto;padding:30px 20px}h1{font-size:38px;line-height:1.15}h2{font-size:23px}h3{font-size:17px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:18px}article,section{background:white;border:1px solid #d8e1ea;border-radius:14px;padding:22px;margin:16px 0;min-width:0}.notice{background:#fff4df;border-left:5px solid #b67521;padding:17px}.eyebrow{font-size:12px;font-weight:800;letter-spacing:1px;color:#2155a0}.muted{color:#5f6c7c}p,li,code{overflow-wrap:anywhere}details{margin-top:15px}summary{cursor:pointer;font-weight:650}</style></head><body><main><p class="eyebrow">PRIVATE / FILING-FIRST PREPARATION</p><h1>Supportable returns.<br>One useful next action.</h1><p class="notice"><strong>Preparation view only — not filing authorization.</strong> A review candidate is not a tax-law opinion, package approval, submission or acceptance. This file may contain private workflow details; do not upload or share it.</p><section><h2>How to use this queue</h2><ol><li>Confirm which returns were actually filed before choosing original versus amended preparation.</li><li>Resolve consequential facts, figures and treatment with evidence or focused professional review.</li><li>Keep documented, reviewed nonmaterial residuals visible without freezing unrelated ready work.</li><li>A capability gap here does not mean you cannot file: use another verified preparation route where necessary.</li><li>Stop research when it will not change the filing decision, material figures or required treatment.</li></ol></section><div class="grid">"""
        + "".join(cards)
        + """</div><section><h2>Source and scope</h2><p>This is a derived read-only view, not a competing tax-input ledger. Reconcile it with authoritative private controls. Unknown is not zero; a reported prior filing does not establish correct opening basis or carryovers.</p><p>Source snapshot SHA-256: <code>"""
        + esc(source_sha256)
        + """</code></p><p>Keep source reconciliation, calculations, engine coverage, rendered forms, professional review, exact-package approval, submission authorization and acceptance separate.</p></section></main></body></html>"""
    )
