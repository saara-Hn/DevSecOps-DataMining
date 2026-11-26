
import json
from pathlib import Path

from agents.quality_agent import QualityAgent


def main():
    project_root = Path(__file__).resolve().parent

    agent = QualityAgent()

    result = agent.analyze_repository(project_root)

    print("\n===== LIZARD QUALITY AGENT =====")
    print(json.dumps(result, indent=2, ensure_ascii=False))

    assert result["agent"] == "quality"
    assert result["analysis_tool"] == "Lizard"
    assert result["kc1_model"]["used"] is False

    assert result["summary"]["files_analyzed"] > 0

    print("\nSUCCESS: Lizard Quality Agent fonctionne !")


if __name__ == "__main__":
    main()
