import sqlite3
import json

from pathlib import Path

def exec_query(sql, *args):
    conn = sqlite3.connect(Path('mod_manager') / 'data' / 'mod_list.db')
    cursor = conn.cursor()
    cursor.execute(sql, args)
    desc = cursor.description
    rows = cursor.fetchall()
    conn.close()
    
    return list(map(lambda x: dict(zip([col[0] for col in desc], x)), rows))

sql = "SELECT * FROM mod_list"
data = exec_query(sql)

write_down_data = {}
for item in data:
    write_down_data[item['mod_name']] = item

with open("mods_data.json", "w", encoding="utf-8") as f:
    f.write(json.dumps(write_down_data, ensure_ascii=False, indent=4))