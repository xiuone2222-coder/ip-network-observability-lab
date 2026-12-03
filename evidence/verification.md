# Verification Record

The native Windows Prometheus binary and Python exporter were exercised by [the smoke test](../scripts/smoke_test.py). It read scrape and alert state from the real Prometheus API on a loopback interface.

| Run detail | Value |
| --- | --- |
| Start in UTC | 2026-12-02T12:58:52.296777+00:00 |
| Binary version | prometheus, version 3.13.5 (branch: HEAD, revision: f497435984d1ca1d84cda5ed309387ac2eb1f8f6) |
| Timing | Scrape every 3 s, evaluate every 3 s, hold the alert condition for 12 s |

| Checkpoint | Elapsed | Scrape state | Alert state |
| --- | ---: | ---: | --- |
| Exporter healthy | 7.5 s | 1 | inactive |
| Exporter stopped | 12.0 s | 0 | pending |
| Alert firing | 24.1 s | 0 | firing |
| Exporter restarted | 27.1 s | 1 | inactive |

The custom exporter gauge matched 1 at the healthy and recovered checkpoints. Every checkpoint is recorded in [the JSON result](verification.json).

![Observed Prometheus checkpoints](verification-timeline.png)
