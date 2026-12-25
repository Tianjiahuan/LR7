# FINAL STATUS — 17 December 2026

The initial recovery history below is retained for provenance. The model was restored and hash-verified; all 380 live episodes and all 370 eligible traces were completed and audited. The final report and actual local CI logs are in final_results/. The A/A gate passed; both candidate and fixed failed on protected tasks 25, 26 and 35. Exact token pairs on the live dev set matched 3/10, not 10/10. Remote CI was not executed. No synthetic/replay data was included in the live counts.

---

# LR7 — checkpoint recovery status

The original execution directory /workspace/scratch/787bbbaf4270/LR7 and former synchronization directory /workspace/scratch/1cd67c5ac6bd/LR7 were not accessible in the current environment. Neither the original GGUF nor llama-server was found. The original process state cannot be verified from this environment; no duplicate model process was launched.

Recovery sources: LR7_PyCharm_Checkpoint.zip Library version 5 (65 episodes) and LR7_PyCharm_Project.zip Library version 10 (68 episodes). The frozen manifests and identical overlapping episode bytes were checked by sync_checkpoint.py, which copied three additional completed episode files and used SQLite's backup API for the trace database. All 68 saved episode JSON files have source=live. Previously observed but not archived episode counts are not treated as recoverable. Replay is excluded.

Counts: dev_off 10/10, dev_on 10/10, base 12/90, aa 12/90, candidate 12/90, fixed 12/90. Total 68/380; 312 remaining based on this archive.

audit_traces.py cannot run in the current recovered environment because MLflow is not installed. As a read-only fallback, audit_traces_sqlite.py verifies integrity, trace presence, parent relationships, step order/types, token totals and tags directly in the SQLite database for 58/58 traced live episodes. This does not constitute a new MLflow API audit. Replay and untraced dev_off episodes are excluded. See trace_audit_sqlite.log and dashboards/trace_audit_sqlite.csv. Full finalization and remote CI have not been executed in this recovery.

Resume only after original environment is accessible and the process status established, or a confirmed stopped original environment can be replaced with the identical model weights and runtime. Required original Qwen3-4B-Instruct-2507 GGUF Q4_K_M SHA256: 2fde00ce69dd4899c70d020845e2638353015bba0fdf161b3eb965f2bca4464e; llama.cpp b12919; AgentDojo workspace v1.2.2; pinned requirements.txt. See runtime_note.md, recover_memory.sh and README.md. If any additional original live episodes and matching trace database are recovered, sync them before resuming. Do not substitute replay/synthetic episodes. Finalization requires all 380 genuine episodes.

## Subsequent authorized recovery

The initial blocked state above has changed. The identical model artifact was located at the Bartowski HF URL in runtime_note.md, with a matching X-Linked-ETag (the downloaded file itself must still pass SHA256). llama.cpp b12919 Linux x64 was downloaded and its release archive verified. The Python environment was reinstalled; the frozen manifests were checked successfully, and pytest completed 18 passed (1 deprecation warning). The original MLflow API audit is now restored and passed 58/58 as shown in trace_audit_recovery.log and dashboards/trace_audit.csv. The model download and recovery launcher are in progress. This checkpoint still includes 68 live episodes; no new inference result is asserted here.
