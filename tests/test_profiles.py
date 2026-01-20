import tempfile
import shutil
from pathlib import Path

from src.profiles import ProfilesManager


def test_profiles_manager_create_load_delete():
    # use a temporary APPDATA by patching env for the duration
    import os
    old = os.environ.get('APPDATA')
    tmp = tempfile.mkdtemp()
    os.environ['APPDATA'] = tmp
    try:
        mgr = ProfilesManager()
        name = 'test_profile'
        data = {'events': [{'type': 'key', 'event': 'press', 'key': 'a', 't': 0.0}]}
        mgr.save_profile(name, data)
        profiles = mgr.list_profiles()
        assert name in profiles
        loaded = mgr.load_profile(name)
        assert loaded['events'][0]['key'] == 'a'
        assert mgr.delete_profile(name) is True
        assert name not in mgr.list_profiles()
    finally:
        if old is None:
            os.environ.pop('APPDATA', None)
        else:
            os.environ['APPDATA'] = old
        shutil.rmtree(tmp, ignore_errors=True)
