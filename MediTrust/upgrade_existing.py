"""Install this release into a separate existing project, preserving its data.

Run this file from a newly extracted update directory with the existing
project's Python interpreter. It does not run Django or change passwords.
"""
import argparse
import ast
from datetime import datetime, timezone
from pathlib import Path
import shutil
import sqlite3


APPS = ['accounts.apps.AccountsConfig', 'medicines.apps.MedicinesConfig',
        'tracking.apps.TrackingConfig']
OLD_FILES = [
    'admin.py', 'apps.py', 'forms.py', 'tests.py', 'urls.py', 'views.py',
    'migrations/__init__.py', 'migrations/0001_initial.py',
    'migrations/0002_alter_user_managers_batch_integrity_signature_and_more.py',
    'migrations/0003_seal_existing_records.py',
    'management/__init__.py', 'management/commands/__init__.py',
    'management/commands/seed_demo.py',
]
SKIP_PARTS = {'.venv', '.idea', '__pycache__', 'staticfiles', '.git'}
SKIP_NAMES = {'db.sqlite3', 'db.sqlite3-wal', 'db.sqlite3-shm', '.meditrust_secret'}


def updated_settings(source):
    tree = ast.parse(source)
    for node in tree.body:
        if not (isinstance(node, ast.Assign) and
                any(isinstance(target, ast.Name) and target.id == 'INSTALLED_APPS' for target in node.targets)):
            continue
        current = ast.literal_eval(node.value)
        if not isinstance(current, (list, tuple)) or not all(isinstance(item, str) for item in current):
            raise ValueError('INSTALLED_APPS must be a literal list of application names.')
        recognised = {'core', 'core.apps.CoreConfig', 'accounts', 'medicines', 'tracking', *APPS}
        if not any(item in recognised for item in current):
            raise ValueError('This settings file does not contain the MediTrust apps. Nothing was changed.')
        result = []
        inserted = False
        for item in current:
            if item in recognised:
                if not inserted:
                    result.extend(APPS)
                    inserted = True
            else:
                result.append(item)
        replacement = 'INSTALLED_APPS = [\n' + ''.join(f'    {item!r},\n' for item in result) + ']\n'
        lines = source.splitlines(keepends=True)
        patched = ''.join(lines[:node.lineno - 1]) + replacement + ''.join(lines[node.end_lineno:])
        has_static_root = any(
            isinstance(item, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == 'STATIC_ROOT' for target in item.targets
            ) for item in tree.body
        )
        if not has_static_root:
            patched += "\n# Collected assets for the hosted site's /static/ mapping.\nSTATIC_ROOT = BASE_DIR / 'staticfiles'\n"
        return patched
    raise ValueError('No INSTALLED_APPS assignment was found. Nothing was changed.')


def install(target):
    source = Path(__file__).resolve().parent
    target = target.resolve()
    if source == target or source in target.parents or target in source.parents:
        raise ValueError('Extract the update into a separate sibling folder before running this installer.')
    settings = target / 'config/settings.py'
    database = target / 'db.sqlite3'
    if not (target / 'manage.py').is_file() or not settings.is_file() or not database.is_file():
        raise ValueError('The target must be the existing MediTrust folder containing manage.py and db.sqlite3.')
    patched_settings = updated_settings(settings.read_text(encoding='utf-8'))
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    backup = target.parent / f'meditrust-backup-{stamp}'
    backup.mkdir(mode=0o700)
    backup_source = backup / 'project'
    shutil.copytree(target, backup_source,
                    ignore=shutil.ignore_patterns(*SKIP_PARTS, 'db.sqlite3', 'db.sqlite3-wal', 'db.sqlite3-shm'))
    # SQLite's backup API gives a consistent copy, including committed WAL data.
    with sqlite3.connect(database) as original, sqlite3.connect(backup_source / 'db.sqlite3') as saved:
        original.backup(saved)
    key_backup = backup_source / '.meditrust_secret'
    if key_backup.exists():
        key_backup.chmod(0o600)
    print(f'Backup saved: {backup}')
    for path in source.rglob('*'):
        relative = path.relative_to(source)
        if not path.is_file() or set(relative.parts) & SKIP_PARTS or path.name in SKIP_NAMES or path.suffix == '.pyc':
            continue
        if relative.as_posix() == 'config/settings.py':
            continue
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, destination)
    settings.write_text(patched_settings, encoding='utf-8')
    for relative in OLD_FILES:
        (target / 'core' / relative).unlink(missing_ok=True)
    for directory in sorted((target / 'core').rglob('*'), key=lambda p: len(p.parts), reverse=True):
        if directory.is_dir() and directory.name == '__pycache__':
            shutil.rmtree(directory)
        elif directory.is_dir() and not any(directory.iterdir()):
            directory.rmdir()
    print('Installed accounts, medicines and tracking. Existing database, signing key, passwords and hosting settings were kept.')
    print('In the target folder, run:')
    for command in ['migrate', 'collectstatic --noinput', 'check', 'project_structure']:
        print(f'  python manage.py {command}')
    print('Then reload the web app on the PythonAnywhere Web tab.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('existing_project', type=Path)
    arguments = parser.parse_args()
    try:
        install(arguments.existing_project)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f'Upgrade stopped: {exc}\n')
