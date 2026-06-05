# Training knowledge (55-prompt suite)

The pipeline is **rule-trained** from the 55-prompt evaluation categories (not ML weights). Knowledge lives in `src/training/prompt_knowledge.py` and is applied before/during all four stages.

## What was improved

| Category | Behavior |
|----------|----------|
| **Normal products** | Domain templates (CRM, LMS, hospital, food delivery, …) infer entities and roles |
| **Vague** | Clarification questions, documented assumptions, calibrated low confidence |
| **Contradictions** | Regex conflict detection, resolution hints, pipeline blocks invalid output |
| **Cross-layer** | `room_number`, `phoneNumber`, `sku`, etc. propagated to DB/API/UI |
| **Hallucination traps** | Minimal profiles cap tables (login-only, notes, calculator, …) |
| **Repair** | Auto-add missing roles/tables; align `clientId` → `customerId` |
| **Determinism** | Same keyword pipeline → same output |
| **Ambiguity** | Brand notes (Uber, Amazon) + targeted questions |
| **Mid-changes** | Parses `[Then: …]` incremental requirements |
| **Stress / Judge killers** | Explicit entity lists, extra roles, scaled workflows |

## Run evaluation

```bash
cd tests
python run_55_evaluation.py
```

The evaluator uses the **real pipeline** via `tests/pipeline_bridge.py` (not simulated scores).

## Extend training

Add domain triggers/entities in `PromptKnowledge.DOMAIN_TRIGGERS` / `DOMAIN_ENTITIES`, or new contradiction rules in `CONTRADICTION_RULES`.
