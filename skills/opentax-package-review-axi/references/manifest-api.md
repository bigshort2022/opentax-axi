# Read-only manifest API — version 1

`opentax_axi.package_review` uses Python standard library only. No installation, external calls, tax calculations or filesystem writes. Intended for POSIX systems supporting descriptor-relative no-follow opens (macOS/Linux). Reads may update filesystem access metadata.

## Inputs and output

- `capture(root, files, context)` returns a new in-memory dictionary without mutating inputs.
- `verify(root, manifest, context)` returns `True` only after full reconstruction equals the supplied manifest; otherwise raises fixed-code `ValueError`. It does not return approval or a readiness decision.
- Root is an explicit string or string-valued `PathLike`, absolute or relative to the caller's working directory. No `..`, NUL or more than 4096 characters; no symlink component, including ancestors. No implicit alias resolution. Callers must control their working directory and exclude concurrent writers.
- Files is a nonempty exact Python list of canonical POSIX relative **strings**, not globs or `Path` objects. No empty/`.`/`..` components, repeated/trailing separators, absolute paths, backslashes, nonprintable characters or invalid Unicode. Maximum 1024 UTF-8 bytes per path, 255 bytes per component. Names are case-sensitive strings, but two names resolving to the same device/inode are rejected even on a case-insensitive filesystem.
- Context is an exact dictionary with exactly `return_ref` (printable nonempty string, no surrounding whitespace, at most 128 characters), `tax_year` (exact integer 2022–2025; never bool/float), `jurisdiction` (exact string `federal` or `CA`). The opaque reference must be mapped to the correct original/amended workflow separately.
- Limits: 256 selected files, 128 MiB per file, 512 MiB total. Hash reads are at most 64 KiB each; empty regular files are allowed. The manifest validator checks counts and declared byte limits before root access; reads independently enforce actual limits.

Manifest has exact keys:

```text
schema: "package-manifest/1"
context: the validated context copy
files: sorted list of {path: relative string, size: integer bytes, sha256: lowercase hex}
digest: lowercase SHA-256 hex
```

Each file SHA-256 binds exact content bytes. Overall digest hashes ASCII-encoded canonical JSON of `{schema, context, files}`: `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)`. Thus paths, sizes, content hashes and context are bound deterministically, regardless of input selection order. Root's absolute path is not included: an unchanged, separately authorized local copy can verify. Manifest contents remain private, including names and context.

No timestamps or original/amended flag are inferred or stored. No signature, approval token or submission receipt is created. Verification validates exact manifest shape/types, compares context, freshly reads selected files and reconstructs the digest rather than trusting supplied hash fields. Changing files **and** the manifest can defeat comparison unless the original manifest is retained independently and trusted. Hash identity is not authenticity, completeness or tax correctness.

## Fixed error codes

Only these nonprivate codes are emitted by the API for invalid inputs or filesystem failures; no paths or raw exception messages are included:

| Code | Meaning / private next step |
| --- | --- |
| `package_invalid_context` | Supplied caller context has invalid shape/scalars/scope. Confirm authoritative context. |
| `package_invalid_files` | Selection is not a nonempty list, repeats names, or selects the same file through aliases. Review selection. |
| `package_invalid_path` | Supplied root or selected file name violates path rules. Obtain an explicit safe selection. |
| `package_invalid_manifest` | Manifest schema, exact fields, scalar types, relative names or uniqueness are invalid. Recover the trusted original; do not repair to obtain a pass. |
| `package_limit_exceeded` | Count, declared size or observed size exceeds a bound. Stop; narrow scope only with explicit inventory review, never silently omit required files. |
| `package_unsafe_path` | A symlink, hardlink or nonregular file/directory component is detected. Stop without rewriting files or links. |
| `package_io_error` | Missing/unreadable file/root or other filesystem failure. Investigate privately; no comparison success. |
| `package_context_mismatch` | Valid supplied context differs from manifest context. Confirm exact return/workflow rather than reusing approval. |
| `package_changed` | Fresh file records/digest differ or observed file/path metadata changed during capture. Reconcile and repeat substantive review, not automatic approval. |

A malformed embedded manifest context produces `package_invalid_manifest`, not an echoed context error. Verification of a missing selected file produces `package_io_error`; unsafe file replacements produce `package_unsafe_path`. Multiple simultaneous problems may be reported at the first detected failure only.

## Race and scope limits

All directory components are opened with no-follow directory descriptors. Selected files must be regular with link count one before and after opening. Hashing compares size/identity/mode/link count/mtime/ctime before and after reads, and rechecks selected path bindings under a reopened root after all reads. File descriptors close on failure.

These are defensive checks, **not an atomic filesystem snapshot**. A cooperating/exclusive writer policy is required. A malicious writer, unusual filesystem semantics, an ABA replacement or a change after the last check cannot be ruled out. Unselected files, live return-store state, other years/jurisdictions and later export/transmission bytes are outside the comparison. A trusted digest alone grants no permission to mutate, approve, file, sign or pay.
