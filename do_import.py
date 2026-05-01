import requests
import json
import time

print("=" * 50)
print("  天章云锦 - 参考小说批量导入")
print("=" * 50)

directory = r"D:\迅雷云盘\1216"
print(f"\n目标目录: {directory}")
print("正在导入（不自动分析，导入后再批量分析）...\n")

start = time.time()

try:
    resp = requests.post(
        "http://localhost:8000/api/references/import-directory",
        json={
            "directory": directory,
            "recursive": True,
            "auto_analyze": False,
            "max_files": 10000
        },
        timeout=600
    )

    elapsed = time.time() - start
    data = resp.json()

    if data.get("success"):
        result = data["data"]
        print(f"✅ 导入完成！耗时 {elapsed:.1f} 秒")
        print(f"   导入: {result['imported']} 部")
        print(f"   跳过: {result['skipped']} 部（重复或内容太少）")
        print(f"   失败: {result['failed']} 部")
        print(f"   扫描到: {result['total_found']} 个文件")
        if result.get('errors'):
            print(f"\n⚠️ 部分错误:")
            for err in result['errors'][:5]:
                print(f"   - {err}")
    else:
        print(f"❌ 导入失败: {data}")

except requests.exceptions.ConnectionError:
    print("❌ 无法连接服务，请先启动 start_web.bat")
except Exception as e:
    print(f"❌ 错误: {e}")

print(f"\n请在浏览器查看: http://localhost:8000")
input("\n按回车退出...")
