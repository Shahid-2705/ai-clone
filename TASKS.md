# Windows local release checklist

- P0–P1 verified. Native environment, registration, consent, clone creation and streaming chat.
- P2 verified locally. Queued indexing, Windows parser limits, traceable answers, duplicate rejection, binary fixtures and latest-version retrieval.
- P3 verified locally. Approval, conflict examples, expiry sweep, reviewed consolidation, history, deletion and restart persistence.
- P4 verified on synthetic roles. Field provenance and clone policies, plus blind scoring of role format on six cases repeated before and after a correction.
- P5 verified locally. Cost, risk and hours eligibility, weighted matrix, structured choices, sensitivity and risk displays. Written constraints still need human review.
- P6 verified on synthetic prompts. Feedback to proposed memory to approval to profile revision, version restore and before/after response checks.
- P7 verified on laptop. Model-specific calibration, cache timing, bounded concurrency, resource samples and low-memory policy tests. Actual hardware exhaustion was not induced.
- P8 verified for the tested Chrome workflows. Mobile navigation, keyboard focus, decision charts, multi-page lists, chat, documents, memory and session logout.
- P9 local readiness checks passed. Separate installation on this Windows host, schema comparison, isolated database, parser checks, injection fixture, permissions, account erasure, offline docs, build, launch and restart.

## Local follow-up

- Reviewed active dependencies, access controls, session handling and document context. See docs/security-review.md.
- Completed a paced ten-minute inference workload after two thermal stops. See docs/validation.md. Keep the limits in place.
- Added a paired profile comparison with randomized blind ratings and separate synthetic fixtures. Personal evaluation still requires consented reference examples and ratings.

## Further release work
1. Before broader distribution, repeat setup on another physical Windows host and independently assess security. Test adversarial corpora, long workloads and recovery on real memory pressure.
2. Before claiming personal fidelity, conduct blinded human evaluations using consented representative data. Marker adherence is a narrower result.
3. Before scaling, benchmark database-backed vector indexing, durable job recovery, role pagination beyond 100 and encrypted local storage.
