"""Terminal front end to the SAME Controller used by the browser."""
import argparse
from lab import Lab
from unified_lab import Controller

def main():
 p=argparse.ArgumentParser();p.add_argument('--state',default='raw_language_terminal.json');a=p.parse_args();c=Controller(Lab(a.state))
 print('SynPre Raw Language 01 | :help or :raw-help | :quit to exit')
 try:
  while True:
   line=input('synpre> ').strip()
   if line==':quit':break
   if line:
    try: print(c.control(line)['report'])
    except Exception as e: print('Error:',e)
 except (EOFError,KeyboardInterrupt):pass
 finally:c.checkpoint()
if __name__=='__main__':main()
