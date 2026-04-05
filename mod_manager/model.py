import os
import shutil

from pathlib import Path

class Mod:
    def __init__(self, mod_name: str, mod_desc: str, mod_path: Path,):
        # 就把文件路径当成 mod 名称吧
        self.mod_name = mod_name
        self.mod_desc = mod_desc
        self.mod_path = mod_path
        self.is_activated = False
        
    def activate(self, game_path_str: str | Path):
        """
        将 mod 移动到游戏文件路径内
        """
        game_path = Path(game_path_str) if isinstance(game_path_str, str) else game_path_str
        target_path = game_path / "mods" / self.mod_name
        
        # 检查是否已经存在目标路径，如果存在则移除掉
        if os.path.exists(target_path):
            shutil.rmtree(target_path)
        
        # 移动 mod 文件夹到目标路径
        shutil.copytree(self.mod_path, target_path)
        
        self.is_activated = True

    def deactivate(self, game_path_str: str | Path):
        """
        将 mod 从游戏文件路径内移除
        """
        game_path = Path(game_path_str) if isinstance(game_path_str, str) else game_path_str
        target_path = game_path / "mods" / self.mod_name

        # 检查是否已经存在目标路径，如果存在则移除掉
        if os.path.exists(target_path):
            shutil.rmtree(target_path)

        self.is_activated = False

    def __str__(self):
        return f"Mod(name={self.mod_name}, desc={self.mod_desc}, path={self.mod_path}, is_activated={self.is_activated})"