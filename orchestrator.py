
import argparse
import json
from pathlib import Path

from agents.quality_agent import QualityAgent
from agents.security_agent import SecurityAgent
from agents.decision_agent import DecisionAgent


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent

REPORTS_DIR = PROJECT_ROOT / "reports"

PIPELINE_RESULT_PATH = REPORTS_DIR / "pipeline_result.json"

SECURITY_MODEL_PATH = (
    PROJECT_ROOT / "models" / "security_model"
)


# Supported source-code extensions
SUPPORTED_EXTENSIONS = {
    ".py",
    ".java",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cc",
    ".cs",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".go",
    ".rb",
    ".php",
    ".swift"
}


# Directories that must not be analyzed
IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".idea",
    ".next",
    "coverage"
}


# ============================================================
# 2. DISCOVER SOURCE FILES
# ============================================================

def get_source_files(repository_path):
    """
    Find all supported source-code files in a repository.

    Ignored directories are excluded.
    """

    repository = Path(repository_path).resolve()

    if not repository.exists():
        raise FileNotFoundError(
            f"Repository not found: {repository}"
        )

    if not repository.is_dir():
        raise NotADirectoryError(
            f"Path is not a directory: {repository}"
        )

    source_files = []

    for file_path in repository.rglob("*"):

        if not file_path.is_file():
            continue

        # Use the path relative to the repository.
        relative_path = file_path.relative_to(repository)

        # Ignore files located inside excluded directories.
        if any(
            part in IGNORED_DIRS
            for part in relative_path.parts[:-1]
        ):
            continue

        # Keep only supported source-code files.
        if file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
            source_files.append(file_path)

    return sorted(source_files)


# ============================================================
# 3. SECURITY ANALYSIS WITH AGENT 2
# ============================================================

def analyze_security_repository(
    security_agent,
    repository_path
):
    """
    Agent 2 analyzes source code one file at a time.

    This function adapts Agent 2's existing analyze(source_code)
    method to work with an entire repository.

    Agent 2 itself is not modified.
    """

    repository = Path(repository_path).resolve()

    source_files = get_source_files(repository)

    file_results = []
    errors = []
    empty_files = []

    successful_results = []
    failed_results = []

    print("\n" + "=" * 60)
    print("AGENT 2 - SECURITY ANALYSIS")
    print("=" * 60)

    print(f"Repository: {repository.name}")
    print(f"Source files found: {len(source_files)}")

    # --------------------------------------------------------
    # Analyze each source file separately
    # --------------------------------------------------------

    for index, file_path in enumerate(source_files, start=1):

        relative_path = str(
            file_path.relative_to(repository)
        )

        print(
            f"\n[{index}/{len(source_files)}] "
            f"Analyzing: {relative_path}"
        )

        try:

            # Read source code
            source_code = file_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            # Skip empty files
            if not source_code.strip():

                print("  -> Empty file, skipped.")

                empty_files.append(relative_path)
                continue

            # Call the existing Agent 2 method
            result = security_agent.analyze(source_code)

            # Validate the returned result
            if not isinstance(result, dict):

                raise TypeError(
                    "Agent 2 did not return a dictionary."
                )

            # Add the actual file path without modifying Agent 2
            file_entry = {
                "file": relative_path,
                "result": result
            }

            file_results.append(file_entry)

            # Separate successful and failed analyses
            if result.get("status") == "completed":

                successful_results.append(file_entry)

                print(
                    "  -> Completed | "
                    f"Vulnerable: {result.get('vulnerable')}"
                )

            else:

                failed_results.append(file_entry)

                print(
                    "  -> Analysis failed: "
                    f"{result.get('details', 'Unknown error')}"
                )

        except Exception as error:

            print(f"  -> Error: {error}")

            errors.append({
                "file": relative_path,
                "error": str(error)
            })

    # --------------------------------------------------------
    # Aggregate security results
    # --------------------------------------------------------

    vulnerabilities = []

    probabilities = []

    for item in successful_results:

        result = item["result"]

        if result.get("vulnerable") is True:
            vulnerabilities.append(item)

        probability = result.get(
            "vulnerability_probability"
        )

        if (
            isinstance(probability, (int, float))
            and not isinstance(probability, bool)
        ):
            probabilities.append(float(probability))

    # --------------------------------------------------------
    # Determine security analysis status
    # --------------------------------------------------------

    files_analyzed = len(successful_results)

    files_with_errors = (
        len(errors) + len(failed_results)
    )

    if files_analyzed == 0:

        security_status = "failed"

    elif files_with_errors > 0:

        security_status = "partial"

    else:

        security_status = "completed"

    # Do not claim that the repository is safe if the
    # analysis was incomplete.
    if security_status == "completed":

        repository_vulnerable = any(
            item["result"].get("vulnerable") is True
            for item in successful_results
        )

    else:

        repository_vulnerable = None

    max_probability = (
        max(probabilities)
        if probabilities
        else None
    )

    # --------------------------------------------------------
    # Build the final Agent 2 repository result
    # --------------------------------------------------------

    security_repository_result = {

        "agent": "security",

        "status": security_status,

        "repository": repository.name,

        "vulnerable": repository_vulnerable,

        "max_file_probability": (
            round(max_probability, 4)
            if max_probability is not None
            else None
        ),

        "metrics": {

            "files_found": len(source_files),

            "files_analyzed": files_analyzed,

            "empty_files_skipped": len(empty_files),

            "files_with_errors": files_with_errors,

            "vulnerabilities_found": len(vulnerabilities)

        },

        "findings": vulnerabilities,

        "file_results": file_results,

        "empty_files": empty_files,

        "errors": errors,

        "failed_results": failed_results,

        "note": (
            "Agent 2 analyzes each source file independently "
            "using its existing CodeBERT model. "
            "max_file_probability is the maximum probability "
            "among successfully analyzed files; it is not a "
            "calibrated repository-level probability."
        )
    }

    print("\n" + "-" * 60)
    print("AGENT 2 SUMMARY")
    print("-" * 60)

    print(f"Status: {security_status}")
    print(f"Files found: {len(source_files)}")
    print(f"Files analyzed: {files_analyzed}")
    print(f"Vulnerabilities found: {len(vulnerabilities)}")
    print(f"Files with errors: {files_with_errors}")

    return security_repository_result


# ============================================================
# 4. RUN AGENT 1 AND AGENT 2
# ============================================================

def run_pipeline(repository_path):
    """
    Execute the Quality and Security agents on the same repository.

    Agent 1:
        Analyzes the complete repository with Lizard.

    Agent 2:
        Analyzes each source file with CodeBERT.

    Returns a combined pipeline result.
    """

    repository = Path(repository_path).resolve()

    if not repository.exists() or not repository.is_dir():

        raise ValueError(
            f"Invalid repository path: {repository}"
        )

    print("\n" + "=" * 60)
    print("DEVSECOPS - AUTOMATED ANALYSIS PIPELINE")
    print("=" * 60)

    print(f"Repository: {repository}")

    # --------------------------------------------------------
    # Initialize agents
    # --------------------------------------------------------

    print("\nInitializing Agent 1...")

    quality_agent = QualityAgent()

    print("Agent 1 initialized.")

    print("\nInitializing Agent 2...")

    security_agent = SecurityAgent(
        model_path=str(SECURITY_MODEL_PATH)
    )

    print("Agent 2 initialization attempted.")
    print("\nInitializing Agent 3...")

    decision_agent = DecisionAgent()

    print("Agent 3 initialized.")
    # --------------------------------------------------------
    # Agent 1 - Quality Analysis
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("AGENT 1 - QUALITY ANALYSIS")
    print("=" * 60)

    try:

        quality_result = quality_agent.analyze_repository(
            str(repository)
        )

        quality_status = quality_result.get(
            "status",
            "failed"
        )

        print(f"\nAgent 1 status: {quality_status}")

    except Exception as error:

        print(f"\nAgent 1 error: {error}")

        quality_result = {
            "agent": "quality",
            "status": "failed",
            "repository": repository.name,
            "error": str(error)
        }

    # --------------------------------------------------------
    # Agent 2 - Security Analysis
    # --------------------------------------------------------

    try:

        security_result = analyze_security_repository(
            security_agent,
            repository
        )

    except Exception as error:

        print(f"\nAgent 2 error: {error}")

        security_result = {
            "agent": "security",
            "status": "failed",
            "repository": repository.name,
            "vulnerable": None,
            "max_file_probability": None,
            "metrics": {
                "files_found": 0,
                "files_analyzed": 0,
                "empty_files_skipped": 0,
                "files_with_errors": 0,
                "vulnerabilities_found": 0
            },
            "findings": [],
            "errors": [
                {"error": str(error)}
            ]
        }
            # --------------------------------------------------------
    # Agent 3 - Decision Analysis
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("AGENT 3 - DECISION ANALYSIS")
    print("=" * 60)

    try:

        decision_result = decision_agent.analyze(
            quality_result,
            security_result
        )

    except Exception as error:

        print(f"\nAgent 3 error: {error}")

        decision_result = {
            "agent": "decision",
            "status": "not_ready",
            "decision": "NOT_READY",
            "reason": str(error)
        }

    print(f"Agent 3 decision: {decision_result['decision']}")
    print(f"Agent 3 status: {decision_result['status']}")

    # --------------------------------------------------------
    # Determine overall pipeline status
    # --------------------------------------------------------

    quality_status = quality_result.get("status", "failed")

    security_status = security_result.get("status", "failed")

    if (
        quality_status == "completed"
        and security_status == "completed"
    ):

        pipeline_status = "completed"

    elif (
        quality_status == "failed"
        and security_status == "failed"
    ):

        pipeline_status = "failed"

    else:

        pipeline_status = "partial"

    # --------------------------------------------------------
    # Build combined result
    # --------------------------------------------------------

    pipeline_result = {

        "project": "DevSecOps Automated Vulnerability Audit",

        "repository": repository.name,

        "repository_path": str(repository),

        "status": pipeline_status,

      "agents": {

    "quality": quality_result,

    "security": security_result,

    "decision": decision_result

},
"note": (
    "This result combines Agent 1 quality analysis, "
    "Agent 2 security analysis, and Agent 3 decision-making. "
    "Decision may be NOT_READY when required probabilities "
    "are unavailable."
)
    }

    # --------------------------------------------------------
    # Save JSON report
    # --------------------------------------------------------

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    PIPELINE_RESULT_PATH.write_text(

        json.dumps(
            pipeline_result,
            indent=4,
            ensure_ascii=False
        ),

        encoding="utf-8"
    )

    print("\n" + "=" * 60)
    print("PIPELINE SUMMARY")
    print("=" * 60)

    print(f"Repository: {repository.name}")
    print(f"Quality status: {quality_status}")
    print(f"Security status: {security_status}")
    print(f"Pipeline status: {pipeline_status}")

    print("\nResults saved to:")

    print(PIPELINE_RESULT_PATH)

    print("\n" + "=" * 60)

    return pipeline_result


# ============================================================
# 5. MAIN
# ============================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description=(
            "Run DevSecOps Quality and Security analysis "
            "on a source-code repository."
        )
    )

    parser.add_argument(
        "repository_path",
        help="Path to the repository to analyze."
    )

    args = parser.parse_args()

    try:

        results = run_pipeline(args.repository_path)

        print("\nFINAL JSON RESULT:\n")

        print(
            json.dumps(
                results,
                indent=4,
                ensure_ascii=False
            )
        )

    except Exception as error:

        print("\nPIPELINE ERROR:")
        print(error)
