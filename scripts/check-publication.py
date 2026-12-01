"""Scan publishable working files without echoing any matching value."""
import re
import subprocess
from pathlib import Path

patterns = {
    'OCI identifier': re.compile(r'ocid1\.[a-z0-9]+\.[a-z0-9.]+', re.I),
    'NVIDIA key': re.compile(r'nvapi-[A-Za-z0-9_-]{12,}'),
    'Private key': re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----'),
    'GitHub token': re.compile(r'(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})'),
    'Email address': re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}'),
}
result = subprocess.run(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'],
                        check=True, capture_output=True)
findings = []
for name in set(result.stdout.decode().split('\0')) - {''}:
    path = Path(name)
    if not path.is_file():
        continue
    if path.suffix.lower() in {'.png', '.jpg', '.jpeg', '.gif'}:
        continue  # Images require visual review.
    content = path.read_text(errors='replace')
    for label, pattern in patterns.items():
        if pattern.search(content):
            findings.append(f'{name}: {label}')
    if path.suffix in {'.key', '.pem', '.pfx', '.p12'} or name.startswith('.local/'):
        findings.append(f'{name}: local/private file')
if findings:
    raise SystemExit('Publication scan failed (values withheld):\n' + '\n'.join(sorted(findings)))
print('Publication scan passed; manually review images and staged changes too.')
