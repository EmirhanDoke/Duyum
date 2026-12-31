"""Exercise the real streaming model with two system voices, never write audio to a file."""
from pathlib import Path
import subprocess
from core.speakers import LiveSpeakers

def fixture():
    for name, phrase in [
        ('Samantha','Hello everyone, today we will discuss the new plans for the coming year.'),
        ('Daniel','I think we should start with the design team and talk about the budget.'),
        ('Samantha','Thanks for the update. Let us meet again on Friday morning.')]:
        pcm = subprocess.check_output([str(Path('work/Voice')),name,phrase],timeout=15)
        assert len(pcm)>32000
        yield pcm + bytes(64000)

if __name__ == '__main__':
    seen = []
    errors = []
    def emit(src,x,a,b,final):
        print(src,round(a,2),round(b,2),'final' if final else 'draft',flush=True)
        if final and (not seen or seen[-1]!=src):
            seen.append(src)
    live = LiveSpeakers(emit,errors.append)
    try:
        n=0
        for pcm in fixture():
            for i in range(0,len(pcm),640):
                buf = pcm[i:i+640]
                n += len(buf)
                live.feed(buf,n/64000)
            print('stream',n/64000,flush=True)
        live.flush()
    finally:
        live.close()
    assert not errors, errors
    assert seen == ['Kişi 1','Kişi 2','Kişi 1'],seen
