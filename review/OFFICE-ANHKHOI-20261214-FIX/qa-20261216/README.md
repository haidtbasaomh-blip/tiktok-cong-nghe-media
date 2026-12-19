# MX101 corrected export — independent QA evidence, 16 December 2026

Exact MP4 SHA b22b6acf3638f51b54ce7b37850175613f70932303a3fa02ca74f41423457d16; source media commit 9d2cff08fbfb1088ba3235d368190abfa240cf97, folder review/OFFICE-ANHKHOI-20261214-FIX. Video was not re-rendered in this run.

Full decode, 720×1280 H264/AAC 58s, 15 subtitle cues matching export narration, two XLSX hashes/types/formula and numeric/text totals400/220 PASS. No native Excel execution claimed. Seven exact frames at3/9/17/26/35/44/54s were visually inspected; original illustration disclosure, captions, red markers, before/after values are visible. This is not continuous video playback or human audition.

Independent faster-whisper-small CPU int8, beam5/VI, FFmpeg mono16k float PCM, no VAD; telemetry off, cached model snapshot536b0662742c02347bc0e980a01041f333bce120, transcription offline. Raw normalized similarity0.8228; ASR represents spoken numbers/cells as120/B2/OB5. Separate numeric-surface diagnostic0.9882, exact exemplar numeric facts and B-cell reference sequence match. Remaining lexical ASR substitutions: và/vào, chọn/trọn. Diagnostic does not grant publication approval and does not change any publisher threshold.

QA script repaired to read narration from hash-matched export metadata, rather than stale original series after a narration revision. Uses explicit existing --model-dir, local_files_only, and FFmpeg PCM to avoid PyAV input incompatibility.12 offline tests PASS; changed SHA/ID, missing narration, altered values400→500/180→190, cells/ranges, reordered values remain detectable. No API/Buffer/network calls in tests.

Reproduce: python -m unittest discover -s tests -p test_qa_office_audio.py -v
Then use existing faster-whisper==1.2.1 and av==16.1.0 dependencies with a local model: python tools/qa_office_audio.py --input review/OFFICE-ANHKHOI-20261214-FIX --only MX101 --model-dir /path/to/existing/model
No new account or paid inference used. First dependency attempt lacked socksio; installed that dependency, reused one model download, then transcription completed. No credential changes or proxy bypass.

HOLD: current publisher has no tested Excel proof path. Do not relabel this as native capture or final approval, do not reuse old MX1010.8039 evidence, and do not insert candidate just to force release. Next: implement an Excel-specific, tested verification path that preserves raw score, validates the actual XLSX/types/critical facts and all existing rights/hash/subtitle/visual/audio/quota/idempotency gates. Rollback: restore previous QA script; evidence is immutable historical output, not permission to repost.
