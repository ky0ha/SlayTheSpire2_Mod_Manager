import json
import os
import sqlite3
import vdf
import winreg

from pathlib import Path
from typing import List, Dict

from mod_manager.model import Mod


def get_steam_install_path():
    """从Windows注册表中获取Steam的安装路径"""
    try:
        # Steam的路径信息通常存储在此注册表键下
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")
        install_path, _ = winreg.QueryValueEx(key, "InstallPath")
        return Path(install_path)
    except FileNotFoundError:
        # 如果注册表查找失败，可以在这里添加其他回退逻辑，比如检查默认安装路径
        default_path = Path("C:/Program Files (x86)/Steam")
        if default_path.exists():
            return default_path
        else:
            raise Exception("未找到Steam安装路径，请确认Steam已正确安装。")

def get_steam_library_folders():
    """获取所有Steam库文件夹的绝对路径列表"""
    steam_path = get_steam_install_path()
    # 主库路径固定为Steam安装目录下的steamapps
    libraries = [steam_path / "steamapps"]
    
    # 其他库的配置文件路径
    vdf_path = steam_path / "steamapps" / "libraryfolders.vdf"
    
    if not vdf_path.exists():
        print(f"未找到库配置文件: {vdf_path}，仅返回主库路径。")
        return libraries

    try:
        # 使用 vdf 库解析文件，它会自动处理VDF的嵌套结构
        with open(vdf_path, 'r', encoding='utf-8') as f:
            data = vdf.load(f)
        
        # VDF文件的根键可能是 "LibraryFolders" (旧格式) 或 "libraryfolders" (新格式)
        root_key = 'LibraryFolders' if 'LibraryFolders' in data else 'libraryfolders'
        if root_key not in data:
            return libraries

        libraries_data = data[root_key]
        
        # 遍历解析出的字典
        for key, value in libraries_data.items():
            # 跳过非数字键（如 "TimeNextStatsReport" 等元数据）
            if not key.isdigit():
                continue
                
            library_path = None
            # 新格式：值是一个字典，从中提取 'path' 字段
            if isinstance(value, dict) and 'path' in value:
                # 检查 'mounted' 标志，如果存在且不为 "1"，则表示该库已被用户移除或不可用
                if 'mounted' in value and value.get('mounted') != "1":
                    continue
                library_path = value['path']
            # 旧格式：值直接是路径字符串
            elif isinstance(value, str):
                library_path = value
            
            if library_path:
                # 将路径转换为Path对象，并拼接 "steamapps" 子目录
                lib_path_obj = Path(library_path) / "steamapps"
                if lib_path_obj.exists():
                    libraries.append(lib_path_obj)
                    
    except Exception as e:
        print(f"解析库配置文件时出错: {e}")

    # 去重并返回所有有效路径
    return list(set(libraries))


class Manager:
    def __init__(self):
        self.mod_hub_path = Path(os.path.join(os.getcwd(), 'Mods'))
        self.game_path = self.get_game_path()
        self.mod_list: Dict[str, Mod] = {}
    
    def load_mod_list(self):
        """
        从数据库加载已记录的 mod 数据
        """
        try:
            conn = sqlite3.connect(r'data\mod_list.db')
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM mod_list')
            for row in cursor.fetchall():
                mod_name, mod_desc, mod_path = row
                self.mod_list[mod_name] = Mod(mod_name, mod_desc, Path(mod_path))
            conn.close()
        except Exception as e:
            print(f"加载 mod 列表时出错: {e}")
    
    def update_mod_list(self):
        unknow_mod: Dict[str, Mod] = {}
        for mod in self.mod_hub_path.iterdir():
            if mod.is_dir():
                # 如果没有当前 mod，则将其记录，并存储在 unknow_mod 中，以便于后续传出来进行描述补全
                if mod.name not in self.mod_list.keys():
                    # 生成 mod 对象，把 mod 路径转换为相对路径
                    current_mod = Mod(mod.name, "", "Mods" / mod.relative_to(self.mod_hub_path))
                    
                    # 保存 mod 对象
                    unknow_mod[current_mod.mod_name] = current_mod
                    self.mod_list[current_mod.mod_name] = current_mod
                    self.dump_mod(current_mod)
                
        print(f"已加载 {len(self.mod_list)} 个模组")
        
        # 将 unknow 返回
        return unknow_mod
    
    def dump_mod(self, mod: Mod):
        """
        将单条 mod 数据保存到数据库中
        """
        conn = sqlite3.connect(os.path.join('data', 'mod_list.db'))
        cursor = conn.cursor()
        cursor.execute('CREATE TABLE IF NOT EXISTS mod_list (mod_name TEXT, mod_desc TEXT, mod_path TEXT)')
        cursor.execute('INSERT INTO mod_list VALUES (?, ?, ?)', (mod.mod_name, mod.mod_desc, str(mod.mod_path)))
        conn.commit()
        conn.close()
    
    def update_mod_desc(self, mod: Mod, mod_desc: str):
        """
        更新 mod 描述
        """
        conn = sqlite3.connect(os.path.join('data', 'mod_list.db'))
        cursor = conn.cursor()
        cursor.execute('UPDATE mod_list SET mod_desc = ? WHERE mod_name = ?', (mod_desc, str(mod.mod_name)))
        conn.commit()
        conn.close()
        
        # 重新加载 mod 列表
        self.load_mod_list()

    def get_game_path(self):
        """
        遍历所有目录，找到游戏目录
        """
        # 先读取 json 文件
        config = json.load(open(Path('data') / Path('config.json'), 'r', encoding='utf-8'))
        if config['game_path']:
            return Path(config['game_path'])
        
        # 可以先获取 steam 的 library 文件夹，然后遍历所有目录，找到游戏目录
        all_libraries = get_steam_library_folders()
        
        if not all_libraries:
            return None
        
        # 遍历整个 steam 库，找到游戏目录
        for lib in all_libraries:
            game_path = lib / "common" / "Slay the Spire 2"
            if (game_path / "SlayTheSpire2.exe").exists():
                # 将对应的路径写入 json
                config['game_path'] = str(game_path)
                json.dump(config, open(Path('data') / 'config.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=4)
                return game_path
        else:
            return None

    def get_activated_mod_list(self):
        """
        遍历游戏目录，找到所有激活的 mod
        """
        activated_mod_list = []
        if self.game_path is not None:
            for mod in (self.game_path / "mods").iterdir():
                if mod.is_dir():
                    activated_mod_list.append(mod.name)

        # 更新 mod 状态
        for mod in self.mod_list.values():
            if mod.mod_name in activated_mod_list:
                mod.is_activated = True
            else:
                mod.is_activated = False

        return activated_mod_list

    def activate_mod(self, mod: Mod):
        """
        激活 mod
        """
        # 将 mod 文件夹复制到游戏目录
        if self.game_path is not None:
            mod.activate(self.game_path)
        else:
            raise ValueError("游戏路径未设置，无法激活 mod。")

    def deactivate_mod(self, mod: Mod):
        """
        停用 mod
        """
        # 将 mod 文件夹从游戏目录中移除
        if self.game_path is not None:
            mod.deactivate(self.game_path)
        else:
            raise ValueError("游戏路径未设置，无法停用 mod。")