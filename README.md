# ArtifactIntegrityWitness

A standalone GenLayer Intelligent Contract that compares the SHA-256 digests reported by PyPI and a tagged GitHub Release for artifacts with exactly matching filenames. It records consensus-backed results and a history on-chain.

> **Important:** The contract compares digest metadata returned by the two APIs. It does not download the release files or independently hash their bytes, verify a build, or establish publisher identity or provenance.

## Repository layout

- [`contracts/artifact_integrity_witness.py`](contracts/artifact_integrity_witness.py) — contract implementation.
- [`docs/VERIFICATION.md`](docs/VERIFICATION.md) — deployed test receipts, observed state, and coverage limits.

## How it works

Call `witness_release(package_name, version, github_owner, github_repo, github_tag)` with the PyPI project/version and GitHub repository/tag. The contract builds requests for the fixed public PyPI and GitHub API hosts; input values are validated as URL-safe path segments.

Within `gl.eq_principle.strict_eq`, validators fetch the API responses, normalize valid SHA-256 digests by filename, and compare the filenames present in both sources. The agreed report is then stored with aggregate counters and the caller address. The report includes at most 12 common artifact entries; counts are calculated across the common eligible filenames.

A disagreement during strict consensus can prevent the state update. It is not recorded as an artifact `MISMATCH`.

## Result statuses

- `MATCH` — one or more same-named artifacts are present in both sources, and all compared reported digests are equal.
- `MISMATCH` — at least one same-named artifact has different reported digests.
- `NO_COMPARABLE_ARTIFACT` — no common filename with a valid SHA-256 digest is available in both sources.
- `SOURCE_UNAVAILABLE` — a request fails, the response cannot be parsed, or the API response has an unexpected shape.

## Read methods

- `get_state()` — latest status and checker, aggregate counters, and history length.
- `get_last_report()` — latest normalized witness report.
- `get_history_entry(index)` — a report from history, using a zero-based index.

## Example call

```text
witness_release(
  "btclib",
  "2026.10.28",
  "btclib-org",
  "btclib",
  "v2026.10.28"
)
```

The tag may include a leading `v`.

## Deployed instance

- **Contract:** `0xCFa502d2B9B94DfECa5C2835224eFC27E707A2A3`
- **Network:** GenLayer StudioNet
- **Deployment transaction:** [0x047a52c0…69f01ed2](https://explorer-studio.genlayer.com/tx/0x047a52c0f93d38304f50f4af7930d876aa47bf4eb53741474d13792569f01ed2)

## Observed results

The deployed contract has produced and finalized both results below:

| Inputs | Result | Transaction |
|---|---|---|
| PyPI `orjson` `3.13.0`; GitHub `ijl/orjson`, tag `3.13.0` | `NO_COMPARABLE_ARTIFACT`; zero shared eligible artifacts | [0x82486ec3…6b87e9f](https://explorer-studio.genlayer.com/tx/0x82486ec3c707aeb00f85c67c0ce4be68be85984782e45141346f3196f6b87e9f) |
| PyPI `btclib` `2026.10.28`; GitHub `btclib-org/btclib`, tag `v2026.10.28` | `MATCH`; 2 shared artifacts, 2 matches, 0 mismatches | [0x0ee234fe…b646210](https://explorer-studio.genlayer.com/tx/0x0ee234fe07b146fb8b9188a85684e50c94efc43322b516fcfb23a5b55b646210) |

The `btclib` report recorded matching PyPI/GitHub digests for:

- `btclib-2026.10.28-py3-none-any.whl` — `d7c725ab186cbe6a8dc68ce2af85c9c9694d504d56060e98a6eb3c9ba585a0fc`
- `btclib-2026.10.28.tar.gz` — `82bb3907da76137db202a736e40f4a327192310247cfe3939e81c54addb1e2e5`

A subsequent readback showed two stored history entries: index `0` was the `orjson` result and index `1` was the `btclib` result. The aggregate state reported one match and one `NO_COMPARABLE_ARTIFACT` result. See [`docs/VERIFICATION.md`](docs/VERIFICATION.md) for the detailed record.

**Coverage note:** A real `MISMATCH` case and a real `SOURCE_UNAVAILABLE` case have not yet been observed on-chain.

## Limitations

- `MATCH` confirms equality between the digest values reported by the two APIs for common filenames; it is not an independent download-and-hash check.
- The contract does not prove that an artifact was built from particular source code or that either publisher is trustworthy.
- API changes, rate limits, or differing observations may lead to `SOURCE_UNAVAILABLE` or prevent strict consensus.
- Each successful witness call appends to on-chain history and may incur transaction and storage costs.
