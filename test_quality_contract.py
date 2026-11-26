
import json
from pathlib import Path

from jsonschema import validate, ValidationError


PROJECT_ROOT = Path(__file__).resolve().parent

SCHEMA_PATH = (
    PROJECT_ROOT / "contracts" / "quality_result.schema.json"
)

RESULT_PATH = (
    PROJECT_ROOT / "reports" / "quality_result.json"
)


def main():
    with open(SCHEMA_PATH, "r", encoding="utf-8") as file:
        schema = json.load(file)

    with open(RESULT_PATH, "r", encoding="utf-8") as file:
        result = json.load(file)

    try:
        validate(instance=result, schema=schema)

        print("SUCCESS: Quality result respecte le JSON Schema !")
        print("Agent:", result["agent"])
        print("Tool:", result["analysis_tool"])
        print("Status:", result["status"])
        print("Files analyzed:",
              result["quality_metrics"]["files_analyzed"])

    except ValidationError as error:
        print("ERROR: JSON Schema validation failed!")
        print(error.message)
        raise


if __name__ == "__main__":
    main()
