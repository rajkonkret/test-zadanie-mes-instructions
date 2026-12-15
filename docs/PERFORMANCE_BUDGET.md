# Performance and resilience contract

Release digest: NOT ASSIGNED
Test environment: local Python 3.14.2, SQLite, no concurrency load

## Initial budgets

| Operation | Target load | p95 | p99 | Error rate | Query count |
|---|---|---|---|---|---|
| Create tyre | 20 RPS, 1,000 records | 300 ms | 1 s | <=0.1% | <=2 |
| List tyres | 20 RPS, 100 results | 300 ms | 1 s | <=0.1% | 1 |
| Get tyre | 50 RPS | 300 ms | 1 s | <=0.1% | 1 |
| Adjust stock | 20 RPS | 300 ms | 1 s | <=0.1% | <=2 |
| Login | 5 attempts/60 s/IP/login | 300 ms | 1 s | <=0.1% excluding 429 | 1-2 |
| General API | 60 requests/60 s/IP | 300 ms | 1 s | <=0.1% excluding 429 | 1 |

SLO, RTO and RPO: NOT DEFINED. SQLite backup and recovery: NOT IMPLEMENTED.

## Status

No k6 or benchmark evidence exists. Load, soak, fault and recovery gates are NOT VERIFIED.
