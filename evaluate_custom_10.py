import json
import time
import os
import sys

# Ensure src is on path
_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from stages.refinement_layer import PipelineOrchestrator

prompts = {
    "Vague": "Make an app for people.",
    "Conflicting": "Build a system where users are anonymous but also have verified profiles.",
    "Incomplete": "Create a dashboard.",
    "Overloaded": "Build a marketplace with buyers, sellers, affiliates, delivery partners, ratings, payments, refunds, loyalty points, and AI recommendations.",
    "Ambiguous Role": "Admins can delete posts but also cannot delete posts.",
    "Underspecified Auth": "Make a login system.",
    "Invalid JSON Stress": "Generate a schema with emojis in field names 🐱.",
    "Business Logic Trap": "Free users can upload unlimited files, premium users are limited to 10 files.",
    "Cross-Layer Consistency": "Add a profile picture upload but don’t store images in the database.",
    "Runtime Awareness": "Build a chat app with real-time messaging but no backend."
}

results = {}
overall_stats = {
    "total": len(prompts),
    "success": 0,
    "conflicts_detected": 0,
    "clarifications_requested": 0,
    "repairs_applied": 0,
    "avg_time_ms": 0.0
}

print("Running 10-prompt evaluation against the original pipeline...")

total_time = 0

for category, prompt in prompts.items():
    print(f"Testing [{category}]...")
    start = time.time()
    try:
        res = PipelineOrchestrator.generate(prompt)
    except Exception as e:
        res = {"success": False, "error": str(e)}
    
    elapsed_ms = (time.time() - start) * 1000
    total_time += elapsed_ms
    
    success = res.get("success", False)
    if success:
        overall_stats["success"] += 1
        
    conflict = res.get("conflict_detected", False)
    if conflict:
        overall_stats["conflicts_detected"] += 1
        
    clarification = res.get("clarification_required", False)
    if clarification:
        overall_stats["clarifications_requested"] += 1
        
    repairs = len(res.get("repairs", []))
    overall_stats["repairs_applied"] += repairs
    
    results[category] = {
        "success": success,
        "conflict_detected": conflict,
        "clarification_required": clarification,
        "repairs": repairs,
        "time_ms": elapsed_ms,
        "errors": len(res.get("errors", [])),
        "notes": res.get("blocked_reason") or res.get("error") or ("Success" if success else "Failed")
    }

overall_stats["avg_time_ms"] = total_time / len(prompts)

out_file = "custom_10_eval_results.json"
with open(out_file, "w") as f:
    json.dump({"stats": overall_stats, "results": results}, f, indent=2)

print(f"Evaluation complete. Results saved to {out_file}")
