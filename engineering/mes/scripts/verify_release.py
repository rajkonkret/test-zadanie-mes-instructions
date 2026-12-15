#!/usr/bin/env python3
"""Validate local release evidence completeness; does not authenticate evidence."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

DIGEST = re.compile(r'sha256:[a-f0-9]{64}')
LEVELS = {
    1: {'architecture', 'threat_model', 'asvs_mapping', 'code_quality', 'tests', 'database_migrations', 'security_scans', 'performance', 'recovery', 'deployment', 'privacy', 'review', 'supply_chain', 'operations', 'accessibility'},
    2: {'tenant_authorization', 'privileged_mfa', 'staging_dast', 'load_soak', 'signed_provenance', 'independent_review'},
    3: {'independent_pentest', 'fault_recovery', 'sector_assessment', 'independent_assurance'},
}
OPTIONAL = {'accessibility', 'tenant_authorization', 'database_migrations', 'sector_assessment'}
EXCEPTION = {'code_quality', 'accessibility'}


def verify(data, root, level, artifact, now=None):
    now = now or datetime.now(timezone.utc)
    errors = []
    if not DIGEST.fullmatch(artifact) or data.get('artifact') != artifact:
        errors.append('Artifact identity missing or mismatched')
    if data.get('level') != level or data.get('policy_version') != '1.0':
        errors.append('Policy version or level mismatch')
    if not isinstance(data.get('scope'), str) or not data['scope'].strip():
        errors.append('Missing scope')
    gates = data.get('gates', {})
    if not isinstance(gates, dict):
        return errors + ['Gates must be an object']
    required = set().union(*(LEVELS[i] for i in range(1, level + 1)))
    root = root.resolve()
    for name in sorted(required):
        record = gates.get(name)
        if not isinstance(record, dict):
            errors.append(f'{name}: missing evidence'); continue
        status = record.get('status')
        owner, reviewer = record.get('owner'), record.get('reviewer')
        if not all(isinstance(v, str) and v.strip() for v in (owner, reviewer)):
            errors.append(f'{name}: missing owner or reviewer')
        elif owner.strip().casefold() == reviewer.strip().casefold():
            errors.append(f'{name}: owner cannot review own evidence')
        if status == 'not_applicable' and name in OPTIONAL:
            if not str(record.get('rationale') or '').strip():
                errors.append(f'{name}: missing N/A rationale')
        elif status == 'exception' and name in EXCEPTION and level < 3:
            for field in ('rationale', 'compensating_controls', 'remediation'):
                if not str(record.get(field) or '').strip():
                    errors.append(f'{name}: missing {field}')
            try:
                expires = datetime.fromisoformat(record['expires'])
                if expires.tzinfo is None or expires <= now:
                    raise ValueError('expired or missing timezone')
            except (KeyError, ValueError, TypeError):
                errors.append(f'{name}: invalid or expired exception')
        elif status != 'pass':
            errors.append(f'{name}: nonpassing or prohibited status {status!r}')
        files = record.get('evidence')
        if not isinstance(files, list) or not files:
            errors.append(f'{name}: evidence files required'); continue
        for item in files:
            try:
                path = Path(item['path'])
                if path.is_absolute():
                    raise ValueError('absolute path')
                path = (root / path).resolve(strict=True)
                if not path.is_relative_to(root) or not path.is_file():
                    raise ValueError('invalid path')
                with path.open('rb') as f:
                    digest = 'sha256:' + hashlib.file_digest(f, 'sha256').hexdigest()
                if digest != item['sha256']:
                    raise ValueError('digest mismatch')
            except (OSError, RuntimeError, TypeError, KeyError, ValueError) as exc:
                errors.append(f'{name}: invalid evidence: {exc}')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path)
    parser.add_argument('--evidence-root', type=Path, required=True)
    parser.add_argument('--expected-level', type=int, choices=LEVELS, required=True)
    parser.add_argument('--expected-artifact', required=True)
    args = parser.parse_args()
    try:
        data = json.loads(args.release.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            raise ValueError('release must be an object')
        errors = verify(data, args.evidence_root, args.expected_level, args.expected_artifact)
    except (OSError, ValueError, TypeError) as exc:
        errors = [str(exc)]
    if errors:
        print('BLOCKED: evidence policy not satisfied')
        for error in errors:
            print('-', error)
        return 1
    print('Evidence structure and local hashes validated. NOT production approval.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
