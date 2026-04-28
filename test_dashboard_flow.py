"""
测试仪表板跳转和小说详情加载
"""
import requests
import json

BASE_URL = "http://localhost:8000"

print("=" * 60)
print("仪表板跳转流程测试")
print("=" * 60)

# 步骤1: 获取小说列表（模拟仪表板加载）
print("\n步骤1: 获取小说列表...")
response = requests.get(f"{BASE_URL}/api/novels/")
print(f"状态码: {response.status_code}")

data = response.json()
novels = data.get('data', data) if isinstance(data, dict) else data

if novels and len(novels) > 0:
    first_novel = novels[0]
    novel_id = first_novel.get('id')
    print(f"✅ 成功获取小说列表，共 {len(novels)} 部")
    print(f"第一部小说: {first_novel.get('title')}")
    print(f"小说ID: {novel_id}")
    
    # 步骤2: 获取单个小说详情（模拟点击跳转）
    print(f"\n步骤2: 获取小说详情 (ID: {novel_id})...")
    response = requests.get(f"{BASE_URL}/api/novels/{novel_id}")
    print(f"状态码: {response.status_code}")
    
    detail_data = response.json()
    print(f"响应格式: {list(detail_data.keys())}")
    
    # 验证响应格式
    if 'data' in detail_data:
        novel_detail = detail_data['data']
        print(f"✅ 小说详情加载成功")
        print(f"标题: {novel_detail.get('title')}")
        print(f"类型: {novel_detail.get('genre')}")
        
        # 验证多类型
        genre_str = novel_detail.get('genre', '')
        genre_list = [g.strip() for g in genre_str.split(',') if g.strip()]
        print(f"类型数量: {len(genre_list)}")
        print(f"类型列表: {genre_list[:5]}...")
    else:
        print("❌ 响应格式错误，缺少data字段")
        print(f"完整响应: {json.dumps(detail_data, ensure_ascii=False)[:200]}")
    
    # 步骤3: 获取章节列表
    print(f"\n步骤3: 获取章节列表...")
    response = requests.get(f"{BASE_URL}/api/chapters/", params={"novel_id": novel_id})
    print(f"状态码: {response.status_code}")
    
    chapters_data = response.json()
    chapters = chapters_data.get('data', chapters_data) if isinstance(chapters_data, dict) else chapters_data
    print(f"✅ 章节数据: {len(chapters) if chapters else 0} 章")
    
    # 步骤4: 获取角色列表
    print(f"\n步骤4: 获取角色列表...")
    response = requests.get(f"{BASE_URL}/api/characters/", params={"novel_id": novel_id})
    print(f"状态码: {response.status_code}")
    
    chars_data = response.json()
    characters = chars_data.get('data', chars_data) if isinstance(chars_data, dict) else chars_data
    print(f"✅ 角色数据: {len(characters) if characters else 0} 个")
    
else:
    print(" 没有小说数据，请先创建小说")

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
