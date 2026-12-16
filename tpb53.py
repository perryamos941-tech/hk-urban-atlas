"""Reconcile bilingual fields with the latest already published event, in memory only."""
from pathlib import Path
from collections import defaultdict,Counter
import hashlib,json,time
import planning as p
import catalogue52 as catalog

def digest(v):return hashlib.sha256(p.dump(v).encode()).hexdigest()

def snapshot(db=None):
 if db is None:db=p.public_db(json.loads(p.DB.read_bytes()))
 return {k:(q,s,date,decision,a,p.district(k.split('/')[1],a)) for k,rows in sorted(p.validate(db).items())
         for date,s,decision,q,a,t,h in [rows[-1]]}

def pairs(visible,fetch=None):
 ledger=catalog.read()['apps']
 if fetch is None:
  # No speculative or re-directed XML requests. Never fetch unlisted quarters.
  approved=catalog.lookup('apps')
  if any(approved.get(q)!=v for q,v in ledger.items()):raise ValueError('TPB catalogue changed')
  def fetch(q):
   time.sleep(.4)
   return p.pull('apps',q)
 needed=defaultdict(set)
 for k,(q,*rest)in visible.items():needed[q].add(k)
 result={}
 for q,ids in sorted(needed.items()):
  if q not in ledger:raise ValueError('TPB resource not approved')
  root=p.ET.fromstring(fetch(q))
  if root.tag!='Planning_Applications':raise ValueError('TPB schema')
  found=defaultdict(set)
  for sec in ('16','12A','17'):
   for row in root.findall('S'+sec+'/Application'):
    f=row.findtext
    key=p.re.sub(r'\s+','',(f('ApplicationNo')or'').upper())
    if key not in ids:continue
    z=p.text(f('Address_Land_Lot_CHT'))
    en=p.text(f('Address_Land_Lot_ENG'))
    ident=(q,sec,p.iso(f('Decision_Date')),p.decision(f('Decision_ENG')or f('Decision')),z or en)
    if visible[key][:5]==ident:found[key].add(en)
  if set(found)!=ids:raise ValueError('TPB latest event mismatch '+q)
  for key in ids:
   vals=found[key]
   en=next(iter(vals))if len(vals)==1 else ''
   if len(en)>3000 or p.re.search(r'[<>@]|https?://|PRIVATE_CANARY',en,p.re.I):en=''
   result[key]=(visible[key][4],en,visible[key][5])
 print('XML bilingual',len(needed),'quarters',len(result),'applications',sum(bool(v[1])for v in result.values()),'unique English fields')
 return dict(sorted(result.items()))

if __name__=='__main__':pairs(snapshot())
