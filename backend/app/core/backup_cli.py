"""
Backup Management CLI
=====================
Command-line utility for creating, listing, and pruning cloud backups
(suitable for cron jobs or scheduled Docker tasks).

Usage:
    python -m app.core.backup_cli create [--no-storage]
    python -m app.core.backup_cli list
    python -m app.core.backup_cli prune [--keep 7]
"""

import argparse
import json

from app.services import backup as backup_service


def main() -> None:
    parser = argparse.ArgumentParser(description="Personalized Cloud Backup Tool")
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser("create", help="Create a new backup archive")
    create_parser.add_argument(
        "--no-storage",
        action="store_true",
        help="Backup database metadata only (skip uploaded file objects)",
    )

    subparsers.add_parser("list", help="List available backup archives")

    prune_parser = subparsers.add_parser("prune", help="Prune older backup archives")
    prune_parser.add_argument("--keep", type=int, default=None, help="Number of newest backups to keep")

    args = parser.parse_args()

    if args.command == "create":
        result = backup_service.create_backup(include_storage=not args.no_storage)
        print(json.dumps(result, indent=2))
    elif args.command == "list":
        print(json.dumps(backup_service.list_backups(), indent=2))
    elif args.command == "prune":
        removed = backup_service.prune_old_backups(keep=args.keep)
        print(json.dumps({"removed": removed}, indent=2))


if __name__ == "__main__":
    main()
