"""
Run Comprehensive 55-Prompt Evaluation

Executes the full evaluation suite and generates detailed statistics.
"""

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.prompts_55_dataset import PromptDataset, Category
from tests.comprehensive_evaluator_55 import ComprehensiveEvaluator


def main():
    """Main entry point"""

    print("\n" + "="*80)
    print("55-PROMPT COMPREHENSIVE EVALUATION SYSTEM")
    print("="*80 + "\n")

    # Print dataset summary
    print("DATASET SUMMARY:")
    print(f"  Total prompts: 55")
    print(f"  Categories: 11\n")

    for category in Category:
        prompts = PromptDataset.get_prompts_by_category(category)
        print(f"  • {category.value}: {len(prompts)} prompts")

    print("\n" + "="*80 + "\n")

    # Run evaluation
    print("Starting evaluation...\n")
    evaluator = ComprehensiveEvaluator()
    stats = evaluator.run_full_evaluation(verbose=True)

    # Export results
    print("\nExporting results...")
    ComprehensiveEvaluator.export_results(stats, "comprehensive_evaluation_results.json")
    print("[OK] Results exported to: comprehensive_evaluation_results.json")

    # Export dataset
    PromptDataset.export_to_json("55_prompts_dataset.json")
    print("[OK] Dataset exported to: 55_prompts_dataset.json")

    # Print summary statistics
    print("\n" + "="*80)
    print("QUICK SUMMARY")
    print("="*80)
    print(f"\nOverall Success Rate: {stats.overall_success_rate*100:.1f}%")
    print(f"Total Prompts Tested: {stats.total_prompts}")
    print(f"Successful: {stats.total_successful}")
    print(f"Failed: {stats.total_failed}")
    print(f"\nAverage Metrics:")
    print(f"  Latency: {stats.average_latency_ms:.2f}ms")
    print(f"  Tables Generated: {stats.average_tables_per_prompt:.1f}")
    print(f"  Endpoints Generated: {stats.average_endpoints_per_prompt:.1f}")
    print(f"  Confidence Score: {stats.average_confidence:.2f}")

    print("\nTop 3 Performing Categories:")
    for cat in stats.top_performing_categories:
        if cat in stats.categories:
            stat = stats.categories[cat]
            print(f"  {cat}: {stat.success_rate*100:.1f}%")

    print("\nBottom 3 Performing Categories:")
    for cat in stats.bottom_performing_categories:
        if cat in stats.categories:
            stat = stats.categories[cat]
            print(f"  {cat}: {stat.success_rate*100:.1f}%")

    print("\n" + "="*80 + "\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
