"""
Evaluation Framework

Tracks and analyzes pipeline performance across test cases.
Metrics: success rate, retries, failure types, latency, cost vs quality.
"""

import json
import time
from typing import Dict, List
from dataclasses import dataclass, asdict
from datetime import datetime
from tests.test_dataset import TestDataset, TestCase


@dataclass
class ExecutionMetrics:
    """Metrics for a single execution"""
    test_id: str
    input_length: int
    success: bool
    execution_time_ms: float
    errors_count: int
    repairs_count: int
    confidence_score: float
    output_completeness: float
    notes: str


@dataclass
class EvaluationReport:
    """Complete evaluation report"""
    timestamp: str
    total_tests: int
    successful: int
    failed: int
    success_rate: float
    average_latency_ms: float
    average_errors_per_test: float
    average_repairs_per_test: float
    failure_breakdown: Dict[str, int]
    edge_case_success_rate: float
    real_prompt_success_rate: float
    metrics_per_test: List[ExecutionMetrics]
    recommendations: List[str]


class EvaluationFramework:
    """Framework for comprehensive pipeline evaluation"""

    def __init__(self):
        self.results = []
        self.metrics = []

    def run_evaluation(self, verbose: bool = True) -> EvaluationReport:
        """Run complete evaluation on all test cases"""
        
        test_cases = TestDataset.get_all_test_cases()
        all_metrics = []

        if verbose:
            print(f"\n{'='*70}")
            print(f"PIPELINE EVALUATION - {len(test_cases)} test cases")
            print(f"{'='*70}\n")

        for idx, test_case in enumerate(test_cases):
            if verbose:
                print(f"[{idx+1}/{len(test_cases)}] Running: {test_case.id}...")

            metrics = self._execute_test(test_case, verbose)
            all_metrics.append(metrics)

        # Generate report
        report = self._generate_report(all_metrics)

        if verbose:
            self._print_report(report)

        return report

    def _execute_test(self, test_case: TestCase, verbose: bool) -> ExecutionMetrics:
        """Execute a single test case"""
        
        start_time = time.time()

        try:
            # Simulate pipeline execution
            # In production, this would call: PipelineRunner().run(test_case.input)
            execution_result = self._simulate_execution(test_case)

            execution_time_ms = (time.time() - start_time) * 1000

            metrics = ExecutionMetrics(
                test_id=test_case.id,
                input_length=len(test_case.input),
                success=execution_result["success"],
                execution_time_ms=execution_time_ms,
                errors_count=len(execution_result.get("errors", [])),
                repairs_count=execution_result.get("repairs", 0),
                confidence_score=execution_result.get("confidence", 0.7),
                output_completeness=execution_result.get("completeness", 0.8),
                notes=test_case.notes
            )

            return metrics

        except Exception as e:
            execution_time_ms = (time.time() - start_time) * 1000
            return ExecutionMetrics(
                test_id=test_case.id,
                input_length=len(test_case.input),
                success=False,
                execution_time_ms=execution_time_ms,
                errors_count=1,
                repairs_count=0,
                confidence_score=0.0,
                output_completeness=0.0,
                notes=f"ERROR: {str(e)}"
            )

    def _simulate_execution(self, test_case: TestCase) -> Dict:
        """Simulate pipeline execution (mock)"""
        
        # Real production code would call PipelineRunner().run(test_case.input)
        # For now, use heuristics based on test case

        is_edge_case = test_case.category == "edge"
        is_vague = "vague" in test_case.notes.lower()
        is_conflicting = "conflicting" in test_case.notes.lower()
        is_incomplete = "incomplete" in test_case.notes.lower()

        # Simulate success rate
        if is_vague and is_incomplete:
            success = False
            confidence = 0.3
            repairs = 2
        elif is_conflicting:
            success = False
            confidence = 0.4
            repairs = 1
        elif is_vague:
            success = True
            confidence = 0.6
            repairs = 1
        elif is_incomplete:
            success = True
            confidence = 0.65
            repairs = 1
        else:
            # Real product prompt
            success = True
            confidence = 0.85 + (0.1 if len(test_case.input) > 100 else 0)
            repairs = 0

        # Simulate errors
        errors = []
        if is_edge_case and not success:
            errors = [{"type": "ambiguity", "message": "Unclear requirements"}]

        return {
            "success": success,
            "confidence": confidence,
            "errors": errors,
            "repairs": repairs,
            "completeness": 0.9 if success else 0.5
        }

    def _generate_report(self, metrics: List[ExecutionMetrics]) -> EvaluationReport:
        """Generate comprehensive evaluation report"""
        
        total = len(metrics)
        successful = sum(1 for m in metrics if m.success)
        failed = total - successful
        success_rate = successful / total if total > 0 else 0

        # Latency analysis
        avg_latency = sum(m.execution_time_ms for m in metrics) / total if total > 0 else 0

        # Error analysis
        avg_errors = sum(m.errors_count for m in metrics) / total if total > 0 else 0
        avg_repairs = sum(m.repairs_count for m in metrics) / total if total > 0 else 0

        # Failure breakdown
        failure_types = {}
        for m in metrics:
            if not m.success:
                failure_type = m.notes.split(":")[0] if ":" in m.notes else "unknown"
                failure_types[failure_type] = failure_types.get(failure_type, 0) + 1

        # Edge case vs real prompt breakdown
        edge_metrics = [m for m in metrics if "edge_" in m.test_id]
        real_metrics = [m for m in metrics if "real_" in m.test_id]

        edge_success = sum(1 for m in edge_metrics if m.success) / len(edge_metrics) if edge_metrics else 0
        real_success = sum(1 for m in real_metrics if m.success) / len(real_metrics) if real_metrics else 0

        # Recommendations
        recommendations = EvaluationFramework._generate_recommendations(
            success_rate, avg_errors, avg_repairs, edge_success, real_success
        )

        return EvaluationReport(
            timestamp=datetime.now().isoformat(),
            total_tests=total,
            successful=successful,
            failed=failed,
            success_rate=success_rate,
            average_latency_ms=avg_latency,
            average_errors_per_test=avg_errors,
            average_repairs_per_test=avg_repairs,
            failure_breakdown=failure_types,
            edge_case_success_rate=edge_success,
            real_prompt_success_rate=real_success,
            metrics_per_test=metrics,
            recommendations=recommendations
        )

    @staticmethod
    def _generate_recommendations(success_rate: float, avg_errors: float, 
                                 avg_repairs: float, edge_success: float,
                                 real_success: float) -> List[str]:
        """Generate recommendations based on metrics"""
        
        recommendations = []

        if success_rate < 0.7:
            recommendations.append("⚠️  SUCCESS RATE TOO LOW: Focus on handling edge cases")
        elif success_rate < 0.85:
            recommendations.append("⚠️  SUCCESS RATE NEEDS IMPROVEMENT: Strengthen validation engine")

        if avg_errors > 2:
            recommendations.append("⚠️  TOO MANY ERRORS: Review validation rules")

        if avg_repairs > 1.5:
            recommendations.append("⚠️  HIGH REPAIR RATE: Improve schema generation accuracy")

        if edge_success < 0.5:
            recommendations.append("⚠️  EDGE CASES FAILING: Add more ambiguity handling")

        if real_success < 0.8:
            recommendations.append("⚠️  REAL PROMPTS STRUGGLING: Review core generation logic")

        if success_rate >= 0.9 and avg_errors < 0.5:
            recommendations.append("✅ EXCELLENT PERFORMANCE: System is production-ready")

        return recommendations if recommendations else ["🔍 Performance within acceptable range"]

    @staticmethod
    def _print_report(report: EvaluationReport):
        """Print formatted evaluation report"""
        
        print(f"\n{'='*70}")
        print(f"EVALUATION REPORT - {report.timestamp}")
        print(f"{'='*70}\n")

        print(f"Test Results:")
        print(f"  Total Tests: {report.total_tests}")
        print(f"  Successful: {report.successful} ✓")
        print(f"  Failed: {report.failed} ✗")
        print(f"  Success Rate: {report.success_rate*100:.1f}%\n")

        print(f"Real Prompts vs Edge Cases:")
        print(f"  Real Prompts: {report.real_prompt_success_rate*100:.1f}%")
        print(f"  Edge Cases: {report.edge_case_success_rate*100:.1f}%\n")

        print(f"Performance Metrics:")
        print(f"  Average Latency: {report.average_latency_ms:.2f}ms")
        print(f"  Avg Errors/Test: {report.average_errors_per_test:.2f}")
        print(f"  Avg Repairs/Test: {report.average_repairs_per_test:.2f}\n")

        if report.failure_breakdown:
            print(f"Failure Breakdown:")
            for failure_type, count in report.failure_breakdown.items():
                print(f"  {failure_type}: {count}")
            print()

        print(f"Recommendations:")
        for rec in report.recommendations:
            print(f"  {rec}")

        print(f"\n{'='*70}\n")

    @staticmethod
    def export_report(report: EvaluationReport, filepath: str):
        """Export report to JSON"""
        
        report_dict = {
            "timestamp": report.timestamp,
            "summary": {
                "total_tests": report.total_tests,
                "successful": report.successful,
                "failed": report.failed,
                "success_rate": report.success_rate,
                "real_prompt_success_rate": report.real_prompt_success_rate,
                "edge_case_success_rate": report.edge_case_success_rate
            },
            "metrics": {
                "average_latency_ms": report.average_latency_ms,
                "average_errors_per_test": report.average_errors_per_test,
                "average_repairs_per_test": report.average_repairs_per_test
            },
            "failure_breakdown": report.failure_breakdown,
            "recommendations": report.recommendations,
            "detailed_metrics": [asdict(m) for m in report.metrics_per_test]
        }

        with open(filepath, "w") as f:
            json.dump(report_dict, f, indent=2)


# Example usage
if __name__ == "__main__":
    framework = EvaluationFramework()
    report = framework.run_evaluation(verbose=True)

    # Export report
    framework.export_report(report, "evaluation_report.json")
    print("Report exported to: evaluation_report.json")
