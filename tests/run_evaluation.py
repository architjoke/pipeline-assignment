"""
Test Runner

Executes the evaluation framework and generates comprehensive results.
"""

import json
import sys
from tests.test_dataset import TestDataset
from tests.evaluation_framework import EvaluationFramework


def main():
    """Run complete evaluation"""
    
    print("\n" + "="*80)
    print("MULTI-STAGE PIPELINE SYSTEM - COMPREHENSIVE EVALUATION")
    print("="*80 + "\n")

    # Initialize evaluation framework
    framework = EvaluationFramework()

    # Run evaluation
    print("Executing evaluation on 20 test cases (10 real + 10 edge cases)...\n")
    report = framework.run_evaluation(verbose=True)

    # Export results
    print("\nExporting results...")
    framework.export_report(report, "evaluation_report.json")
    print("✓ Report saved to: evaluation_report.json\n")

    # Export test dataset
    TestDataset.export_to_json("test_dataset.json")
    print("✓ Test dataset exported to: test_dataset.json\n")

    # Print summary
    print("="*80)
    print("EVALUATION SUMMARY")
    print("="*80)
    print(f"\nSuccess Rate: {report.success_rate*100:.1f}%")
    print(f"Real Prompts: {report.real_prompt_success_rate*100:.1f}%")
    print(f"Edge Cases: {report.edge_case_success_rate*100:.1f}%")
    print(f"Average Latency: {report.average_latency_ms:.2f}ms")
    print(f"\nTotal Tests: {report.total_tests}")
    print(f"Passed: {report.successful}")
    print(f"Failed: {report.failed}")
    print("\n" + "="*80 + "\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
