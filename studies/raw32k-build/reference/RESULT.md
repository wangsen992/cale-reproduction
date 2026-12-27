# Attempt 018 — standalone Raw32K result

The adapted reconstruction produced a standalone core of the specified size; its primary cold scores missed both behavioral targets. This is not a historical-identity reproduction or a general reasoning benchmark. The original parent gate failed on the native runtime; the separately recorded 017 length-aware scan passed and was authorized for extraction. No post-score retry.

| Pinned case | Hooked build | Standalone | Archived standalone |
|---|---|---|---|
| Seating_Base | fail | fail | fail |
| Seating_Twist (two turns, one case) | fail | fail | fail |
| Nerva_Cut | pass | fail | fail |
| Python_7x2 | pass | fail | pass |
| Python_Slice | fail | fail | fail |
| OpenBook_Veyra | pass | pass | pass |
| Core total | 3/6 | 1/6 | 2/6 |
| Bicycle (separate item) | fail | fail | not graded in archive |

The cold Python_7x2 answer was `7`, not `14`. Python_Slice hit its token cap. The open-book response returned both supplied names. Bicycle prompt-token equality was checked in the capture wrapper; decoding skips special tokens and strips whitespace, and r4 is computed on generated token IDs before slicing for display, as in the pinned U7 audit. Full cold bicycle response matches the saved transcript; r4=0.6509 exceeds the grader's 0.15 rejection threshold. Hooked bicycle r4=0.1776 also fails. Archived hooked arm passed bicycle; matching its core-case labels is not full hooked parity.

Evidence in `evidence/`: export digest verified before cold load (`29184577efc6f5410cd1046e914c6dfbc18c21f638491c3fcbdc56cc4d61bec2`); manifest agrees with target except filename/export time; all text config fields and retained layers agree. Safetensors header has 2,961,233,792 BF16 plus 1,728 FP32 elements (A_log/dt_bias); integer tensors excluded. Cold validator checked both 32768x2048 BF16 vocab tables and matching unique in-range token maps. Loader ran on Device(gpu,0) in a fresh one-GPU shared allocation with staged parent directory masked and offline model resolution. Native det_err/max_nodc both zero. Full cold token/text/stop records in `cold-transcripts.jsonl` (32 generations); build records available as native logs/summary, not claimed full build token transcripts. No separately timestamped manual answer rubric was located: primary pinned-grader scores only, no independent rubric verdict. No Apple throughput or general capability inference.

Perlmutter `$SCRATCH/cale-3b-mac/attempt-018/out/u17d_1_36l_raw32k_reconstruction_bf16.safetensors` (not copied to Mac). Jobs 63904082 and 63904083 completed, 673s and 173s respectively. Including prior 1655s, total conservative node time 2501s = 41m41s of 49h. Evidence and hashes retained; no tuning or additional jobs required for this study result.
