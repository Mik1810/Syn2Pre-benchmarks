import json
from pathlib import Path
from synpre.os import BipolarOS
from multilingual import Multi
from assimilation import Assimilator

def run(state):
 a=Assimilator(Multi(BipolarOS.load(state)));log=[]
 def say(l,s):
  r=a.say(l,s);log.append({'language':l,'utterance':s,'result':r});return r
 assert say('it','Elena Moretti si dedica allo studio di logica.')['status']=='recorded testimony'
 r=say('es','¿A qué materia dedica sus estudios Elena Moretti?');assert r['status']=='supported' and r['evidence'][0]['triple']==['elena moretti','studies','logic']
 r=say('en','Could you tell me what Elena Moretti is studying?');assert r['status']=='unparsed'
 for name in ['Julia Reed','Daniel Bell']:
  a.observe('en',f'Could you tell me what {name} is studying?','forward','studies',{'s':name})
 r=say('en','Could you tell me what Elena Moretti is studying?');assert r['status']=='supported' and r['evidence'][0]['triple']==['elena moretti','studies','logic']
 a.correct(['elena moretti','studies','logic'],['elena moretti','studies','mathematics'],'Elena now studies mathematics instead of logic (approved correction)')
 r=say('es','¿A qué materia dedica sus estudios Elena Moretti?');assert r['status']=='supported' and r['evidence'][0]['triple']==['elena moretti','studies','mathematics']
 r=say('it','Elena Moretti si dedica allo studio di logica?');assert r['status']=='unknown'
 return log
if __name__=='__main__':
 import sys
 print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
