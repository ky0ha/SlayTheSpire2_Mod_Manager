import fastapi
import json
import shutil
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi import HTTPException

BASE_DIR = Path(__file__).resolve().parent
app = fastapi.FastAPI()


@app.get("/api/slay_the_spire2/get_versions")
async def get_versions():
    version_file = BASE_DIR / "version.json"
    with open(version_file, "r", encoding="utf-8") as f:
        version_info = json.load(f)
        
    return version_info

@app.get("/api/slay_the_spire2/get_mods")
async def get_mods():
    mods_file = BASE_DIR / "mods_data.json"
    with open(mods_file, "r", encoding="utf-8") as f:
        mods_info = json.load(f)
        
    return mods_info

@app.get("/api/slay_the_spire2/get_mod/{mod_name}")
async def get_mod(mod_name: str):
    mods_file = BASE_DIR / "mods_data.json"
    with open(mods_file, "r", encoding="utf-8") as f:
        mods_info = json.load(f)

    if mod_name not in mods_info:
        # 未找到的时候返回 404 错误
        raise HTTPException(status_code=404, detail="Mod not found")
    
    mod_path = BASE_DIR / Path('ziped_mods') / f"{mod_name}.zip"
    print(mod_path, mod_path.exists())

    if not mod_path.exists():
        # 如果没有找到 zip 文件，尝试创建它
        mod_path = BASE_DIR / Path('Mods') / mod_name
        print(mod_path)
        if not mod_path.exists():
            # 如果 mod 文件夹也不存在，返回 404 错误
            raise HTTPException(status_code=404, detail="Mod not found")

        ziped_mod_path = BASE_DIR / "ziped_mods"
        ziped_mod_path.mkdir(parents=True, exist_ok=True)

        zip_path = ziped_mod_path / f"{mod_name}.zip"
        if not zip_path.exists():
            shutil.make_archive(str(zip_path.with_suffix("")), 'zip', root_dir=str(mod_path))

    ziped_mod_path = BASE_DIR / "ziped_mods"
    ziped_mod_path.mkdir(parents=True, exist_ok=True)

    zip_path = ziped_mod_path / f"{mod_name}.zip"

    return FileResponse(zip_path, media_type='application/zip', filename=f"{mod_name}.zip")


@app.get("/api/slay_the_spire2/get_new_manager/{version}")
async def get_new_manager(version: str):
    # 实现获取新管理器的逻辑
    mod_manager_archive_path = BASE_DIR / "versions" / f"mod_manager_{version}.zip"
    
    if mod_manager_archive_path.exists():
        return FileResponse(mod_manager_archive_path, media_type='application/zip', filename=f"mod_manager_{version}.zip")
    else:
        return {"error": "Mod manager not found"}


