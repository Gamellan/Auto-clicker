import json
from pathlib import Path
import os


class ProfilesManager:
    def __init__(self):
        self.appdata = Path(os.getenv('APPDATA') or Path.home()) / "AutoClicker"
        self.profiles_dir = self.appdata / "profiles"
        self.profiles_dir.mkdir(parents=True, exist_ok=True)

    def list_profiles(self):
        return [p.stem for p in self.profiles_dir.glob('*.json')]

    def save_profile(self, name: str, data: dict):
        path = self.profiles_dir / f"{name}.json"
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

    def load_profile(self, name: str) -> dict:
        path = self.profiles_dir / f"{name}.json"
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def delete_profile(self, name: str):
        path = self.profiles_dir / f"{name}.json"
        if path.exists():
            path.unlink()
            return True
        return False
