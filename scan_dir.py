from pathlib import Path

p = Path(r'D:\迅雷云盘\1216')
exts = {}
count = 0
total_size = 0

for f in p.rglob('*'):
    if f.is_file():
        e = f.suffix.lower()
        exts[e] = exts.get(e, 0) + 1
        count += 1
        try:
            total_size += f.stat().st_size
        except:
            pass

print(f'总文件数: {count}')
print(f'总大小: {total_size / 1024 / 1024 / 1024:.1f} GB')
print()
for e, c in sorted(exts.items(), key=lambda x: -x[1]):
    name = e or '无扩展名'
    print(f'  {name}: {c}个')
