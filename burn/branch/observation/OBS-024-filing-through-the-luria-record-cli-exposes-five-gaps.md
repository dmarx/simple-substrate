# Added: OBS-024 — Filing through the luria-record CLI exposes five gaps

**Disposable snapshot comparison — not publication or approval.**

- **Scheme:** OBSERVATION
- **Standing (after):** Observed
- Native identity: c05dc7d4-b265-55f4-80f4-8f4072fd1677

## After

    {
      "assertions": [],
      "body_references": [
        "89e1c837-79ae-5a44-af55-dd47efd9e701"
      ],
      "fields": {
        "code": "OBS-024",
        "source": "Claude Code session, December 2026; filings G166-G173 and the check conversion chain",
        "status": "Observed"
      },
      "scheme": "OBSERVATION",
      "title": "Filing through the luria-record CLI exposes five gaps"
    }

### Body (89e1c837-79ae-5a44-af55-dd47efd9e701)

The first CLI-only filings (OBS-023, DEC-003, WS-015, then the check conversion) worked, and exposed these gaps:

1. `query --sparql`, `draft --inputs`, `--profile`, `--migration` and `--requires` take file paths only, so even a one-line query or guard needs a temporary file.
2. Rebasing field guards (`--requires`) are written by hand; nothing derives `{entry, scheme, field, equals}` from an entry's current value (a `guard ENTRY FIELD` helper would).
3. Drafting does not validate reference targets; a mis-parsed identity reached a draft's evidence and was caught only on review.
4. Publishing a chain still goes through `scripts/direct_publication.py`; the CLI has no command for it.
5. A development environment with an editable install runs whatever branch is checked out, so `python -I` verification can silently use the wrong code.
