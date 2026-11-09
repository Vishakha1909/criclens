# Cricsheet provenance record

Retrieved: 2026-11-09  
Provider: [Cricsheet](https://cricsheet.org/)  
Format: JSON 1.3.0 ZIP archives  
License: Open Data Commons Attribution License (ODC-By), as included in each
archive and described at <https://cricsheet.org/licensing/>

## Untouched raw archives

| Archive | Source URL | Bytes | SHA-256 |
|---|---|---:|---|
| `ipl_json.zip` | `https://cricsheet.org/downloads/ipl_json.zip` | 5,214,168 | `46ff2f5e41147510a55502e52ea8761b216a319974cad907d6ff2d8c2d4be495` |
| `t20s_json.zip` | `https://cricsheet.org/downloads/t20s_json.zip` | 23,330,741 | `956f29df9d2b95dd6fe12de5bc70d4522f23693e5e7e2ac4c1a004e1b541ad8e` |
| `odis_json.zip` | `https://cricsheet.org/downloads/odis_json.zip` | 21,914,715 | `ee59a7778ad4c0d7b676cd2d111a694126178b611404c2dd37e0ec8aeee3ca95` |

The archives are stored under `data/raw/cricsheet/` and are ignored by Git.
The pipeline reads selected JSON members directly from the ZIP files; it does
not alter or unpack the raw archives in place.

The download URLs are mutable as Cricsheet publishes new matches. The fetch
script intentionally refuses a newer archive with a different hash. Repeating
this exact snapshot therefore requires the preserved local archives or an
archive supplied separately under the license; updating requires a documented
new retrieval and new hashes.

## Role in CricLens

Cricsheet is structured factual evidence, not a second commentary source. It
is used to disambiguate repeated delivery labels, verify objective outcomes,
and audit event alignment. It does not establish the provenance or rights of
the commentary in source A.

The archive license governs the Cricsheet database. It does not grant rights
to unrelated commentary text.

