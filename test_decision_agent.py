from agents.decision_agent import DecisionAgent


def main():

    agent = DecisionAgent()

    test_cases = [
        {
            "name": "PASS",
            "quality": {
                "status": "completed",
                "defect_probability": 0.10
            },
            "security": {
                "status": "completed",
                "vulnerability_probability": 0.20
            }
        },
        {
            "name": "BLOCK",
            "quality": {
                "status": "completed",
                "defect_probability": 0.40
            },
            "security": {
                "status": "completed",
                "vulnerability_probability": 0.20
            }
        },
        {
            "name": "NOT_READY",
            "quality": {
                "status": "completed"
            },
            "security": {
                "status": "completed",
                "vulnerability_probability": 0.20
            }
        }
    ]

    for case in test_cases:

        result = agent.analyze(
            case["quality"],
            case["security"]
        )

        print(f"\nTest: {case['name']}")
        print("Expected:", case["name"])
        print("Actual:", result["decision"])
        print("Result:", result)


if __name__ == "__main__":
    main()