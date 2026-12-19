"""Human Control on the same live architecture, without a browser server."""
import argparse
from pathlib import Path
from syn2lab import Syn2Lab
from unified_lab import Controller

def main():
    p=argparse.ArgumentParser();p.add_argument('--state',default='syn2pre_terminal.json');p.add_argument('--architecture',choices=['synpre','syn2pre'],default='syn2pre');p.add_argument('--script');a=p.parse_args();c=Controller(Syn2Lab(a.state,architecture=a.architecture))
    print('Syn²Pre Core 3 LF2 | :help | :script PATH | :quit')
    try:
        if a.script:
            import shlex
            r=c.control(':script '+shlex.quote(a.script));print(r['report']);return int(r['result']['status']=='failed')
        while True:
            line=input('syn²pre> ')
            if line.strip()==':quit':break
            if line.strip():
                try: print(c.control(line)['report'])
                except Exception as e:print('Error:',e)
    except (EOFError,KeyboardInterrupt):pass
    finally:c.stop();c.checkpoint()
    return 0
if __name__=='__main__':raise SystemExit(main())
