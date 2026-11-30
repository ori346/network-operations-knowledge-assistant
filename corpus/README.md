# Demo corpus

The demo corpus seeds the pre-seeded vector store, SDG generation, and the
RAG evaluation set — one corpus, three consumers (per the architecture
spec).

## Composition (per the approved architecture)

| Source | Documents | Notes |
|--------|-----------|-------|
| GSMA 3GPP subset (HF `GSMA/...` 3GPP collections) | ~150 | Public, permissive license; fetched at ingestion time — not stored in this repo |
| O-RAN subset (HF O-RAN collections) | ~50 | Public, permissive license; fetched at ingestion time |
| Synthetic operator-style runbooks | 10 | **In this repo** (`runbooks/`), Apache-2.0, fictional operator — demonstrates the proprietary-document ingestion path without shipping proprietary data |

## Synthetic runbooks

Ten runbooks across the five knowledge domains (two per domain):

| Domain | Runbooks |
|--------|----------|
| Alarm Triage & Incident Response | `RB-ALM-001` cell site outage triage, `RB-ALM-002` transport link degradation |
| IP/Transport Troubleshooting | `RB-IP-TRAN-001` BGP flap recovery, `RB-IP-TRAN-002` MPLS LSP congestion |
| RAN Operations | `RB-RAN-001` gNB high PRB utilization, `RB-RAN-002` O-RU firmware mismatch |
| Core Network (5GC/EPC) | `RB-CORE-001` AMF registration storm, `RB-CORE-002` MME SCTP flapping |
| Escalation & Vendor Coordination | `RB-ESC-001` BTS failure escalation criteria, `RB-ESC-002` vendor TAC engagement |

All runbooks are synthetic and reference a fictional operator. They
cross-reference each other by runbook ID, which exercises multi-document
retrieval.

## Loading the corpus

`packages/bootstrap` uploads `runbooks/*.md` to the S4 bucket
(`python -m bootstrap upload-corpus`); the ingestion-pipeline chart parses
(Docling), chunks (HybridChunker, max_tokens=512), embeds via OGX
(OTel-Embedding-109M), and registers them into the pgvector-backed OGX
vector store. GSMA subsets are fetched by the ingestion job from
HuggingFace — see the ingestion chart values at deploy time.
