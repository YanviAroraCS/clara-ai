"""
Clara AI - Storage Module
Handles JSON file storage, versioning, and retrieval
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime


class StorageManager:
    """Manages local JSON storage for account memos and agent specs"""
    
    def __init__(self, base_path: str = "data/outputs"):
        self.base_path = Path(base_path)
        self._ensure_directories()
    
    def _ensure_directories(self):
        """Create output directory structure"""
        (self.base_path / "accounts").mkdir(parents=True, exist_ok=True)
        (self.base_path / "changelogs").mkdir(parents=True, exist_ok=True)
    
    def _get_account_path(self, account_id: str, version: str) -> Path:
        """Get path for account directory"""
        return self.base_path / "accounts" / account_id / version
    
    def save_account_memo(self, account_memo: Dict, account_id: str, version: str = "v1"):
        """Save account memo JSON"""
        account_path = self._get_account_path(account_id, version)
        account_path.mkdir(parents=True, exist_ok=True)
        
        filepath = account_path / "account_memo.json"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(account_memo, f, indent=2, ensure_ascii=False)
        
        return str(filepath)
    
    def save_agent_spec(self, agent_spec: Dict, account_id: str, version: str = "v1"):
        """Save Retell agent spec JSON"""
        account_path = self._get_account_path(account_id, version)
        account_path.mkdir(parents=True, exist_ok=True)
        
        filepath = account_path / "retell_agent_spec.json"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(agent_spec, f, indent=2, ensure_ascii=False)
        
        return str(filepath)
    
    def save_changelog(self, changelog: Dict, account_id: str):
        """Save version changelog"""
        changelog_path = self.base_path / "changelogs"
        changelog_path.mkdir(parents=True, exist_ok=True)
        
        filepath = changelog_path / f"{account_id}_changelog.json"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(changelog, f, indent=2, ensure_ascii=False)
        
        # Also create markdown version for readability
        md_filepath = changelog_path / f"{account_id}_changelog.md"
        self._write_changelog_markdown(changelog, md_filepath)
        
        return str(filepath), str(md_filepath)
    
    def _write_changelog_markdown(self, changelog: Dict, filepath: Path):
        """Write changelog in markdown format"""
        account_id = changelog.get('account_id', 'unknown')
        version_from = changelog.get('version_from', 'v1')
        version_to = changelog.get('version_to', 'v2')
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"# Changelog: {account_id}\n\n")
            f.write(f"**Version:** {version_from} → {version_to}\n\n")
            f.write(f"**Generated:** {changelog.get('generated_at', datetime.now().isoformat())}\n\n")
            
            # Changes
            f.write("## Changes\n\n")
            for change in changelog.get('changes', []):
                field = change.get('field', '')
                old_val = change.get('old_value', 'N/A')
                new_val = change.get('new_value', 'N/A')
                reason = change.get('reason', '')
                f.write(f"### {field}\n")
                f.write(f"- **Old:** {old_val}\n")
                f.write(f"- **New:** {new_val}\n")
                if reason:
                    f.write(f"- **Reason:** {reason}\n")
                f.write("\n")
            
            # New questions
            new_qs = changelog.get('new_questions', [])
            if new_qs:
                f.write("## New Questions/Issues Raised\n\n")
                for q in new_qs:
                    f.write(f"- {q}\n")
                f.write("\n")
            
            # Resolved questions
            resolved_qs = changelog.get('resolved_questions', [])
            if resolved_qs:
                f.write("## Resolved Questions\n\n")
                for q in resolved_qs:
                    f.write(f"- ✓ {q}\n")
                f.write("\n")
    
    def load_account_memo(self, account_id: str, version: str = "v1") -> Optional[Dict]:
        """Load account memo JSON"""
        filepath = self._get_account_path(account_id, version) / "account_memo.json"
        if not filepath.exists():
            return None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def load_agent_spec(self, account_id: str, version: str = "v1") -> Optional[Dict]:
        """Load agent spec JSON"""
        filepath = self._get_account_path(account_id, version) / "retell_agent_spec.json"
        if not filepath.exists():
            return None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def list_accounts(self) -> list:
        """List all account IDs in storage"""
        accounts_path = self.base_path / "accounts"
        if not accounts_path.exists():
            return []
        
        return [d.name for d in accounts_path.iterdir() if d.is_dir()]
    
    def get_account_versions(self, account_id: str) -> list:
        """Get available versions for an account"""
        account_path = self.base_path / "accounts" / account_id
        if not account_path.exists():
            return []
        
        return [d.name for d in account_path.iterdir() if d.is_dir()]
