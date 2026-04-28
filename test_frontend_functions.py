"""
前端功能自动化测试脚本
测试所有页面的按钮功能和数据流
"""
import requests
import json
from colorama import Fore, Style, init

init(autoreset=True)

BASE_URL = "http://localhost:8000"

def print_header(text):
    print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{text}{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")

def print_success(text):
    print(f"{Fore.GREEN}✅ {text}{Style.RESET_ALL}")

def print_error(text):
    print(f"{Fore.RED}❌ {text}{Style.RESET_ALL}")

def print_warning(text):
    print(f"{Fore.YELLOW}⚠️  {text}{Style.RESET_ALL}")

def print_info(text):
    print(f"{Fore.BLUE}ℹ️  {text}{Style.RESET_ALL}")

def test_api_endpoint(method, endpoint, data=None, expected_status=200):
    """测试API端点"""
    url = f"{BASE_URL}{endpoint}"
    try:
        if method == "GET":
            response = requests.get(url)
        elif method == "POST":
            response = requests.post(url, json=data)
        elif method == "PUT":
            response = requests.put(url, json=data)
        elif method == "DELETE":
            response = requests.delete(url)
        
        if response.status_code == expected_status:
            print_success(f"{method} {endpoint} - {response.status_code}")
            return True, response
        else:
            print_error(f"{method} {endpoint} - {response.status_code} (期望 {expected_status})")
            print_error(f"响应: {response.text[:200]}")
            return False, response
    except Exception as e:
        print_error(f"{method} {endpoint} - 异常: {str(e)}")
        return False, None

def main():
    print_header("🧪 前端功能自动化测试")
    
    # 1. 测试小说管理API
    print_header("1. 小说管理 API 测试")
    
    # 创建测试小说
    success, response = test_api_endpoint(
        "POST", "/api/novels/",
        {"title": "测试小说", "author": "测试作者", "genre": "romance"}
    )
    
    if success and response:
        novel_data = response.json()
        novel_id = novel_data.get('id') or novel_data.get('data', {}).get('id')
        print_info(f"创建的小说ID: {novel_id}")
        
        # 获取小说列表
        success, response = test_api_endpoint("GET", "/api/novels/")
        if success and response:
            data = response.json()
            novels = data.get('data') if isinstance(data, dict) else data
            print_info(f"小说数量: {len(novels) if novels else 0}")
            
            # 检查是否包含刚创建的小说
            if novels:
                found = any(n.get('id') == novel_id or n.get('title') == '测试小说' for n in novels)
                if found:
                    print_success("新创建的小说在列表中可见")
                else:
                    print_error("新创建的小说不在列表中！")
                    print_warning("可能的问题: API响应格式不一致或数据未正确保存")
    
    # 2. 测试章节API
    print_header("2. 章节 API 测试")
    test_api_endpoint("GET", "/api/chapters/?novel_id=all")
    
    # 3. 测试角色API（需要novel_id参数）
    print_header("3. 角色 API 测试")
    test_api_endpoint("GET", "/api/characters/?novel_id=all")
    
    # 4. 测试参考数据库API
    print_header("4. 参考数据库 API 测试")
    test_api_endpoint("GET", "/api/references/")
    
    # 5. 测试示例导入API
    print_header("5. 示例导入 API 测试")
    test_api_endpoint("POST", "/api/examples/import")
    
    # 6. 测试数据库备份API
    print_header("6. 数据库管理 API 测试")
    test_api_endpoint("GET", "/api/database/info")
    test_api_endpoint("GET", "/api/database/backups")
    
    # 7. 测试AI配置API
    print_header("7. AI 配置 API 测试")
    test_api_endpoint("POST", "/api/custom-api/test-connection", {
        "api_key": "test",
        "base_url": "https://api.minimaxi.com/v1",
        "model": "MiniMax-M2.7"
    }, expected_status=200)  # 可能会失败，但应该返回错误信息
    
    # 8. 测试健康检查
    print_header("8. 系统健康检查")
    test_api_endpoint("GET", "/health")
    
    print_header("📊 测试总结")
    print_info("请检查以上测试结果")
    print_info("如果看到红色❌错误，说明对应的功能有问题")
    print_info("\n常见问题:")
    print_info("1. API返回404: 路由未注册或路径错误")
    print_info("2. API返回500: 后端代码有bug")
    print_info("3. 数据不一致: API响应格式问题")
    print_info("4. 前端看不到数据: 前端解析响应数据的逻辑有误")

if __name__ == "__main__":
    main()
