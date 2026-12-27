# Publication notes

This repository is the folder-based distribution of the three study kits. Historical outputs are checked in as evidence, not as golden answers to optimize against. New runs use new output directories. The checkpoints are downloaded from pinned external repositories and verified by SHA-256; none is included here.

## Evidence copies

Local account/workspace prefixes in the historical build log and the 3B Mac audit's archived startup and diagnostic records have been replaced with neutral labels in the repository copies. Prompt IDs, output IDs, score fields, checkpoint digests and released model files were not changed. The original archives remain untouched. The per-study distribution checksums cover the copies in this Git repository. Runtime instructions were updated to use this folder layout rather than the local tarballs.

## Upstream material

- Cale sources remain under their upstream MIT terms. See the included source licenses: [3B build](studies/raw32k-build/SOURCE-LICENSE), [3B audit](studies/published-3b-mac/SOURCE-LICENSE), [5.90B replay](studies/published-5.9b-mac/upstream/LICENSE).
- The Qwen parent and the derived reconstruction weights are subject to the [parent license](studies/raw32k-build/PARENT-LICENSE). Third-party files retain their original terms; no blanket replacement license is applied to them.
- The 5.90B repo copy uses the v3 bounded replay harness. The historical reports and two independent reviews describe earlier versions and their limitations; they are not confirmation of a historical M5 rerun or of a third-party replication.
