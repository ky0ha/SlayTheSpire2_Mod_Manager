import glob
import json
import os
import requests
import subprocess
import threading
import time
import tkinter as tk
import zipfile
from tkinter import ttk, messagebox, scrolledtext
from tkinter import simpledialog
from pathlib import Path
from mod_manager import Manager, Mod

MAJOR_VERSION = "2.0"
MINOR_VERSION = "3"

API_BASE_URL = "http://ky0ha.com:8000/api/slay_the_spire2"
# API_BASE_URL = "http://localhost:8000/api/slay_the_spire2"

class ModManagerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title(f"Mod 管理器 - Slay the Spire 2 (v{MAJOR_VERSION}.{MINOR_VERSION})")
        self.root.geometry("1100x650")
        self.center_window(self.root, 1100, 650)
        
        # 设置样式和颜色主题
        self.setup_styles()
        
        # 初始化管理器
        self.manager = Manager()
        
        # 初始化数据
        self.init_data()
        
        # 创建界面
        self.create_widgets()
        
        # 绑定窗口关闭事件
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # 检查待更新的文件
        self.check_pending_updates()
        
        # 检查更新
        self.check_for_updates()
    
    def setup_styles(self):
        """设置样式和颜色主题"""
        # 颜色方案
        self.colors = {
            'bg': '#2b2b2b',
            'fg': '#ffffff',
            'selected': '#3c3c3c',
            'button': '#4a4a4a',
            'button_hover': '#5a5a5a',
            'success': '#4caf50',
            'danger': '#f44336',
            'warning': '#ff9800',
            'info': '#2196f3',
            'batch': '#9c27b0'
        }
        
        # 配置根窗口背景
        self.root.configure(bg=self.colors['bg'])
        
        # 配置ttk样式
        style = ttk.Style()
        style.theme_use('clam')
        
        # 配置Treeview样式（支持多选）
        style.configure("Custom.Treeview",
                       background=self.colors['bg'],
                       foreground=self.colors['fg'],
                       fieldbackground=self.colors['bg'],
                       selectbackground=self.colors['selected'],
                       selectforeground=self.colors['fg'],
                       rowheight=30)
        
        style.map("Custom.Treeview",
                 background=[('selected', self.colors['selected'])],
                 foreground=[('selected', self.colors['fg'])])
        
        style.configure("Custom.Treeview.Heading",
                       background=self.colors['button'],
                       foreground=self.colors['fg'],
                       relief="flat",
                       font=('微软雅黑', 10, 'bold'))
        
        # 配置按钮样式
        style.configure("Custom.TButton",
                       background=self.colors['button'],
                       foreground=self.colors['fg'],
                       borderwidth=0,
                       focuscolor='none',
                       font=('微软雅黑', 9))
        
        style.map("Custom.TButton",
                 background=[('active', self.colors['button_hover'])])
        
        # 配置标签样式
        style.configure("Custom.TLabel",
                       background=self.colors['bg'],
                       foreground=self.colors['fg'],
                       font=('微软雅黑', 9))
        
        style.configure("Header.TLabel",
                       background=self.colors['bg'],
                       foreground=self.colors['info'],
                       font=('微软雅黑', 12, 'bold'))
        
        style.configure("Success.TButton",
                       background=self.colors['success'],
                       foreground=self.colors['fg'],
                       borderwidth=0,
                       focuscolor='none',
                       font=('微软雅黑', 9))
        
        style.map("Success.TButton",
                 background=[('active', '#45a049')])
        
        style.configure("Danger.TButton",
                       background=self.colors['danger'],
                       foreground=self.colors['fg'],
                       borderwidth=0,
                       focuscolor='none',
                       font=('微软雅黑', 9))
        
        style.map("Danger.TButton",
                 background=[('active', '#d32f2f')])
        
        style.configure("Batch.TButton",
                       background=self.colors['batch'],
                       foreground=self.colors['fg'],
                       borderwidth=0,
                       focuscolor='none',
                       font=('微软雅黑', 9))
        
        style.map("Batch.TButton",
                 background=[('active', '#ab47bc')])
    
    def center_window(self, window, width, height):
        """将窗口居中显示"""
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        window.geometry(f"{width}x{height}+{x}+{y}")
    
    def check_for_updates(self):
        """检查更新"""
        try:
            response = requests.get(f"{API_BASE_URL}/get_versions", timeout=5)
            data = response.json()
            latest_version = data['major_version'] + "." + data['minor_version']
            if float(MAJOR_VERSION) < float(data['major_version']) or (float(MAJOR_VERSION) == float(data['major_version']) and float(MINOR_VERSION) < float(data['minor_version'])):
                if messagebox.askyesno("更新提示", f"发现新版本，是否更新到最新版本。"):
                    self.update_manager(latest_version)
        except Exception as e:
            print(f"检查更新失败: {e}")
    
    def check_pending_updates(self):
        """检查待更新的文件"""
        zip_files = glob.glob("mod_manager_*.zip")
        if zip_files:
            zip_path = zip_files[0]  # 假设只有一个
            try:
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall('.')
                os.remove(zip_path)
                messagebox.showinfo("更新完成", "程序已更新到最新版本！")
            except Exception as e:
                print(f"应用待更新失败: {e}")
                # 如果失败，保留 ZIP 文件，下次再试

    def update_manager(self, version: str):
        """更新管理器"""
        try:
            response = requests.get(f"{API_BASE_URL}/get_new_manager/{version}", timeout=5)
            if response.status_code == 200:
                zip_path = f"mod_manager_{version}.zip"
                with open(zip_path, "wb") as file:
                    file.write(response.content)
                
                if messagebox.askyesno("更新下载完成", f"最新版本的管理器已下载完成，是否现在安装？（安装完成后需要手动重新启动程序）"):
                    try:
                        # 使用 zipfile 解压并覆盖文件
                        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                            zip_ref.extractall('.')
                        
                        # 删除 zip 文件
                        os.remove(zip_path)
                        messagebox.showinfo("更新完成", "更新已完成！请手动重新启动程序以应用更新。")
                    except Exception as e:
                        # 如果解压失败（比如文件被锁定），保留 ZIP 文件
                        messagebox.showerror("更新失败", f"解压过程中出错: {e}\n更新文件已下载，请重启程序以应用更新。")
            else:
                messagebox.showerror("更新失败", "无法下载最新版本的管理器。")
        except Exception as e:
            messagebox.showerror("更新失败", f"无法下载最新版本的管理器: {e}")

    def get_mods_from_server(self):
        try:
            response = requests.get(f"{API_BASE_URL}/get_mods", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data
            else:
                messagebox.showerror("错误", "获取Mod列表失败。")
                return {}
        except Exception as e:
            messagebox.showerror("错误", f"获取Mod列表失败: {e}")
            return {}
    
    def download_mods_from_server(self, mod_names: list, server_mods=None, tree=None):
        if not mod_names:
            return
        # 启动线程下载
        threading.Thread(target=self.perform_downloads, args=(mod_names, server_mods, tree)).start()
    
    def perform_downloads(self, mod_names, server_mods, tree):
        downloaded_mods = []
        for mod_name in mod_names:
            # 更新状态为下载中
            self.update_tree_status(tree, mod_name, "下载中...")
            
            try:
                response = requests.get(f"{API_BASE_URL}/get_mod/{mod_name}", timeout=10)
                if response.status_code == 200:
                    with open(os.path.join("Mods", f"{mod_name}.zip"), "wb") as file:
                        file.write(response.content)
                    downloaded_mods.append(mod_name)
                    self.update_tree_status(tree, mod_name, "下载完成")
                else:
                    self.update_tree_status(tree, mod_name, "下载失败")
            except Exception as e:
                self.update_tree_status(tree, mod_name, f"下载失败: {str(e)[:15]}")
        
        # 解压
        for mod_name in downloaded_mods:
            self.update_tree_status(tree, mod_name, "解压中...")
            try:
                with zipfile.ZipFile(os.path.join("Mods", f"{mod_name}.zip"), 'r') as zip_ref:
                    zip_ref.extractall(os.path.join("Mods", mod_name))
                os.remove(os.path.join("Mods", f"{mod_name}.zip"))
                
                # 保存到数据库
                if server_mods and mod_name in server_mods:
                    mod_desc = server_mods[mod_name].get('mod_desc', '')
                    mod_path = Path("Mods") / mod_name
                    new_mod = Mod(mod_name, mod_desc, mod_path)
                    self.manager.dump_mod(new_mod)
                
                self.update_tree_status(tree, mod_name, "安装完成")
            except Exception as e:
                self.update_tree_status(tree, mod_name, f"解压失败: {str(e)[:15]}")
        
        # 刷新主界面
        self.root.after(0, self.refresh_mod_list)
    
    def update_tree_status(self, tree, mod_name, status):
        def update():
            item = tree.item(mod_name)
            values = list(item['values'])
            values[2] = status
            tree.item(mod_name, values=values)
        if tree:
            tree.after(0, update)
    
    def download_single_mod(self, selected, server_mods, tree):
        if not selected:
            return
        mod_names = [item for item in selected]
        self.download_mods_from_server(mod_names, server_mods, tree)
                
    def refresh_mods_from_server(self):
        self.show_new_mods_window({}, loading=True)
    
    def show_new_mods_window(self, new_mods, loading=False, server_mods=None):
        # 创建新窗口
        window = tk.Toplevel(self.root)
        window.title("选择要下载的新 Mod")
        window.geometry("800x600")
        self.center_window(window, 800, 600)
        window.configure(bg=self.colors['bg'])
        
        if loading:
            # 显示加载消息
            loading_label = ttk.Label(window, text="正在从服务器获取最新Mod列表...", style="Header.TLabel")
            loading_label.pack(pady=20)
            # 启动线程获取数据
            threading.Thread(target=self.fetch_mods_and_update_window, args=(window,)).start()
        else:
            # 正常显示
            self.populate_mods_window(window, new_mods, server_mods)
    
    def fetch_mods_and_update_window(self, window):
        server_mods = self.get_mods_from_server()
        if not server_mods:
            # 显示错误
            def show_error():
                for widget in window.winfo_children():
                    widget.destroy()
                error_label = ttk.Label(window, text="获取Mod列表失败。", style="Header.TLabel")
                error_label.pack(pady=20)
                cancel_btn = ttk.Button(window, text="关闭", command=window.destroy, style="Custom.TButton")
                cancel_btn.pack(pady=10)
            window.after(0, show_error)
            return
        
        local_mod_names = set(self.manager.mod_list.keys())
        new_mods = {name: data for name, data in server_mods.items() if name not in local_mod_names}
        
        def update_ui():
            for widget in window.winfo_children():
                widget.destroy()
            if not new_mods:
                no_new_label = ttk.Label(window, text="没有新的 mod 更新。", style="Header.TLabel")
                no_new_label.pack(pady=20)
                close_btn = ttk.Button(window, text="关闭", command=window.destroy, style="Custom.TButton")
                close_btn.pack(pady=10)
            else:
                self.populate_mods_window(window, new_mods, server_mods)
        
        window.after(0, update_ui)
    
    def populate_mods_window(self, window, new_mods, server_mods):
        # 提示标签
        tip_label = ttk.Label(window, text="💡 提示: 按住 Ctrl 或 Shift 可多选", 
                              style="Custom.TLabel")
        tip_label.pack(pady=10)
        
        # 创建 Treeview
        tree_frame = tk.Frame(window, bg=self.colors['bg'])
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        v_scrollbar = ttk.Scrollbar(tree_frame)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        columns = ("模组名", "描述", "状态")
        tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                            yscrollcommand=v_scrollbar.set,
                            style="Custom.Treeview",
                            selectmode="extended")
        
        tree.heading("模组名", text="模组名")
        tree.heading("描述", text="描述")
        tree.heading("状态", text="状态")
        
        tree.column("模组名", width=150, anchor="center")
        tree.column("描述", width=400, anchor="w")
        tree.column("状态", width=150, anchor="center")
        
        tree.pack(fill=tk.BOTH, expand=True)
        v_scrollbar.config(command=tree.yview)
        
        # 填充数据
        for mod_name, mod_data in new_mods.items():
            values = (mod_name, mod_data.get('mod_desc', '无描述'), "未下载")
            tree.insert("", tk.END, values=values, iid=mod_name)
        
        # 双击下载
        tree.bind("<Double-1>", lambda e: self.download_single_mod(tree.selection(), server_mods, tree))
        
        # 按钮框架
        btn_frame = tk.Frame(window, bg=self.colors['bg'])
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        def select_all():
            all_items = tree.get_children()
            tree.selection_set(all_items)
        
        def deselect_all():
            tree.selection_remove(tree.selection())
        
        # 全选按钮
        select_all_btn = ttk.Button(btn_frame, text="✓ 全选",
                                   command=select_all,
                                   style="Custom.TButton")
        select_all_btn.pack(side=tk.LEFT, padx=5)
        
        # 取消全选按钮
        deselect_all_btn = ttk.Button(btn_frame, text="✗ 取消全选",
                                     command=deselect_all,
                                     style="Custom.TButton")
        deselect_all_btn.pack(side=tk.LEFT, padx=5)
        
        def download_selected():
            selected = tree.selection()
            if not selected:
                messagebox.showwarning("警告", "请先选择要下载的 Mod")
                return
            mod_names = [item for item in selected]
            self.download_mods_from_server(mod_names, server_mods, tree)
            # 不关闭窗口
        
        download_btn = ttk.Button(btn_frame, text="下载选中 Mod",
                                  command=download_selected,
                                  style="Success.TButton")
        download_btn.pack(side=tk.LEFT, padx=5)
        
        cancel_btn = ttk.Button(btn_frame, text="关闭",
                                command=window.destroy,
                                style="Custom.TButton")
        cancel_btn.pack(side=tk.RIGHT, padx=5)
    
    def init_data(self):
        try:
            self.mod_amount, self.unknown_list = self.init_mod_list()
        except Exception as e:
            messagebox.showerror("错误", f"初始化Mod列表失败: {e}")
            self.mod_amount = 0
            self.unknown_list = []
    
    def init_mod_list(self):
        """初始化Mod列表"""
        # 创建 Mods 文件夹
        os.makedirs("Mods", exist_ok=True)
        
        self.manager.load_mod_list()
        # 过滤掉不存在于 Mods 文件夹的 mod
        existing_mods = {}
        for name, mod in self.manager.mod_list.items():
            if mod.mod_path.exists():
                existing_mods[name] = mod
        self.manager.mod_list = existing_mods
        unknown_list = self.manager.update_mod_list()
        self.manager.get_activated_mod_list()
        return len(self.manager.mod_list), unknown_list
    
    def create_widgets(self):
        """创建界面组件"""
        # 顶部信息栏
        self.create_info_bar()
        
        # 主内容区域（Treeview）
        self.create_treeview()
        
        # 底部按钮栏
        self.create_bottom_bar()
        
        # 如果游戏路径未设置，显示设置对话框
        if self.manager.game_path is None:
            self.root.after(100, self.show_game_path_dialog)
    

    def create_info_bar(self):
        """创建顶部信息栏"""
        info_frame = tk.Frame(self.root, bg=self.colors['bg'])
        info_frame.pack(fill=tk.X, padx=10, pady=10)
        # 信息标签
        info_text = f"📦 已找到 {self.mod_amount} 个 Mod"
        if self.unknown_list:
            info_text += f" | ⚠️ {len(self.unknown_list)} 个未记录的Mod"
        info_label = ttk.Label(info_frame, text=info_text, style="Header.TLabel")
        info_label.pack(side=tk.LEFT)
        # 选择提示
        select_label = ttk.Label(info_frame, text="💡 提示: 按住 Ctrl 或 Shift 可多选", style="Custom.TLabel")
        select_label.pack(side=tk.LEFT, padx=20)
        # 游戏路径显示
        if self.manager.game_path:
            path_text = f"🎮 游戏路径: {self.manager.game_path}"
            path_label = ttk.Label(info_frame, text=path_text, style="Custom.TLabel")
            path_label.pack(side=tk.RIGHT, padx=10)

    def show_config_manager_window(self):
        """弹出配置管理窗口"""
        win = tk.Toplevel(self.root)
        win.title("模组配置管理")
        win.geometry("600x400")
        self.center_window(win, 600, 400)
        win.configure(bg=self.colors['bg'])

        # 标题
        title = ttk.Label(win, text="模组配置槽（最多5个，可自定义名称）", style="Header.TLabel")
        title.pack(pady=10)

        # 配置槽列表区
        slot_frame = tk.Frame(win, bg=self.colors['bg'])
        slot_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.refresh_config_slot_list(slot_frame, win)

        # 底部操作区
        btn_frame = tk.Frame(win, bg=self.colors['bg'])
        btn_frame.pack(fill=tk.X, pady=10)
        save_btn = ttk.Button(btn_frame, text="保存当前为新配置", command=lambda: self.save_new_config_slot(slot_frame, win), style="Success.TButton")
        save_btn.pack(side=tk.LEFT, padx=5)
        import_btn = ttk.Button(btn_frame, text="导入配置字符串", command=lambda: self.import_config_slot_dialog(slot_frame, win), style="Custom.TButton")
        import_btn.pack(side=tk.LEFT, padx=5)

    def refresh_config_slot_list(self, slot_frame, win):
        """刷新配置槽列表显示"""
        for widget in slot_frame.winfo_children():
            widget.destroy()
        slots = self.manager.list_config_slots()
        for i, slot in enumerate(slots):
            row = tk.Frame(slot_frame, bg=self.colors['bg'])
            row.pack(fill=tk.X, pady=2)
            name_var = tk.StringVar(value=slot['name'])
            name_entry = tk.Entry(row, textvariable=name_var, width=18, font=('微软雅黑', 10))
            name_entry.pack(side=tk.LEFT, padx=5)
            # 应用
            apply_btn = ttk.Button(row, text="应用", command=lambda n=slot['name']: self.apply_config_slot(n, win), style="Success.TButton")
            apply_btn.pack(side=tk.LEFT, padx=2)
            # 导出
            export_btn = ttk.Button(row, text="导出", command=lambda n=slot['name']: self.export_config_slot_dialog(n), style="Custom.TButton")
            export_btn.pack(side=tk.LEFT, padx=2)
            # 重命名
            rename_btn = ttk.Button(row, text="重命名", command=lambda old=slot['name'], var=name_var: self.rename_config_slot(old, var.get(), slot_frame, win), style="Custom.TButton")
            rename_btn.pack(side=tk.LEFT, padx=2)
            # 删除
            del_btn = ttk.Button(row, text="删除", command=lambda n=slot['name']: self.delete_config_slot(n, slot_frame, win), style="Danger.TButton")
            del_btn.pack(side=tk.LEFT, padx=2)

    def save_new_config_slot(self, slot_frame, win):
        """保存当前激活配置为新槽"""
        slots = self.manager.list_config_slots()
        if len(slots) >= 5:
            messagebox.showwarning("上限", "最多只能保存5个配置槽！")
            return
        name = simpledialog.askstring("新配置名称", "请输入新配置槽名称：", parent=win)
        if not name:
            return
        try:
            self.manager.save_config_slot(name)
            self.refresh_config_slot_list(slot_frame, win)
            messagebox.showinfo("成功", f"已保存当前激活模组为配置：{name}", parent=win)
            # 修复：保存后将当前配置窗口（如import_win）提升到前台，防止被主界面遮挡
            try:
                top_win = slot_frame.winfo_toplevel()
                top_win.lift()
                top_win.focus_force()
            except Exception:
                pass
        except Exception as e:
            messagebox.showerror("错误", str(e), parent=win)

    def apply_config_slot(self, slot_name, win):
        """应用配置槽，自动检测缺失模组并下载安装，下载完成后自动应用"""
        win.destroy()
        try:
            config_dir = self.manager.get_config_dir()
            slot_file = config_dir / f'{slot_name}.json'
            with open(slot_file, 'r', encoding='utf-8') as fp:
                data = json.load(fp)
            target_mods = set(data.get('mods', []))
            missing_mods = self.manager.get_missing_mods(target_mods)
            if missing_mods:
                if not messagebox.askyesno("缺失模组", f"有{len(missing_mods)}个模组本地不存在，是否自动下载安装？\n" + "\n".join(missing_mods)):
                    return
                server_mods = self.get_mods_from_server()
                # 弹出下载窗口并自动应用配置
                self.show_auto_download_and_apply_window(missing_mods, server_mods, slot_name, win)
                return
            # 无缺失，直接应用
            self.manager.load_config_slot(slot_name)
            self.refresh_treeview()
            messagebox.showinfo("应用成功", f"已应用配置：{slot_name}")
        except Exception as e:
            messagebox.showerror("错误", str(e))

    def show_auto_download_and_apply_window(self, mod_names, server_mods, slot_name, parent_win):
        """弹出下载窗口，下载完成后自动应用配置并关闭窗口"""
        window = tk.Toplevel(self.root)
        window.title("自动下载缺失模组")
        window.geometry("600x400")
        self.center_window(window, 600, 400)
        window.configure(bg=self.colors['bg'])
        # 标题
        title = ttk.Label(window, text="正在自动下载缺失模组...", style="Header.TLabel")
        title.pack(pady=10)
        # 下载列表区
        tree_frame = tk.Frame(window, bg=self.colors['bg'])
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        v_scrollbar = ttk.Scrollbar(tree_frame)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        columns = ("模组名", "状态")
        tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                            yscrollcommand=v_scrollbar.set,
                            style="Custom.Treeview",
                            selectmode="none")
        tree.heading("模组名", text="模组名")
        tree.heading("状态", text="状态")
        tree.column("模组名", width=200, anchor="center")
        tree.column("状态", width=200, anchor="center")
        tree.pack(fill=tk.BOTH, expand=True)
        v_scrollbar.config(command=tree.yview)
        # 填充数据
        for mod_name in mod_names:
            tree.insert("", tk.END, values=(mod_name, "等待下载"), iid=mod_name)
        # 禁用关闭按钮
        window.protocol("WM_DELETE_WINDOW", lambda: None)
        # 启动线程下载并自动应用
        def download_and_apply():
            self.perform_downloads_with_callback(mod_names, server_mods, tree, lambda: self._after_auto_download_apply(slot_name, window, parent_win))
        threading.Thread(target=download_and_apply, daemon=True).start()

    def perform_downloads_with_callback(self, mod_names, server_mods, tree, callback):
        """和perform_downloads类似，但支持下载完成后回调"""
        downloaded_mods = []
        for mod_name in mod_names:
            self.update_tree_status(tree, mod_name, "下载中...")
            try:
                response = requests.get(f"{API_BASE_URL}/get_mod/{mod_name}", timeout=10)
                if response.status_code == 200:
                    with open(os.path.join("Mods", f"{mod_name}.zip"), "wb") as file:
                        file.write(response.content)
                    downloaded_mods.append(mod_name)
                    self.update_tree_status(tree, mod_name, "下载完成")
                else:
                    self.update_tree_status(tree, mod_name, "下载失败")
            except Exception as e:
                self.update_tree_status(tree, mod_name, f"下载失败: {str(e)[:15]}")
        # 解压
        for mod_name in downloaded_mods:
            self.update_tree_status(tree, mod_name, "解压中...")
            try:
                with zipfile.ZipFile(os.path.join("Mods", f"{mod_name}.zip"), 'r') as zip_ref:
                    zip_ref.extractall(os.path.join("Mods", mod_name))
                os.remove(os.path.join("Mods", f"{mod_name}.zip"))
                if server_mods and mod_name in server_mods:
                    mod_desc = server_mods[mod_name].get('mod_desc', '')
                    mod_path = Path("Mods") / mod_name
                    new_mod = Mod(mod_name, mod_desc, mod_path)
                    self.manager.dump_mod(new_mod)
                self.update_tree_status(tree, mod_name, "安装完成")
            except Exception as e:
                self.update_tree_status(tree, mod_name, f"解压失败: {str(e)[:15]}")
        # 刷新主界面
        self.root.after(0, self.refresh_mod_list)
        # 下载完成后回调
        if callback:
            self.root.after(500, callback)

    def _after_auto_download_apply(self, slot_name, window, parent_win):
        try:
            self.manager.load_config_slot(slot_name)
            self.refresh_treeview()
            window.destroy()
            messagebox.showinfo("应用成功", f"缺失模组已下载并应用配置：{slot_name}")
        except Exception as e:
            window.destroy()
            messagebox.showerror("错误", f"下载完成但应用配置失败：{e}")

    def rename_config_slot(self, old_name, new_name, slot_frame, win):
        if not new_name or old_name == new_name:
            return
        try:
            self.manager.rename_config_slot(old_name, new_name)
            self.refresh_config_slot_list(slot_frame, win)
            messagebox.showinfo("重命名成功", f"已重命名为：{new_name}")
        except Exception as e:
            messagebox.showerror("错误", str(e))

    def delete_config_slot(self, slot_name, slot_frame, win):
        # 既然解决不了层级问题那就直接关掉
        win.destroy()
        if not messagebox.askyesno("确认", f"确定要删除配置槽：{slot_name}？"):
            return
        try:
            self.manager.delete_config_slot(slot_name)
            # self.refresh_config_slot_list(slot_frame, win)
        except Exception as e:
            messagebox.showerror("错误", str(e))

    def export_config_slot_dialog(self, slot_name):
        try:
            b64 = self.manager.export_config_slot(slot_name)
            # 弹窗显示字符串
            export_win = tk.Toplevel(self.root)
            export_win.title(f"导出配置 - {slot_name}")
            export_win.geometry("500x200")
            self.center_window(export_win, 500, 200)
            export_win.configure(bg=self.colors['bg'])
            label = ttk.Label(export_win, text="请复制下方配置字符串，可分享给他人：", style="Custom.TLabel")
            label.pack(pady=10)
            text = tk.Text(export_win, height=5, wrap=tk.WORD)
            text.insert(tk.END, b64)
            text.pack(fill=tk.BOTH, expand=True, padx=10)
            text.config(state='disabled')
            btn = ttk.Button(export_win, text="关闭", command=export_win.destroy, style="Custom.TButton")
            btn.pack(pady=10)
        except Exception as e:
            messagebox.showerror("错误", str(e))

    def import_config_slot_dialog(self, slot_frame, win):
        win.destroy()
        import_win = tk.Toplevel(self.root)
        import_win.title("导入配置字符串")
        import_win.geometry("500x250")
        self.center_window(import_win, 500, 250)
        import_win.configure(bg=self.colors['bg'])
        import_win.transient(self.root)
        import_win.grab_set()
        import_win.attributes('-topmost', True)  # 保持最前

        label = ttk.Label(import_win, text="请粘贴配置字符串：", style="Custom.TLabel")
        label.pack(pady=10)
        text = tk.Text(import_win, height=5, wrap=tk.WORD)
        text.pack(fill=tk.BOTH, expand=True, padx=10)

        def do_import():
            b64 = text.get("1.0", tk.END).strip()
            if not b64:
                return
            try:
                slot_name, mod_names = self.manager.import_config_slot(b64)
                self.refresh_config_slot_list(slot_frame, win)
                messagebox.showinfo("导入成功", f"已导入配置：{slot_name}\n如需应用请点击“应用”按钮", parent=import_win)
                import_win.destroy()
            except Exception as e:
                messagebox.showerror("错误", str(e), parent=import_win)
            finally:
                # 再次提升窗口，防止被主窗口遮挡
                if import_win.winfo_exists():
                    import_win.lift()
                    import_win.focus_force()
                    import_win.attributes('-topmost', True)

        def close_import_win():
            import_win.attributes('-topmost', False)
            import_win.destroy()
            self.root.lift()
            self.root.focus_force()

        btn = ttk.Button(import_win, text="导入", command=do_import, style="Success.TButton")
        btn.pack(pady=10)
        close_btn = ttk.Button(import_win, text="关闭", command=close_import_win, style="Custom.TButton")
        close_btn.pack()
    
    def create_treeview(self):
        """创建Mod列表表格"""
        # 创建主框架
        tree_frame = tk.Frame(self.root, bg=self.colors['bg'])
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 创建滚动条
        v_scrollbar = ttk.Scrollbar(tree_frame)
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # 创建Treeview（支持多选）
        columns = ("模组名", "描述", "当前状态")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                yscrollcommand=v_scrollbar.set,
                                xscrollcommand=h_scrollbar.set,
                                style="Custom.Treeview",
                                selectmode="extended")  # 支持多选
        
        # 设置列标题和宽度
        self.tree.heading("模组名", text="模组名")
        self.tree.heading("描述", text="描述")
        self.tree.heading("当前状态", text="当前状态")
        
        self.tree.column("模组名", width=200, anchor="center")
        self.tree.column("描述", width=550, anchor="w")
        self.tree.column("当前状态", width=120, anchor="center")
        
        # 绑定事件
        self.tree.bind("<Double-Button-1>", self.on_item_double_click)
        self.tree.bind("<<TreeviewSelect>>", self.on_selection_change)
        
        self.tree.pack(fill=tk.BOTH, expand=True)
        
        # 配置滚动条
        v_scrollbar.config(command=self.tree.yview)
        h_scrollbar.config(command=self.tree.xview)
        
        # 填充数据
        self.refresh_treeview()
    
    def refresh_treeview(self):
        """刷新Treeview数据"""
        # 清空现有数据
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        # 重新获取数据
        self.init_data()
        # 添加新数据
        data = sorted(self.manager.mod_list.values(), key=lambda x: (not x.is_activated, x.mod_name))
        for idx, mod in enumerate(data):
            status = "✅ 已激活" if mod.is_activated else "❌ 未激活"
            values = (mod.mod_name, mod.mod_desc or "无描述", status)
            
            # 为未记录mod添加特殊标记
            if mod.mod_name in self.unknown_list:
                tag = "unknown"
            elif mod.is_activated:
                tag = "activated"
            elif not mod.is_activated:
                tag = "deactivated"
            else:
                tag = "normal"
            
            item_id = self.tree.insert("", tk.END, values=values, tags=(tag,), iid=mod.mod_name)
        
        # 配置标签样式
        self.tree.tag_configure("unknown", background='#3a2a2a', foreground='#ff9800')
        self.tree.tag_configure("activated", background=self.colors['bg'], foreground='#4caf50')
        self.tree.tag_configure("deactivated", background=self.colors['bg'], foreground='#f44336')
        self.tree.tag_configure("normal", background=self.colors['bg'], foreground=self.colors['fg'])
        
        # 更新选择计数
        try:
            self.update_selection_info()
        except Exception as e:
            print("错误", f"更新选择信息失败: {e}")
    
    def on_selection_change(self, event=None):
        """选择改变时的回调"""
        self.update_selection_info()
    
    def update_selection_info(self):
        """更新选择信息显示"""
        selected_items = self.tree.selection()
        selected_count = len(selected_items)
        
        if selected_count > 0:
            # 统计选中Mod中已激活和未激活的数量
            activated_count = 0
            deactivated_count = 0
            
            for item in selected_items:
                mod = self.manager.mod_list[item]
                if mod.is_activated:
                    activated_count += 1
                else:
                    deactivated_count += 1
            
            info_text = f"已选择 {selected_count} 个 Mod | ✅ 已激活: {activated_count} | ❌ 未激活: {deactivated_count}"
            self.selection_label.config(text=info_text)
            
            # 启用/禁用批量操作按钮
            if deactivated_count > 0:
                self.batch_activate_btn.config(state="normal")
            else:
                self.batch_activate_btn.config(state="disabled")
            
            if activated_count > 0:
                self.batch_deactivate_btn.config(state="normal")
            else:
                self.batch_deactivate_btn.config(state="disabled")
        else:
            self.selection_label.config(text="未选择任何 Mod")
            self.batch_activate_btn.config(state="disabled")
            self.batch_deactivate_btn.config(state="disabled")
    
    def create_bottom_bar(self):
        """创建底部按钮栏"""
        bottom_frame = tk.Frame(self.root, bg=self.colors['bg'])
        bottom_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # 左侧按钮组
        left_frame = tk.Frame(bottom_frame, bg=self.colors['bg'])
        left_frame.pack(side=tk.LEFT)
        
        # 刷新按钮
        refresh_btn = ttk.Button(left_frame, text="🔄 刷新列表",
                                command=self.refresh_mod_list,
                                style="Custom.TButton")
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        # 全选按钮
        select_all_btn = ttk.Button(left_frame, text="✓ 全选",
                                   command=self.select_all,
                                   style="Custom.TButton")
        select_all_btn.pack(side=tk.LEFT, padx=5)
        
        # 取消全选按钮
        deselect_all_btn = ttk.Button(left_frame, text="✗ 取消全选",
                                     command=self.deselect_all,
                                     style="Custom.TButton")
        deselect_all_btn.pack(side=tk.LEFT, padx=5)
        
        # 分隔线
        separator = ttk.Separator(left_frame, orient=tk.VERTICAL)
        separator.pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        # 批量激活按钮
        self.batch_activate_btn = ttk.Button(left_frame, text="✅ 批量激活选中Mod",
                                            command=self.batch_activate_mods,
                                            style="Success.TButton",
                                            state="disabled")
        self.batch_activate_btn.pack(side=tk.LEFT, padx=5)
        
        # 批量停用按钮
        self.batch_deactivate_btn = ttk.Button(left_frame, text="❌ 批量停用选中Mod",
                                              command=self.batch_deactivate_mods,
                                              style="Danger.TButton",
                                              state="disabled")
        self.batch_deactivate_btn.pack(side=tk.LEFT, padx=5)
        
        # 批量编辑描述按钮
        batch_edit_btn = ttk.Button(left_frame, text="✏️ 批量编辑描述",
                                   command=self.batch_edit_descriptions,
                                   style="Batch.TButton")
        batch_edit_btn.pack(side=tk.LEFT, padx=5)
        
        # 从服务器获取最新 mod 列表按钮
        refresh_server_btn = ttk.Button(left_frame, text="🌐 获取最新 mod",
                                       command=self.refresh_mods_from_server,
                                       style="Custom.TButton")
        refresh_server_btn.pack(side=tk.LEFT, padx=5)
        
        # 右侧按钮组
        right_frame = tk.Frame(bottom_frame, bg=self.colors['bg'])
        right_frame.pack(side=tk.RIGHT)
        
        # 模组配置管理按钮
        config_btn = ttk.Button(right_frame, text="🗂️ 模组配置管理",
                       command=self.show_config_manager_window,
                       style="Custom.TButton")
        config_btn.pack(side=tk.RIGHT, padx=5)

        # 设置游戏路径按钮
        path_btn = ttk.Button(right_frame, text="📁 设置游戏路径",
                     command=self.show_game_path_dialog,
                     style="Custom.TButton")
        path_btn.pack(side=tk.RIGHT, padx=5)

        # 状态标签（右侧）
        self.status_label = ttk.Label(right_frame, text="就绪", style="Custom.TLabel")
        self.status_label.pack(side=tk.RIGHT, padx=10)
        
        # 底部信息栏
        info_frame = tk.Frame(self.root, bg=self.colors['bg'])
        info_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        # 选择信息标签
        self.selection_label = ttk.Label(info_frame, text="未选择任何 Mod", 
                                        style="Custom.TLabel")
        self.selection_label.pack(side=tk.LEFT)
    
    def select_all(self):
        """全选所有Mod"""
        all_items = self.tree.get_children()
        self.tree.selection_set(all_items)
        self.update_selection_info()
        self.update_status(f"已全选 {len(all_items)} 个Mod")
    
    def deselect_all(self):
        """取消全选"""
        self.tree.selection_remove(self.tree.selection())
        self.update_selection_info()
        self.update_status("已取消全选")
    
    def batch_activate_mods(self):
        """批量激活选中的Mod"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("警告", "请先选择要激活的Mod")
            return
        
        # 确认操作
        result = messagebox.askyesno("确认", f"确定要激活选中的 {len(selected_items)} 个Mod吗？")
        if not result:
            return
        
        success_count = 0
        failed_count = 0
        failed_mods = []
        
        for item in selected_items:
            try:
                mod = self.manager.mod_list[item]
                
                # 只激活未激活的Mod
                if not mod.is_activated:
                    self.manager.activate_mod(mod)
                    success_count += 1
                else:
                    # 已经激活的跳过
                    pass
            except Exception as e:
                failed_count += 1
                failed_mods.append(mod.mod_name)
        
        # 刷新显示
        self.refresh_treeview()
        
        # 显示结果
        if success_count > 0:
            self.update_status(f"✅ 成功激活 {success_count} 个Mod")
        
        if failed_count > 0:
            messagebox.showwarning("部分失败", 
                                 f"激活失败 ({failed_count}个):\n" + "\n".join(failed_mods))
        
        if success_count == 0 and failed_count == 0:
            self.update_status("所有选中的Mod都已激活")
    
    def batch_deactivate_mods(self):
        """批量停用选中的Mod"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("警告", "请先选择要停用的Mod")
            return
        
        # 确认操作
        result = messagebox.askyesno("确认", f"确定要停用选中的 {len(selected_items)} 个Mod吗？")
        if not result:
            return
        
        success_count = 0
        failed_count = 0
        failed_mods = []
        
        for item in selected_items:
            try:
                mod = self.manager.mod_list[item]
                
                # 只停用已激活的Mod
                if mod.is_activated:
                    self.manager.deactivate_mod(mod)
                    success_count += 1
                else:
                    # 已经停用的跳过
                    pass
            except Exception as e:
                failed_count += 1
                failed_mods.append(mod.mod_name)
        
        # 刷新显示
        self.refresh_treeview()
        
        # 显示结果
        if success_count > 0:
            self.update_status(f"❌ 成功停用 {success_count} 个Mod")
        
        if failed_count > 0:
            messagebox.showwarning("部分失败", 
                                 f"停用失败 ({failed_count}个):\n" + "\n".join(failed_mods))
        
        if success_count == 0 and failed_count == 0:
            self.update_status("所有选中的Mod都已停用")
    
    def batch_edit_descriptions(self):
        """批量编辑选中的Mod描述"""
        selected_items = self.tree.selection()
        if not selected_items:
            messagebox.showwarning("警告", "请先选择要编辑描述的Mod")
            return
        
        # 创建批量编辑对话框
        self.show_batch_edit_dialog(selected_items)
    
    def show_batch_edit_dialog(self, selected_items):
        """显示批量编辑描述对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title("批量编辑Mod描述")
        dialog.geometry("600x500")
        self.center_window(dialog, 600, 500)
        dialog.configure(bg=self.colors['bg'])
        
        # 居中显示
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 获取选中的Mod列表
        selected_mods = []
        for item in selected_items:
            mod = self.manager.mod_list[item]
            selected_mods.append(mod)
        
        # 说明文字
        info_label = ttk.Label(dialog, 
                              text=f"正在编辑 {len(selected_mods)} 个Mod的描述",
                              style="Header.TLabel")
        info_label.pack(pady=10)
        
        # 创建Notebook标签页
        notebook = ttk.Notebook(dialog)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 为每个Mod创建一个标签页
        text_widgets = {}
        for i, mod in enumerate(selected_mods):
            frame = ttk.Frame(notebook)
            notebook.add(frame, text=mod.mod_name[:20])
            
            # Mod信息
            info_text = f"Mod名称: {mod.mod_name}\n当前描述: {mod.mod_desc or '无描述'}"
            info_label = ttk.Label(frame, text=info_text, style="Custom.TLabel")
            info_label.pack(pady=5)
            
            # 分隔线
            separator = ttk.Separator(frame, orient=tk.HORIZONTAL)
            separator.pack(fill=tk.X, pady=5)
            
            # 编辑区域
            edit_label = ttk.Label(frame, text="新描述:", style="Custom.TLabel")
            edit_label.pack(anchor=tk.W, pady=(10, 5))
            
            text_area = scrolledtext.ScrolledText(frame, wrap=tk.WORD, height=10,
                                                  bg=self.colors['selected'],
                                                  fg=self.colors['fg'],
                                                  insertbackground=self.colors['fg'],
                                                  font=('微软雅黑', 9))
            text_area.pack(fill=tk.BOTH, expand=True, pady=5)
            text_area.insert("1.0", mod.mod_desc or "")
            
            text_widgets[mod] = text_area
        
        # 统一应用按钮
        def apply_all():
            for mod, text_widget in text_widgets.items():
                new_desc = text_widget.get("1.0", tk.END).strip()
                if new_desc == "":
                    new_desc = "无描述"
                self.manager.update_mod_desc(mod, new_desc)
            
            self.refresh_treeview()
            self.update_status(f"已批量更新 {len(selected_mods)} 个Mod的描述")
            dialog.destroy()
            messagebox.showinfo("完成", f"成功更新 {len(selected_mods)} 个Mod的描述")
        
        def cancel():
            dialog.destroy()
        
        # 按钮框架
        button_frame = tk.Frame(dialog, bg=self.colors['bg'])
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        apply_btn = tk.Button(button_frame, text="应用到所有选中Mod", command=apply_all,
                             bg=self.colors['success'], fg=self.colors['fg'],
                             font=('微软雅黑', 9), relief=tk.FLAT, cursor="hand2")
        apply_btn.pack(side=tk.RIGHT, padx=5)
        
        cancel_btn = tk.Button(button_frame, text="取消", command=cancel,
                              bg=self.colors['danger'], fg=self.colors['fg'],
                              font=('微软雅黑', 9), relief=tk.FLAT, cursor="hand2")
        cancel_btn.pack(side=tk.RIGHT, padx=5)
    
    def refresh_mod_list(self):
        """刷新Mod列表"""
        try:
            self.mod_amount, self.unknown_list = self.init_mod_list()
            self.refresh_treeview()
            self.update_status(f"已刷新，找到 {self.mod_amount} 个Mod")
        except Exception as e:
            messagebox.showerror("错误", f"刷新失败: {e}")
    
    def on_item_double_click(self, event):
        """双击表格项时编辑描述"""
        item = self.tree.selection()
        if not item:
            return
        
        item_id = item[0]
        mod = self.manager.mod_list[item_id]
        
        # 创建编辑对话框
        self.show_edit_description_dialog(mod, item_id)
    
    def show_edit_description_dialog(self, mod, mod_index):
        """显示编辑描述的对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title(f"编辑Mod描述 - {mod.mod_name}")
        dialog.geometry("500x300")
        self.center_window(dialog, 500, 300)
        dialog.configure(bg=self.colors['bg'])
        
        # 居中显示
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 内容
        label = ttk.Label(dialog, text=f"编辑 '{mod.mod_name}' 的描述:", style="Custom.TLabel")
        label.pack(pady=10)
        
        # 文本框
        text_area = scrolledtext.ScrolledText(dialog, wrap=tk.WORD, height=10,
                                              bg=self.colors['selected'],
                                              fg=self.colors['fg'],
                                              insertbackground=self.colors['fg'],
                                              font=('微软雅黑', 9))
        text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        text_area.insert("1.0", mod.mod_desc or "")
        
        # 按钮框架
        button_frame = tk.Frame(dialog, bg=self.colors['bg'])
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        def save_desc():
            new_desc = text_area.get("1.0", tk.END).strip()
            if new_desc == "":
                new_desc = "无描述"
            
            # 更新管理器
            self.manager.update_mod_desc(mod, new_desc)
            
            # 刷新显示
            self.refresh_treeview()
            self.update_status(f"已更新 '{mod.mod_name}' 的描述")
            dialog.destroy()
        
        def cancel():
            dialog.destroy()
        
        save_btn = tk.Button(button_frame, text="保存", command=save_desc,
                            bg=self.colors['success'], fg=self.colors['fg'],
                            font=('微软雅黑', 9), relief=tk.FLAT, cursor="hand2")
        save_btn.pack(side=tk.RIGHT, padx=5)
        
        cancel_btn = tk.Button(button_frame, text="取消", command=cancel,
                              bg=self.colors['danger'], fg=self.colors['fg'],
                              font=('微软雅黑', 9), relief=tk.FLAT, cursor="hand2")
        cancel_btn.pack(side=tk.RIGHT, padx=5)
    
    def show_game_path_dialog(self):
        """显示游戏路径设置对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title("设置游戏路径")
        dialog.geometry("600x200")
        self.center_window(dialog, 600, 200)
        dialog.configure(bg=self.colors['bg'])
        
        # 居中显示
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 说明文字
        label = ttk.Label(dialog, text="请选择包含 SlayTheSpire2.exe 的游戏根目录",
                         style="Custom.TLabel")
        label.pack(pady=20)
        
        # 路径输入框
        path_frame = tk.Frame(dialog, bg=self.colors['bg'])
        path_frame.pack(fill=tk.X, padx=20, pady=10)
        
        path_var = tk.StringVar()
        if self.manager.game_path:
            path_var.set(str(self.manager.game_path))
        
        path_entry = tk.Entry(path_frame, textvariable=path_var,
                             bg=self.colors['selected'],
                             fg=self.colors['fg'],
                             font=('微软雅黑', 9),
                             relief=tk.FLAT)
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        def browse_path():
            # 使用PowerShell打开文件夹选择对话框
            try:
                ps_script = '''
                Add-Type -AssemblyName System.Windows.Forms
                $folderBrowser = New-Object System.Windows.Forms.FolderBrowserDialog
                $folderBrowser.Description = "请选择游戏根目录"
                $folderBrowser.ShowDialog()
                $folderBrowser.SelectedPath
                '''
                result = subprocess.run(
                    ["powershell", "-Command", ps_script],
                    capture_output=True,
                    text=True
                )
                path = result.stdout.strip()
                if path and Path(path).exists():
                    path_var.set(path)
            except Exception as e:
                messagebox.showerror("错误", f"打开文件夹对话框失败: {e}")
        
        browse_btn = tk.Button(path_frame, text="浏览", command=browse_path,
                              bg=self.colors['button'], fg=self.colors['fg'],
                              font=('微软雅黑', 9), relief=tk.FLAT, cursor="hand2")
        browse_btn.pack(side=tk.RIGHT)
        
        # 按钮
        button_frame = tk.Frame(dialog, bg=self.colors['bg'])
        button_frame.pack(fill=tk.X, padx=20, pady=20)
        
        def save_path():
            selected_path = Path(path_var.get())
            if (selected_path / "SlayTheSpire2.exe").exists():
                self.manager.game_path = selected_path
                
                # 保存到配置文件
                config_path = Path('data') / Path('config.json')
                if config_path.exists():
                    config = json.load(open(config_path, 'r', encoding='utf-8'))
                    config['game_path'] = str(selected_path)
                    json.dump(config, open(config_path, 'w', encoding='utf-8'),
                             ensure_ascii=False, indent=4)
                
                self.manager.get_activated_mod_list()
                self.update_status(f"游戏路径已设置: {selected_path}")
                self.refresh_treeview()
                dialog.destroy()
            else:
                messagebox.showerror("错误", "未找到 SlayTheSpire2.exe，请重新选择")
        
        def cancel():
            dialog.destroy()
        
        save_btn = tk.Button(button_frame, text="保存", command=save_path,
                            bg=self.colors['success'], fg=self.colors['fg'],
                            font=('微软雅黑', 9), relief=tk.FLAT, cursor="hand2")
        save_btn.pack(side=tk.RIGHT, padx=5)
        
        cancel_btn = tk.Button(button_frame, text="取消", command=cancel,
                              bg=self.colors['danger'], fg=self.colors['fg'],
                              font=('微软雅黑', 9), relief=tk.FLAT, cursor="hand2")
        cancel_btn.pack(side=tk.RIGHT, padx=5)
    
    def update_status(self, message):
        """更新状态栏信息"""
        self.status_label.config(text=message)
        # 3秒后清除状态信息
        self.root.after(3000, lambda: self.status_label.config(text="就绪"))
    
    def on_closing(self):
        """窗口关闭时的处理"""
        if messagebox.askokcancel("退出", "确定要退出吗？"):
            self.root.destroy()


def main():
    root = tk.Tk()
    app = ModManagerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()