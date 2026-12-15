"""Replay authorised quarterly XML against the public decision fields. No raw output."""
import sys, json, time
from pathlib import Path
from collections import Counter
import planning as p, catalogue52 as c

def identity(blob):
 root=p.ET.fromstring(blob)
 assert root.tag=='Planning_Applications'
 found=[]
 for sec in ('16','12A','17'):
  for record in root.findall('S'+sec+'/Application'):
   f=record.findtext
   event=p.case(f('ApplicationNo'),sec,f('Address_Land_Lot_CHT'),f('Address_Land_Lot_ENG'),f('Applied_Use_Description_CHT')or f('Rezoning_Amendment_To_Restriction_CHT')or '',p.iso(f('Decision_Date')),f('Decision_ENG')or f('Decision'))
   found.append(tuple(event[:5]))
 return Counter(found)
def audit(folder):
 ledger=c.read()
 db=p.public_db(json.loads(p.DB.read_bytes()))
 if not folder:c.refresh()
 counts=Counter()
 for k,prefix in [('apps','q'),('plans','plan')]:
  for q in sorted(db[k]):
   assert q in ledger[k]
   if not folder:time.sleep(0.5)
   raw=(folder/(prefix+q)).read_bytes() if folder else p.pull(k,q)
   published=Counter(tuple(row[:5])for row in db[k][q])
   original=identity(raw) if k=='apps' else Counter(map(tuple,p.plans(raw)))
   if published!=original:
    print('DIFF',k,q,'published only',sum((published-original).values()),'original only',sum((original-published).values()))
    counts['mismatch']+=1
   else:counts[k]+=sum(published.values());counts['resources']+=1
 print('XML checks',dict(counts))
 assert not counts['mismatch']
if __name__=='__main__':audit(Path(sys.argv[1]) if len(sys.argv)>1 else None)
