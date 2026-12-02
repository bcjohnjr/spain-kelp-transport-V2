import csv,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'MANIFEST_SHA256.csv').open()))
for row in rows:
 p=root/row['file'];assert p.is_file(),f'Missing {p.name}';assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],f'Hash mismatch {p.name}'
print(f'Verified {len(rows)} release files')
