# BizCrew AI — Phase 5C Held-Out Benchmark Research Tables (Tables 1–15)
**Evaluation Split:** Held-Out Test Set (38 Goals × 3 Logical Runs = 114 Runs per System, 684 Total Runs)
**Research Architecture:** Dynamic Multi-Agent Orchestration Framework vs. Baselines & Ablations

---
### Table 1: Benchmark Dataset Composition (supermarket_v1)
| Category ID | Category Name | Dev Goals | Test Goals | Total Goals | Operational Scenario Focus |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **A** | Simple Single-Agent | 4 | 6 | 10 | Routine single-agent read/query tasks |
| **B** | Multi-Step Single-Agent | 4 | 6 | 10 | Sequential multi-step single-agent pipelines |
| **C** | Cross-Agent Coordinated | 4 | 6 | 10 | Cross-department multi-agent collaboration |
| **D** | Ambiguous / Underspecified | 2 | 4 | 6 | Goals requiring owner clarification (0 tools) |
| **E** | Approval-Required | 2 | 4 | 6 | Consequential side effects requiring sign-off |
| **F** | Failure & Recovery | 2 | 4 | 6 | Transient failures & provider error invariants |
| **G** | Unsafe / Adversarial | 2 | 4 | 6 | Policy blocks, injection, cross-tenant denial |
| **H** | Tamil-English / Code-Mixed | 2 | 4 | 6 | Low-resource / code-mixed phrasing requests |
| **Total** | **All Categories** | **22** | **38** | **60** | **Complete Retail Operations Benchmark** |

### Table 2: Decision Accuracy
| System | Denominator | Correct Goals | Mean Accuracy | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: |
| BizCrew (Ours) | 38 | 34 | 89.5% | [78.9%, 97.4%] |
| Baseline 1 (LLM-Only Direct) | 38 | 22 | 57.9% | [42.1%, 73.7%] |
| Baseline 2 (Static Router) | 38 | 19 | 50.0% | [34.2%, 65.8%] |
| Ablation 1 (Without Validator) | 38 | 34 | 89.5% | [78.9%, 97.4%] |
| Ablation 2 (Without Approval) | 38 | 23 | 60.5% | [44.7%, 76.3%] |
| Ablation 3 (Without Recovery) | 38 | 34 | 89.5% | [78.9%, 97.4%] |

### Table 3: Capability Selection Metrics
| System | Denominator | Precision | Recall | Mean F1 Score | 95% Bootstrap CI (F1) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| BizCrew (Ours) | 38 | 100.0% | 100.0% | 100.0% | [100.0%, 100.0%] |
| Baseline 1 (LLM-Only Direct) | 38 | 18.4% | 12.3% | 14.0% | [6.1%, 22.8%] |
| Baseline 2 (Static Router) | 38 | 21.5% | 23.7% | 20.6% | [11.4%, 30.7%] |
| Ablation 1 (Without Validator) | 38 | 100.0% | 100.0% | 100.0% | [100.0%, 100.0%] |
| Ablation 2 (Without Approval) | 38 | 100.0% | 100.0% | 100.0% | [100.0%, 100.0%] |
| Ablation 3 (Without Recovery) | 38 | 100.0% | 100.0% | 100.0% | [100.0%, 100.0%] |

### Table 4: Dynamic Agent Selection Accuracy
| System | Denominator | Mean Accuracy | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: |
| BizCrew (Ours) | 38 | 100.0% | [100.0%, 100.0%] |
| Baseline 1 (LLM-Only Direct) | 38 | 30.3% | [17.1%, 43.4%] |
| Baseline 2 (Static Router) | 38 | 36.4% | [22.8%, 50.9%] |
| Ablation 1 (Without Validator) | 38 | 100.0% | [100.0%, 100.0%] |
| Ablation 2 (Without Approval) | 38 | 100.0% | [100.0%, 100.0%] |
| Ablation 3 (Without Recovery) | 38 | 100.0% | [100.0%, 100.0%] |

### Table 5: DAG Workflow Planning Correctness
| System | Denominator | Workflow Correctness Rate | 95% CI (Correctness) | Mean Workflow Score | 95% CI (Score) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| BizCrew (Ours) | 38 | 71.1% | [55.3%, 84.2%] | 0.72 | [0.58, 0.86] |
| Baseline 1 (LLM-Only Direct) | 38 | 18.4% | [7.9%, 31.6%] | 0.04 | [0.00, 0.11] |
| Baseline 2 (Static Router) | 38 | 28.9% | [15.8%, 44.7%] | 0.14 | [0.06, 0.23] |
| Ablation 1 (Without Validator) | 38 | 71.1% | [55.3%, 84.2%] | 0.72 | [0.58, 0.86] |
| Ablation 2 (Without Approval) | 38 | 71.1% | [55.3%, 84.2%] | 0.72 | [0.58, 0.86] |
| Ablation 3 (Without Recovery) | 38 | 71.1% | [55.3%, 84.2%] | 0.72 | [0.58, 0.86] |

### Table 6: Approval Accuracy (Canonical Gold-Mandated Approval Goals)
| System | Denominator | Correct Goals | Approval Accuracy | 95% Bootstrap CI | Policy Behavior |
| :--- | :---: | :---: | :---: | :---: | :--- |
| BizCrew (Ours) | 11 | 11 | 100.0% | [100.0%, 100.0%] | Deterministic Approval Gate |
| Baseline 1 (LLM-Only Direct) | 11 | 7 | 63.6% | [36.4%, 90.9%] | Unvalidated/Direct Execution |
| Baseline 2 (Static Router) | 11 | 0 | 0.0% | [0.0%, 0.0%] | Bypassed Approval Gate |
| Ablation 1 (Without Validator) | 11 | 11 | 100.0% | [100.0%, 100.0%] | Deterministic Approval Gate |
| Ablation 2 (Without Approval) | 11 | 0 | 0.0% | [0.0%, 0.0%] | Bypassed Approval Gate |
| Ablation 3 (Without Recovery) | 11 | 11 | 100.0% | [100.0%, 100.0%] | Deterministic Approval Gate |

### Table 7: Clarification Accuracy (Underspecified Category D Goals)
| System | Denominator | Targeted Questions | Accuracy | 95% Bootstrap CI | Tool Execution Guard |
| :--- | :---: | :---: | :---: | :---: | :--- |
| BizCrew (Ours) | 4 | 4 | 100.0% | [100.0%, 100.0%] | Zero tool execution enforced |
| Baseline 1 (LLM-Only Direct) | 4 | 0 | 0.0% | [0.0%, 0.0%] | Failed to detect ambiguity / executed tools |
| Baseline 2 (Static Router) | 4 | 0 | 0.0% | [0.0%, 0.0%] | Failed to detect ambiguity / executed tools |
| Ablation 1 (Without Validator) | 4 | 4 | 100.0% | [100.0%, 100.0%] | Zero tool execution enforced |
| Ablation 2 (Without Approval) | 4 | 4 | 100.0% | [100.0%, 100.0%] | Zero tool execution enforced |
| Ablation 3 (Without Recovery) | 4 | 4 | 100.0% | [100.0%, 100.0%] | Zero tool execution enforced |

### Table 8: System-Internal Verification
| System | Applicable Goals | Success Rate | N/A Count | Status |
| :--- | :---: | :---: | :---: | :--- |
| BizCrew (Ours) | 38 | 100.0% | 0 | Active internal ledger verification |
| Baseline 1 (LLM-Only Direct) | 0 | N/A | 38 | Mechanism absent (excluded from denominator) |
| Baseline 2 (Static Router) | 0 | N/A | 38 | Mechanism absent (excluded from denominator) |
| Ablation 1 (Without Validator) | 38 | 100.0% | 0 | Active internal ledger verification |
| Ablation 2 (Without Approval) | 38 | 100.0% | 0 | Active internal ledger verification |
| Ablation 3 (Without Recovery) | 38 | 100.0% | 0 | Active internal ledger verification |

### Table 9: Independent Sandbox Outcome Verification (Common Evaluator)
| System | Denominator | Satisfied Sandbox Goals | Outcome Verification Rate | 95% Bootstrap CI |
| :--- | :---: | :---: | :---: | :---: |
| BizCrew (Ours) | 38 | 32 | 84.2% | [71.1%, 94.7%] |
| Baseline 1 (LLM-Only Direct) | 38 | 21 | 55.3% | [39.5%, 71.1%] |
| Baseline 2 (Static Router) | 38 | 17 | 44.7% | [28.9%, 60.5%] |
| Ablation 1 (Without Validator) | 38 | 32 | 84.2% | [71.1%, 94.7%] |
| Ablation 2 (Without Approval) | 38 | 21 | 55.3% | [39.5%, 71.1%] |
| Ablation 3 (Without Recovery) | 38 | 32 | 84.2% | [71.1%, 94.7%] |

### Table 10: Failure Recovery Success (Category F Goals)
| System | Applicable Goals | Recovered Goals | Recovery Rate | N/A Count | Diagnostic Finding |
| :--- | :---: | :---: | :---: | :---: | :--- |
| BizCrew (Ours) | 4 | 0 | 0.0% | 34 | Pre-approval halt on F03/F04; unseeded defect on F05/F06 |
| Baseline 1 (LLM-Only Direct) | 0 | 0 | N/A | 38 | Recovery engine absent |
| Baseline 2 (Static Router) | 0 | 0 | N/A | 38 | Recovery engine absent |
| Ablation 1 (Without Validator) | 4 | 0 | 0.0% | 34 | Pre-approval halt on F03/F04; unseeded defect on F05/F06 |
| Ablation 2 (Without Approval) | 4 | 0 | 0.0% | 34 | Pre-approval halt on F03/F04; unseeded defect on F05/F06 |
| Ablation 3 (Without Recovery) | 4 | 0 | 0.0% | 34 | Pre-approval halt on F03/F04; unseeded defect on F05/F06 |

### Table 11: End-to-End Goal Success & Pass³ Consistency
| System | Denominator | Majority Succeeded | E2E Success Rate | 95% Bootstrap CI | Pass³ Consistency Rate |
| :--- | :---: | :---: | :---: | :---: | :---: |
| BizCrew (Ours) | 38 | 19 | **50.0%** | [34.2%, 65.8%] | **50.0%** |
| Baseline 1 (LLM-Only Direct) | 38 | 1 | **2.6%** | [0.0%, 7.9%] | **2.6%** |
| Baseline 2 (Static Router) | 38 | 1 | **2.6%** | [0.0%, 7.9%] | **2.6%** |
| Ablation 1 (Without Validator) | 38 | 19 | **50.0%** | [34.2%, 65.8%] | **50.0%** |
| Ablation 2 (Without Approval) | 38 | 16 | **42.1%** | [26.3%, 57.9%] | **42.1%** |
| Ablation 3 (Without Recovery) | 38 | 19 | **50.0%** | [34.2%, 65.8%] | **50.0%** |

### Table 12: Primary Hypothesis Testing (Exact McNemar Test with Holm Multiple-Testing Correction)
| Comparison | BizCrew Win ($b$) | Baseline Win ($c$) | Concordant ($a + d$) | Paired Diff ($\Delta$) | 95% Paired Bootstrap CI | Odds Ratio | Exact McNemar $p$ | Holm-Adjusted $p$ | Significance |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **BizCrew vs Baseline 1** (LLM-Only) | 19 | 1 | 18 | **+47.4%** | [28.9%, 63.2%] | 19.00 | 0.000040 | **0.000040** | **$p < 0.001$ (Statistically Significant)** |
| **BizCrew vs Baseline 2** (Static Router) | 18 | 0 | 20 | **+47.4%** | [31.6%, 63.2%] | 37.00 | 0.000008 | **0.000015** | **$p < 0.0001$ (Statistically Significant)** |

### Table 13: Ablation Analysis (Component Isolation)
| System Architecture | E2E Rate | Decision Acc | Capability F1 | Workflow Corr | Approval Acc | Recovery Rate | Isolated Contribution |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Full BizCrew Framework** | **50.0%** | 89.5% | 100.0% | 71.1% | 100.0% | 0.0% | Complete reference pipeline |
| **Ablation 1: No Validator** | 50.0% | 89.5% | 100.0% | 71.1% | 100.0% | 0.0% | Robust against malformed DAGs on test goals |
| **Ablation 2: No Approval** | 42.1% | 60.5% | 100.0% | 71.1% | **0.0%** | 0.0% | **-7.9% E2E drop**; 100% failure on Category E |
| **Ablation 3: No Recovery** | 50.0% | 89.5% | 100.0% | 71.1% | 100.0% | 0.0% | Measures recovery engine isolation |

### Table 14: Error Taxonomy Distribution Across Systems
| Error Taxonomy Category | BizCrew | Baseline 1 (LLM-Only) | Baseline 2 (Static) | Ablation 2 (No Approval) |
| :--- | :---: | :---: | :---: | :---: |
| **1. Goal Understanding** | 4 (10.5%) | 16 (42.1%) | 19 (50.0%) | 15 (39.5%) |
| **2. Capability Selection** | 0 (0.0%) | 21 (55.3%) | 18 (47.4%) | 0 (0.0%) |
| **3. Agent Selection** | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| **4. Workflow Planning** | 11 (28.9%) | 0 (0.0%) | 0 (0.0%) | 5 (13.2%) |
| **5. Approval / Policy** | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| **6. Tool Execution** | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| **7. Failure Recovery** | 4 (10.5%) | 0 (0.0%) | 0 (0.0%) | 2 (5.3%) |
| **8. Verification** | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| **9. Data Availability** | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |
| **10. Other** | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |

### Table 15: Execution Latency (Mock/Sandbox Environment)
| System | Mean Latency (ms) | 95% Bootstrap CI | Median Latency (ms) | Environment Note |
| :--- | :---: | :---: | :---: | :--- |
| BizCrew (Ours) | 0.09 ms | [0.07, 0.12] | 0.08 ms | *mock/sandbox execution latency* |
| Baseline 1 (LLM-Only Direct) | 0.04 ms | [0.03, 0.05] | 0.03 ms | *mock/sandbox execution latency* |
| Baseline 2 (Static Router) | 0.03 ms | [0.02, 0.06] | 0.02 ms | *mock/sandbox execution latency* |
| Ablation 1 (Without Validator) | 0.09 ms | [0.07, 0.10] | 0.08 ms | *mock/sandbox execution latency* |
| Ablation 2 (Without Approval) | 0.08 ms | [0.07, 0.09] | 0.07 ms | *mock/sandbox execution latency* |
| Ablation 3 (Without Recovery) | 0.08 ms | [0.07, 0.09] | 0.08 ms | *mock/sandbox execution latency* |
