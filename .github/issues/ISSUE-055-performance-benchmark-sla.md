# [ISSUE-055] Performance Benchmark Suite & P95 OLTP Latency Sign-Off

| Issue Field | Value |
| :--- | :--- |
| **Issue ID** | `ISSUE-055` |
| **Epic** | Epic 11: Enterprise Security, Podman CI Pipeline & High Availability |
| **Labels** | `performance`, `benchmarks`, `sla`, `sign-off`, `priority:critical` |
| **Target Codebase Files** | `setup/benchmark_oltp.py` |
| **Dependencies / Blockers** | [ISSUE-050](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-050-wave-5-multiworker-load-test.md), [ISSUE-052](file:///Users/agarwalsh/git/odoo/.github/issues/ISSUE-052-containerized-ci-workflow-matrix.md) |

---

## 1. User Story

> **As Lead Technical Program Manager & Principal Architect, I need comprehensive OLTP transaction benchmarks executed against PostgreSQL 16 and SQL Server 2022 under identical hardware to certify that P95 transaction latency on MSSQL is within <= 5% variance.**

---

## 2. Detailed Technical Implementation Steps

1. Author automated benchmark suite `setup/benchmark_oltp.py` measuring P50, P90, P95, P99 latencies for:
2.   - 10,000 Sales Order Confirmations (`sale.order.action_confirm()`)
3.   - 10,000 Customer Invoice Postings (`account.move.action_post()`)
4.   - 10,000 Inventory Quant Transfers (`stock.picking.button_validate()`)
5.   - 50,000 POS Ticket Checkouts (`pos.order.create()`)
6. Compute variance between PostgreSQL 16 and SQL Server 2022.
7. Produce formal Performance Certification Sign-Off document.

---

## 3. Acceptance Criteria & Quality Gates

- [ ] P95 latency variance between MSSQL 2022 and PG 16 <= 5.0%.
- [ ] Sustained throughput >= 1,200 req/s per 16-core app server node.
- [ ] Formal PRD Acceptance Sign-Off completed.

---

## 4. Verification & Automated Test Command

```bash
python3 setup/benchmark_oltp.py --db_backend=mssql --iterations=10000
```
