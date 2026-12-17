"""Export the FastAPI-generated OpenAPI schema for review/contract tooling."""
import json
import sys
from pathlib import Path

# Make the repository root importable when this script is run by file path.
repo_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo_root))

from services.api.app.main import app

output = Path(__file__).resolve().parents[1] / "packages" / "contracts" / "openapi.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Wrote {output.relative_to(output.parents[1])}")
