"""The user's Lightning Studio (claudeArm): check that it is running and start it when it is not.

The Studio stops itself after ~10 idle minutes (the user, 2026-12-02: "the studio gets shut off when idle in 10 min,
please use the cli to always check and starting it if off"). `editor/bridge.py` calls `ensure()` before a command
when the Studio's heartbeat is stale, so no command waits on a stopped machine. Uses the Lightning SDK sign-in of this
machine (docs/environment.md → Lightning Studio); the account name is read at runtime and never written anywhere.

    python -m editor.studio            # status
    python -m editor.studio start      # start if stopped, wait until the bridge answers
    python -m editor.studio restart    # stop and start: the bridge starts with the Studio (Lightning refuses remote commands,
                                       # 403). Running with a silent bridge needs this; ask first if the user may be on it
                                       # (the scout, a terminal): a restart closes both (2026-12-04, ten minutes lost waiting)
"""
import json, os, sys, time


def _conf():
    """the Studio's name and teamspace: studio.json → lightning_studio (a new Studio is one edit there, handbook/new-studio-and-scout.md)"""
    try:
        c = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'studio.json'),
                           encoding='utf-8')).get('lightning_studio', {})
    except Exception:
        c = {}
    return c.get('name') or 'claudeArm', c.get('teamspace') or 'training-optimization-project'


NAME, TEAMSPACE = _conf()


def studio():
    from lightning_sdk import Studio
    from lightning_sdk.lightning_cloud.rest_client import LightningClient
    u = LightningClient().auth_service_get_user()
    return Studio(name=NAME, teamspace=TEAMSPACE, org=u.username + '-org')


def status():
    return str(studio().status)


def ensure(wait_bridge=True, timeout=600):
    """start the Studio if it is not running; then wait for the bridge heartbeat (the bridge starts on Studio start)"""
    s = studio(); st = str(s.status); t0 = time.time()
    if 'Running' not in st and 'Stopped' in st:
        print('Studio is', st, '-> starting', flush=True)
        s.start()
        print(f'Studio running after {time.time() - t0:.0f} s', flush=True)
    elif 'Running' not in st:                   # already starting (Pending): wait, never start it twice (2026-12-03)
        print('Studio is', st, '-> waiting until it runs', flush=True)
        while 'Running' not in str(studio().status):
            if time.time() - t0 > timeout:
                raise RuntimeError(f'Studio still {st} after {timeout} s')
            time.sleep(10)
        print(f'Studio running after {time.time() - t0:.0f} s', flush=True)
    if wait_bridge:
        from . import bridge
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                b = bridge.status()
                if b.get('alive_now'):
                    return True
            except Exception:
                pass
            time.sleep(10)
        raise RuntimeError('Studio running but its bridge did not answer in time: `python -m editor.studio restart` starts it '
                           '(ask the user first if they may be using the Studio: the scout or a terminal)')
    return True


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'start':
        ensure(); print('ready')
    elif len(sys.argv) > 1 and sys.argv[1] == 'restart':
        studio().stop(); print('stopped', flush=True); ensure(); print('ready: the bridge answers')
    else:
        print(status())
