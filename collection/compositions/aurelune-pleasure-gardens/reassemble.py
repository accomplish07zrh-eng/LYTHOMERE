"""Verify and reconstruct split Blender / ZIP files in this directory."""
from pathlib import Path
import json,sys,hashlib,os
R=Path(__file__).resolve().parent
entries=json.loads((R/'archive-parts.json').read_text())
for filename,e in entries.items():
 if len(sys.argv)>1 and filename not in sys.argv[1:]:continue
 dst=R/filename;tmp=dst.with_suffix(dst.suffix+'.tmp');tmp.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists():
  with dst.open('rb') as existing:current=hashlib.file_digest(existing,'sha256').hexdigest()
  if current==e['sha256']:
   print('Already verified',filename);continue
  raise FileExistsError('Refusing to overwrite modified file: '+str(dst))
 SHA=hashlib.sha256();count=0
 try:
  with tmp.open('wb') as f:
   for part in e['parts']:
    data=(R/part['path']).read_bytes()
    if len(data)!=part['bytes'] or hashlib.sha256(data).hexdigest()!=part['sha256']:raise IOError('Invalid part: '+part['path'])
    f.write(data);SHA.update(data);count+=len(data)
  if count!=e['bytes'] or SHA.hexdigest()!=e['sha256']:raise IOError('Whole-file SHA mismatch: '+filename)
  os.replace(tmp,dst);print('Verified & reconstructed',filename,count)
 finally:
  if tmp.exists():tmp.unlink()
