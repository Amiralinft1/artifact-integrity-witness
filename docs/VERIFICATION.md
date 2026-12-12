# Verification record

This file records only outcomes observed on the deployed GenLayer contract. It does not imply that every result branch has been tested.

## Deployed contract

- Address: `0xCFa502d2B9B94DfECa5C2835224eFC27E707A2A3`
- Deploy receipt: [0x047a52c0…69f01ed2](https://explorer-studio.genlayer.com/tx/0x047a52c0f93d38304f50f4af7930d876aa47bf4eb53741474d13792569f01ed2)
- Deploy execution: `SUCCESS`; consensus: `Accepted`; transaction: `FINALIZED`.

## Observed witness calls

| Case | Inputs | Outcome | Receipt |
|---|---|---|---|
| No comparable artifacts | PyPI `orjson` `3.13.0`; GitHub `ijl/orjson`, tag `3.13.0` | `NO_COMPARABLE_ARTIFACT` | [0x82486ec3…6b87e9f](https://explorer-studio.genlayer.com/tx/0x82486ec3c707aeb00f85c67c0ce4be68be85984782e45141346f3196f6b87e9f) |
| Matching hashes | PyPI `btclib` `2026.10.28`; GitHub `btclib-org/btclib`, tag `v2026.10.28` | `MATCH`; 2 common assets, 2 matching, 0 mismatching | [0x0ee234fe…b646210](https://explorer-studio.genlayer.com/tx/0x0ee234fe07b146fb8b9188a85684e50c94efc43322b516fcfb23a5b55b646210) |

For the `btclib` call, the accepted report contains:

- `btclib-2026.10.28-py3-none-any.whl` — PyPI and GitHub reported SHA-256: `d7c725ab186cbe6a8dc68ce2af85c9c9694d504d56060e98a6eb3c9ba585a0fc`
- `btclib-2026.10.28.tar.gz` — PyPI and GitHub reported SHA-256: `82bb3907da76137db202a736e40f4a327192310247cfe3939e81c54addb1e2e5`

## State and history readback

A `get_state()` view returned:

```json
{
  "history_count": "2",
  "last_checker": "0x7eb2e7d371103c70a8e34787c50758601c995317",
  "last_status": "MATCH",
  "match_count": "1",
  "mismatch_count": "0",
  "no_comparable_count": "1",
  "unavailable_count": "0",
  "witness_count": "2"
}
```

Both history entries were read back: index `0` was the `orjson` `NO_COMPARABLE_ARTIFACT` report; index `1` was the `btclib` `MATCH` report with both identical digest pairs.

## Coverage limits

- Observed on-chain: deployment, successful consensus-backed `NO_COMPARABLE_ARTIFACT`, successful consensus-backed `MATCH`, counter updates, and history readback.
- Not yet observed on-chain: `MISMATCH` and `SOURCE_UNAVAILABLE`.
- The contract compares publisher-reported SHA-256 values; it does not download or independently hash the artifact bytes, and it does not establish build provenance.
