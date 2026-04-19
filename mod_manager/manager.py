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

    # ====== 配置槽管理功能 ======
    def get_config_dir(self):
        return Path('data') / 'mod_configs'

    def list_config_slots(self):
        """返回所有配置槽文件名和自定义名称"""
        config_dir = self.get_config_dir()
        config_dir.mkdir(parents=True, exist_ok=True)
        slots = []
        for f in config_dir.glob('*.json'):
            try:
                with open(f, 'r', encoding='utf-8') as fp:
                    data = json.load(fp)
                slots.append({'filename': f.name, 'name': data.get('name', f.stem)})
            except Exception:
                continue
        return slots

    def save_config_slot(self, slot_name):
        """保存当前激活模组到指定槽位（自定义名称）"""
        config_dir = self.get_config_dir()
        config_dir.mkdir(parents=True, exist_ok=True)
        slot_file = config_dir / f'{slot_name}.json'
        activated_mods = [m.mod_name for m in self.mod_list.values() if m.is_activated]
        data = {
            'name': slot_name,
            'mods': activated_mods
        }
        with open(slot_file, 'w', encoding='utf-8') as fp:
            json.dump(data, fp, ensure_ascii=False, indent=2)

    def load_config_slot(self, slot_name):
        """应用指定槽位配置，自动激活/停用模组"""
        config_dir = self.get_config_dir()
        slot_file = config_dir / f'{slot_name}.json'
        if not slot_file.exists():
            raise FileNotFoundError(f'配置槽 {slot_name} 不存在')
        with open(slot_file, 'r', encoding='utf-8') as fp:
            data = json.load(fp)
        target_mods = set(data.get('mods', []))
        # 先全部停用
        for m in self.mod_list.values():
            if m.is_activated and m.mod_name not in target_mods:
                self.deactivate_mod(m)
        # 激活目标
        for m in self.mod_list.values():
            if not m.is_activated and m.mod_name in target_mods:
                self.activate_mod(m)
        return target_mods

    def rename_config_slot(self, old_name, new_name):
        config_dir = self.get_config_dir()
        old_file = config_dir / f'{old_name}.json'
        new_file = config_dir / f'{new_name}.json'
        if not old_file.exists():
            raise FileNotFoundError(f'配置槽 {old_name} 不存在')
        old_file.rename(new_file)
        # 更新内部name字段
        with open(new_file, 'r+', encoding='utf-8') as fp:
            data = json.load(fp)
            data['name'] = new_name
            fp.seek(0)
            json.dump(data, fp, ensure_ascii=False, indent=2)
            fp.truncate()

    def delete_config_slot(self, slot_name):
        config_dir = self.get_config_dir()
        slot_file = config_dir / f'{slot_name}.json'
        if slot_file.exists():
            slot_file.unlink()

    def export_config_slot(self, slot_name):
        """导出指定槽为字符串（json字符串base64）"""
        import base64
        config_dir = self.get_config_dir()
        slot_file = config_dir / f'{slot_name}.json'
        if not slot_file.exists():
            raise FileNotFoundError(f'配置槽 {slot_name} 不存在')
        with open(slot_file, 'r', encoding='utf-8') as fp:
            data = json.load(fp)
        raw = json.dumps(data, ensure_ascii=False)
        b64 = base64.b64encode(raw.encode('utf-8')).decode('utf-8')
        return b64

    def import_config_slot(self, b64str, slot_name=None):
        """导入配置字符串为槽，slot_name可自定义"""
        import base64
        try:
            raw = base64.b64decode(b64str.encode('utf-8')).decode('utf-8')
            data = json.loads(raw)
        except Exception as e:
            raise ValueError('配置字符串格式错误')
        if not slot_name:
            slot_name = data.get('name', '导入配置')
        config_dir = self.get_config_dir()
        config_dir.mkdir(parents=True, exist_ok=True)
        slot_file = config_dir / f'{slot_name}.json'
        # 防止覆盖
        if slot_file.exists():
            raise FileExistsError(f'配置槽 {slot_name} 已存在')
        with open(slot_file, 'w', encoding='utf-8') as fp:
            json.dump({'name': slot_name, 'mods': data.get('mods', [])}, fp, ensure_ascii=False, indent=2)
        return slot_name, set(data.get('mods', []))

    def get_missing_mods(self, mod_names):
        """返回本地缺失的模组名列表"""
        local_mods = set(self.mod_list.keys())
        return [m for m in mod_names if m not in local_mods]

    # 下载缺失模组的逻辑建议由GUI层调用已有的下载方法