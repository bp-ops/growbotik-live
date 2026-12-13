"""Build live.json for the Impactly page from Stripe charge search results.
Usage: python3 update.py charges1.json [charges2.json ...]
Each file = the JSON returned by Stripe's charge search (object 'search_result' with 'data').
Counts successful, non-refunded Impactly payments (597/595, plus the first 347 of the 2-pay) since the campaign start (Nov 1, 2026).
Never writes names or emails: only a count, a check time, a guessed first name and the buyer's state/country."""
import json, sys, time, re, os
HERE=os.path.dirname(os.path.abspath(__file__))
NAMES=set(open(os.path.join(HERE,'first_names.txt')).read().split())
import hashlib
try: KNOWN=json.load(open(os.path.join(HERE,'names.json')))   # sha256(email)[:16] -> first name from the member list (no emails stored)
except Exception: KNOWN={}
def known(*emails):
    for e in emails:
        if e:
            n=KNOWN.get(hashlib.sha256(e.strip().lower().encode()).hexdigest()[:16])
            if n: return n
    return None
def first(e):
    # first name only, guessed from the receipt email (e.g. james.smith@ -> James). The email itself is never written out.
    if not e: return None
    tok=re.split(r'[._\-+0-9]+',e.split('@')[0].lower())[0]
    if tok in NAMES: return tok.capitalize()
    for k in range(min(len(tok),10),3,-1):
        if tok[:k] in NAMES: return tok[:k].capitalize()
    return None
TOTAL = 240                  # Barry 13 Dec 2026: Itamar approved 20 more on top of 220 (21 left at 219 taken)
MAX_CAP = 250                # Itamar approved up to 50 extra spots (Barry, 10 Dec 2026): never auto-open past this
START = 1793491200          # 2026-11-01 00:00 UTC
REOPEN = 1796234400         # Wed 2026-12-02 20:00 Israel (18:00 UTC), when more spots opened
AMOUNTS = {59700, 59500}
TWOPAY = 34700               # 2-pay (2x347): count only the first payment ("Subscription creation")
R=[(5,5,'New York'),(10,27,'Massachusetts'),(28,29,'Rhode Island'),(30,38,'New Hampshire'),(39,49,'Maine'),(50,59,'Vermont'),(60,69,'Connecticut'),(70,89,'New Jersey'),(100,149,'New York'),(150,196,'Pennsylvania'),(197,199,'Delaware'),(200,205,'Washington DC'),(206,219,'Maryland'),(220,246,'Virginia'),(247,268,'West Virginia'),(270,289,'North Carolina'),(290,299,'South Carolina'),(300,319,'Georgia'),(320,349,'Florida'),(350,369,'Alabama'),(370,385,'Tennessee'),(386,397,'Mississippi'),(398,399,'Georgia'),(400,427,'Kentucky'),(430,459,'Ohio'),(460,479,'Indiana'),(480,499,'Michigan'),(500,528,'Iowa'),(530,549,'Wisconsin'),(550,567,'Minnesota'),(570,577,'South Dakota'),(580,588,'North Dakota'),(590,599,'Montana'),(600,629,'Illinois'),(630,658,'Missouri'),(660,679,'Kansas'),(680,693,'Nebraska'),(700,714,'Louisiana'),(716,729,'Arkansas'),(730,749,'Oklahoma'),(750,799,'Texas'),(800,816,'Colorado'),(820,831,'Wyoming'),(832,838,'Idaho'),(840,847,'Utah'),(850,865,'Arizona'),(870,884,'New Mexico'),(885,885,'Texas'),(889,898,'Nevada'),(900,961,'California'),(967,968,'Hawaii'),(970,979,'Oregon'),(980,994,'Washington'),(995,999,'Alaska')]
CN={'CA':'Canada','GB':'UK','AU':'Australia','IL':'Israel','NZ':'New Zealand','IE':'Ireland','ZA':'South Africa','DE':'Germany','NL':'Netherlands','IN':'India','FR':'France','ES':'Spain','IT':'Italy','MX':'Mexico','BR':'Brazil','PH':'Philippines','SG':'Singapore','AE':'UAE'}
def place(a):
    a=a or {}; c=a.get('country'); z=(a.get('postal_code') or '').strip()
    if c=='US':
        if z[:3].isdigit():
            p=int(z[:3])
            for lo,hi,s in R:
                if lo<=p<=hi: return s
        return 'USA'
    return CN.get(c, 'International')
seen={}
for f in sys.argv[1:]:
    d=json.load(open(f))
    for c in d.get('data',[]):
        seen[c['id']]=c
ok=[c for c in seen.values() if (c.get('amount') in AMOUNTS or (c.get('amount')==TWOPAY and 'creation' in (c.get('description') or '').lower())) and c.get('status')=='succeeded' and c.get('paid') and not c.get('refunded') and c.get('created',0)>=START]
sold=len(ok)
cap=TOTAL
while sold>=cap and cap<MAX_CAP: cap+=5         # sold out -> open 5 more (Itamar: extra spots in batches of 5), never show 0
ok.sort(key=lambda c:-c['created'])
out={'left':max(cap-sold,0),'gone':sold,'cap':cap,'since_wed':sum(c['created']>=REOPEN for c in ok),'checked':int(time.time()),
     'recent':[]}
for c in ok[:150]:
    out['recent'].append({'name':known(c.get('receipt_email'),(c.get('billing_details') or {}).get('email')) or first(c.get('receipt_email')) or 'New member','place':place((c.get('billing_details') or {}).get('address')),'t':c['created']})
out['latest']=[r for r in out['recent'] if r['name']!='New member'][:3]
json.dump(out,open('live.json','w'),separators=(',',':'))
print(json.dumps(out))
