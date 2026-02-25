"""Run validators against fine-tuned GGUF models.

Usage:
    python validate_models.py --role tool_calling
    python validate_models.py --role reasoning
    python validate_models.py --role coding
    python validate_models.py --role all
"""
import argparse
import gc
import json
import sys
import time

MODEL_CONFIGS = {
    "tool_calling": {
        "gguf": "./finetuned_models/tool_calling/model.gguf",
        "chat_format": "chatml",
        "validator_class": "TrainingValidator",
        "n_gpu_layers": -1,
        "n_batch": 512,
    },
    "reasoning": {
        "gguf": "./finetuned_models/reasoning/model.gguf",
        "chat_format": "phi3",
        "validator_class": "ReasoningValidator",
        # Phi-4-mini needs smaller n_batch to fit Vulkan single-allocation limit
        "n_gpu_layers": 20,
        "n_batch": 16,
    },
    "coding": {
        "gguf": "./finetuned_models/coding/model.gguf",
        "chat_format": "chatml",
        "validator_class": "CodingValidator",
        "n_gpu_layers": -1,
        "n_batch": 512,
    },
}


def validate_role(role: str) -> dict:
    """Load a GGUF model and run its validator. Returns report dict."""
    from sovereign_titan.finetuning.validator import (
        GGUFModel,
        TrainingValidator,
        ReasoningValidator,
        CodingValidator,
    )

    cfg = MODEL_CONFIGS[role]
    validator_map = {
        "TrainingValidator": TrainingValidator,
        "ReasoningValidator": ReasoningValidator,
        "CodingValidator": CodingValidator,
    }

    print(f"\n{'='*60}")
    print(f"Validating: {role}")
    print(f"  GGUF: {cfg['gguf']}")
    print(f"  Format: {cfg['chat_format']}")
    print(f"{'='*60}")

    start = time.time()

    # Load model
    print("Loading model...")
    model = GGUFModel(
        model_path=cfg["gguf"],
        chat_format=cfg["chat_format"],
        n_gpu_layers=cfg.get("n_gpu_layers", -1),
        n_ctx=2048,
        n_batch=cfg.get("n_batch", 512),
    )

    # Run validator
    print("Running validation (50 tests)...")
    validator_cls = validator_map[cfg["validator_class"]]
    validator = validator_cls(model=model, threshold=0.8)
    report = validator.run_all()

    elapsed = time.time() - start

    # Print results
    print(f"\n--- {role} Results ---")
    print(f"Passed: {report.passed}/{report.total_tests} ({report.accuracy:.1%})")
    print(f"Status: {'APPROVED' if report.approved else 'REJECTED'}")
    print(f"Time: {elapsed:.1f}s")

    if report.category_scores:
        print("\nCategory scores:")
        for cat, score in sorted(report.category_scores.items()):
            print(f"  {cat}: {score:.1%}")

    if report.failures:
        print(f"\nFailures ({len(report.failures)}):")
        for f in report.failures[:10]:
            print(f"  [{f['category']}] \"{f['prompt']}\"")
            print(f"    {f['details']}")
        if len(report.failures) > 10:
            print(f"  ... and {len(report.failures) - 10} more")

    # Cleanup
    model.unload()
    del model, validator
    gc.collect()

    return report.to_dict()


def main():
    parser = argparse.ArgumentParser(description="Validate fine-tuned GGUF models")
    parser.add_argument(
        "--role",
        choices=["tool_calling", "reasoning", "coding", "all"],
        default="all",
        help="Which model to validate",
    )
    args = parser.parse_args()

    roles = ["coding", "tool_calling", "reasoning"] if args.role == "all" else [args.role]
    results = {}

    for role in roles:
        results[role] = validate_role(role)

    # Summary
    print(f"\n{'='*60}")
    print("VALIDATION SUMMARY")
    print(f"{'='*60}")
    for role, report in results.items():
        status = "APPROVED" if report["approved"] else "REJECTED"
        print(f"  {role:15s}: {report['passed']}/{report['total_tests']} "
              f"({report['accuracy']:.1%}) — {status}")

    total_passed = sum(r["passed"] for r in results.values())
    total_tests = sum(r["total_tests"] for r in results.values())
    print(f"\n  Overall: {total_passed}/{total_tests} ({total_passed/total_tests:.1%})")

    # Save report
    report_path = "./finetuned_models/validation_report.json"
    with open(report_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nFull report saved to: {report_path}")

    # Exit code: 0 if all approved, 1 if any rejected
    all_approved = all(r["approved"] for r in results.values())
    sys.exit(0 if all_approved else 1)


if __name__ == "__main__":
    main()
