"""Execute o Coach sobre um estado JSON ou uma imagem local."""
import argparse
import json
from pathlib import Path
import sys

from coach_snapshot import recommend_snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    snapshot = commands.add_parser("snapshot", help="gera uma dica 1x1 para um estado JSON")
    snapshot.add_argument("file", type=Path)
    merge = commands.add_parser("merge", help="analisa uma imagem local de Merge Tactics")
    merge.add_argument("image", type=Path)
    merge.add_argument("--referencias", type=Path, required=True,
                       help="arquivo NPZ local com referências autorizadas")
    args = parser.parse_args()
    try:
        if args.command == "snapshot":
            result = recommend_snapshot(json.loads(args.file.read_text(encoding="utf-8-sig")))
        else:
            from merge_tactics_coach import MergeAdvisor

            state = MergeAdvisor(args.referencias).read(args.image.read_bytes())
            if state is None:
                result = {"fase": "sem leitura", "ofertas": [], "elixir": None, "escolha": None}
            else:
                phase, offers, budget, choice = state
                result = {
                    "fase": phase,
                    "ofertas": [{"tropa": name, "custo": cost, "fusao": merge}
                                for name, cost, merge in offers],
                    "elixir": budget,
                    "escolha": choice[0] if choice else None,
                }
    except (OSError, ValueError, ImportError) as error:
        parser.error(str(error))
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
