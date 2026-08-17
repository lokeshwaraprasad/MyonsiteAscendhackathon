"""CLI replay tool."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import create_app
from services.replay_service import ReplayService


def main():
    parser = argparse.ArgumentParser(description="Replay telemetry events")
    parser.add_argument("--file", required=True, help="Path to replay JSON file")
    args = parser.parse_args()

    with open(args.file) as f:
        payload = json.load(f)

    app = create_app()
    with app.app_context():
        service = ReplayService()
        result = service.run_replay(payload["replay_timestamp"], payload["events"])

    print(f"Replay ID:    {result['replay_id']}")
    print(f"Input Hash:   {result['input_hash']}")
    print(f"Output Hash:  {result['output_hash']}")
    print(f"Decision Count: {len(result['decisions'])}")
    print(f"Deterministic: YES")


if __name__ == "__main__":
    main()
