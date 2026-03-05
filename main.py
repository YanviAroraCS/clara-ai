"""
Clara AI - Main Entry Point
CLI for running demo and onboarding pipelines
"""

import argparse
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.pipelines.demo_to_v1 import DemoToV1Pipeline
from src.pipelines.onboarding_to_v2 import OnboardingToV2Pipeline
from src.storage.storage_manager import StorageManager


def run_demo_pipeline(transcript_path: str, account_id: str = None):
    """Run demo to v1 pipeline"""
    pipeline = DemoToV1Pipeline()
    
    # If directory, batch process
    path = Path(transcript_path)
    if path.is_dir():
        results = pipeline.batch_process(transcript_path)
        print(f"\nProcessed {len(results)} demo transcripts")
        for r in results:
            if r.get('success'):
                print(f"  ✓ {r['account_id']}: {r['account_memo_path']}")
            else:
                print(f"  ✗ {r['account_id']}: {r.get('error', 'Unknown error')}")
    else:
        # Single file
        if not account_id:
            account_id = path.stem
        
        with open(transcript_path, 'r', encoding='utf-8') as f:
            transcript = f.read()
        
        result = pipeline.process(transcript, account_id)
        
        if result['success']:
            print(f"\n✓ Generated v1 for {account_id}")
            print(f"  Account Memo: {result['account_memo_path']}")
            print(f"  Agent Spec: {result['agent_spec_path']}")
            if result.get('questions_or_unknowns'):
                print(f"\n  Open Questions ({len(result['questions_or_unknowns'])}):")
                for q in result['questions_or_unknowns']:
                    print(f"    - {q}")
        else:
            print(f"\n✗ Failed: {result.get('error', 'Unknown error')}")


def run_onboarding_pipeline(transcript_path: str, account_id: str = None):
    """Run onboarding to v2 pipeline"""
    pipeline = OnboardingToV2Pipeline()
    
    # If directory, batch process
    path = Path(transcript_path)
    if path.is_dir():
        results = pipeline.batch_process(transcript_path)
        print(f"\nProcessed {len(results)} onboarding transcripts")
        for r in results:
            if r.get('success'):
                print(f"  ✓ {r['account_id']}: {r['changes_count']} changes")
            else:
                print(f"  ✗ {r['account_id']}: {r.get('error', 'Unknown error')}")
    else:
        # Single file
        if not account_id:
            account_id = path.stem
        
        with open(transcript_path, 'r', encoding='utf-8') as f:
            transcript = f.read()
        
        result = pipeline.process(transcript, account_id)
        
        if result['success']:
            print(f"\n✓ Updated {account_id} to v2")
            print(f"  Account Memo: {result['account_memo_path']}")
            print(f"  Agent Spec: {result['agent_spec_path']}")
            print(f"  Changelog: {result['changelog_md_path']}")
            print(f"\n  Changes: {result['changes_count']}")
            if result.get('resolved_questions'):
                print(f"\n  Resolved Questions ({len(result['resolved_questions'])}):")
                for q in result['resolved_questions']:
                    print(f"    ✓ {q}")
            if result.get('new_questions'):
                print(f"\n  New Questions ({len(result['new_questions'])}):")
                for q in result['new_questions']:
                    print(f"    ? {q}")
        else:
            print(f"\n✗ Failed: {result.get('error', 'Unknown error')}")


def list_accounts():
    """List all accounts and their versions"""
    storage = StorageManager()
    accounts = storage.list_accounts()
    
    if not accounts:
        print("No accounts found in storage.")
        return
    
    print(f"\nFound {len(accounts)} accounts:\n")
    
    for account_id in sorted(accounts):
        versions = storage.get_account_versions(account_id)
        print(f"  {account_id}:")
        for v in sorted(versions):
            memo = storage.load_account_memo(account_id, v)
            if memo:
                company = memo.get('company_name', 'Unknown')
                source = memo.get('source', 'unknown')
                print(f"    [{v}] {company} (from {source})")


def main():
    parser = argparse.ArgumentParser(
        description="Clara AI - Onboarding Automation Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Process demo transcript
  python main.py demo data/demo_calls/acme_fire.txt
  
  # Process all demo transcripts in directory
  python main.py demo data/demo_calls/
  
  # Process onboarding transcript (requires existing v1)
  python main.py onboard data/onboarding_calls/acme_fire.txt
  
  # List all accounts
  python main.py list
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Demo command
    demo_parser = subparsers.add_parser('demo', help='Process demo call to v1')
    demo_parser.add_argument('path', help='Path to transcript file or directory')
    demo_parser.add_argument('--account', '-a', help='Account ID (defaults to filename)')
    
    # Onboard command
    onboard_parser = subparsers.add_parser('onboard', help='Process onboarding call to v2')
    onboard_parser.add_argument('path', help='Path to transcript file or directory')
    onboard_parser.add_argument('--account', '-a', help='Account ID (defaults to filename)')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List all accounts')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    if args.command == 'demo':
        run_demo_pipeline(args.path, args.account)
    elif args.command == 'onboard':
        run_onboarding_pipeline(args.path, args.account)
    elif args.command == 'list':
        list_accounts()


if __name__ == '__main__':
    main()
