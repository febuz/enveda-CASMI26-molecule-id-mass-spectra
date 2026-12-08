CASMI production: source-bound stereo recovery, 8 December 2026
=============================================================

This replaces a 10,000-structure pilot with a resumable CPU factory. The
release gate is at least 1,100,000 unique valid exact graph representations,
including specified stereochemistry, charge, isotopes and enhanced stereo.
Source rows and connectivity groups are reported separately and never used
to inflate that count. No thermodynamic stability certificate is implied.

Scope
-----

M2 chemical_structure, source_structure_map and their control tables use the
physical v1 Arrow contract. M3 has two 4,096-bit radius-2 Morgan fingerprints
per structure, with and without chirality. M4 preserves original COCONUT
chemical and NPClassifier annotations with source evidence. A chemical class
is not an organism taxon. Missing taxonomy is absent, never guessed.

This module does not claim that M1 spectra or M5/M6 embedding migration is
finished. Existing embedding arrays remain separate source artifacts until
their full source, checkpoint, preprocessing, eligibility-mask and row-map
bindings are independently verified. No forward MS/MS or GPU run is implied.

Frozen primary sources
---------------------

* COCONUT original November 2026 CSV ZIP: 199,108,039 bytes, SHA-256
  81f3edc1731f01da289fe6b84d162667863e331d52041a781565e1af2eb79939.
* NCBI PubChem CID-SMILES.gz, retrieved 8 December 2026: 1,491,165,496 bytes,
  SHA-256 68d1ea955337c6d4645f9deda75eca3f76241e4870adb2533b6f3ea533e91739.

The legacy pool deliberately removed @, / and backslash stereochemical
marks. The producer joins a frozen selection of 1,500,000 legacy CIDs to the
original PubChem records by the SAME CID. Recovery requires equal stereo-free
graphs, equal formula, equal graph-calculated exact mass and agreement with
the legacy rounded stored mass within 0.002 Da. A mismatch is quarantined.
The source need not specify every stereocentre; source uncertainty survives.
Only assigned stereochemistry demonstrably absent from the legacy structure
is counted as restored. No new R/S or E/Z assignments are invented.

The chemically eligible production scope is one neutral closed-shell connected
component, mass 100--1200 Da, elements H/C/N/O/F/P/S/Cl/Br/I. Rejected salts,
metals, radicals, invalid inputs and graph mismatches retain source locators.
The original source exports remain intact. A record hash in source_records
is explicitly the identity projection (upstream ID, source SMILES, chemical
taxonomy), not a claim that every unused CSV field was hashed individually.

Recovery audit extension v1
--------------------------

stereo_recovery_audit is an additional physical Arrow table defined exactly
in production.py. Primary key: source_record_id. structure_id is a nullable
FK into chemical_structure. It contains original CID, legacy/source SMILES,
legacy IK14, three equality checks, assigned-before/after and unspecified-after
counts, recovery_status and lineage_id. It is an audit, never training truth.
The separate production_source_links extension records every source row's
accepted/excluded/invalid/quarantined disposition and reason. Both extensions
are included in the private control package and in the Kaggle readback checks.

Statuses are restored_from_same_cid, partially_restored, restored_relative,
source_stereo_unspecified, already_retained, not_applicable, source_mismatch.
Fully recovered and partial/relative recovery are reported separately. Audit
rows outside the production chemistry scope do not count as published
restorations; production_report.json provides both populations. A claim of
recovery means restored FROM THE ORIGINAL SOURCE, not experimental proof that
a test analyte has that full absolute configuration.

Execution and crash recovery
----------------------------

Run on node2 with RDKit 2026.03.3, Arrow, Polars and NumPy, under cap95/nice19.
Use the EDS2 production root, not the nearly full pmem1 volume. No GPU or new
Ada server is required. The first run used four workers; it resumed with
sixteen workers. A subsequent per-NUMA measurement found node0 at 4.9% busy
and node1 at 96.7%, so only our own processes moved to NUMA0 cores 2--17,50--65.
All allocations use cap95/nice19; cores 0/1/48/49 remain excluded. Resource
history is in execution_resources.json. Shards contain 10,000 source records.
SQLite WAL commits both the
global structure deduplication state and the output-file receipt in the same
transaction AFTER atomic Parquet publication. A pre-commit crash rolls back
the IDs and allows replacement of that uncommitted shard. A committed shard
is skipped only after its file hashes pass. Exclusive locks prevent two
writers or two controllers from running simultaneously.

The controller waits for source target selection and an existing producer,
then runs the other source, finalization and independent release validation.
It stops after repeated failure, records the error, and does not publish an
unvalidated dataset. Source/config/producer hashes prevent mixing code
versions in one resumed run. Source exports are rehashed at finalization.

Release claims
--------------

BUILT.json means packaging has finished; it is not READY. READY.json requires
the minimum unique count, two fingerprints per structure, complete selected
CID reconciliation, file hashes, exact physical schemas, global PK uniqueness,
all available FK relationships, fingerprint payload/popcount checks, every
structure ID recomputed from its stored exact representation, and chemical
SMILES/mass/formula/stereo roundtrips on a deterministic sample (default every
100th row of each shard). The sample count is explicit in the report. Source
chemistry has already been parsed and recomputed for every accepted record.

The production run and independent Kaggle dataset readback are distinct
states. Kaggle publication/version and readback receipts must be recorded
before claiming that consumers can use the uploaded production datasets.
No leaderboard improvement is claimed without a separate paired evaluation.
