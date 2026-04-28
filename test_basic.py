"""
基础功能测试脚本
用于验证系统各模块是否正常工作
"""
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))


def test_imports():
    """测试所有模块是否可以正常导入"""
    print("测试1: 模块导入...")
    
    try:
        from config import config, init_config
        print("  ✅ config 模块")
        
        from models import NovelState, Character, WorldSetting
        print("  ✅ models 模块")
        
        from storage import save_novel_state, load_novel_state
        print("  ✅ storage 模块")
        
        from llm_client import LLMClient
        print("  ✅ llm_client 模块")
        
        from prompt_engine import PromptEngine
        print("  ✅ prompt_engine 模块")
        
        from business import NovelBusiness
        print("  ✅ business 模块")
        
        from logger_config import setup_logging
        print("  ✅ logger_config 模块")
        
        return True
    except Exception as e:
        print(f"  ❌ 导入失败: {e}")
        return False


def test_config():
    """测试配置加载"""
    print("\n测试2: 配置加载...")
    
    try:
        from config import init_config, config
        
        cfg = init_config()
        print(f"  ✅ 配置加载成功")
        print(f"     - Provider: {cfg.llm_provider}")
        print(f"     - Model: {cfg.llm_model}")
        print(f"     - Temperature: {cfg.llm_temperature}")
        
        # 检查目录
        print(f"  ✅ 数据目录: {cfg.data_dir.exists()}")
        print(f"  ✅ Prompts目录: {cfg.prompts_dir.exists()}")
        
        return True
    except Exception as e:
        print(f"  ❌ 配置测试失败: {e}")
        return False


def test_models():
    """测试数据模型"""
    print("\n测试3: 数据模型...")
    
    try:
        from models import Character, WorldSetting, Chapter
        
        # 创建测试人物
        char = Character(
            name="测试角色",
            role="主角",
            appearance="测试外貌",
            personality=["勇敢", "聪明"],
            background="测试背景"
        )
        print(f"  ✅ 人物模型: {char.name}")
        
        # 创建测试世界观
        world = WorldSetting(
            genre="玄幻",
            theme="修炼",
            background="测试世界背景"
        )
        print(f"  ✅ 世界观模型: {world.genre}")
        
        return True
    except Exception as e:
        print(f"  ❌ 模型测试失败: {e}")
        return False


def test_prompt_templates():
    """测试Prompt模板是否存在"""
    print("\n测试4: Prompt模板...")
    
    templates = [
        "prompts/system/base_system.md",
        "prompts/outline/world_building.md",
        "prompts/outline/chapter_outline.md",
        "prompts/character/character_creation.md",
        "prompts/chapter/chapter_write.md",
        "prompts/chapter/chapter_revise.md",
        "prompts/chapter/title_generation.md",
        "prompts/consistency/consistency_check.md",
    ]
    
    all_exist = True
    for template in templates:
        path = Path(template)
        if path.exists():
            print(f"  ✅ {path.name}")
        else:
            print(f"  ❌ {path.name} 不存在")
            all_exist = False
    
    return all_exist


def test_prompt_engine():
    """测试Prompt渲染引擎"""
    print("\n测试5: Prompt渲染...")
    
    try:
        from prompt_engine import PromptEngine
        
        engine = PromptEngine()
        
        # 测试系统Prompt渲染
        system_prompt = engine.render_system_prompt()
        if system_prompt and len(system_prompt) > 0:
            print(f"  ✅ 系统Prompt渲染成功 ({len(system_prompt)}字)")
        
        # 测试世界观Prompt渲染
        world_prompt = engine.render_world_building_prompt(
            genre="玄幻",
            theme="修炼",
            user_settings="测试设定"
        )
        if world_prompt and len(world_prompt) > 0:
            print(f"  ✅ 世界观Prompt渲染成功 ({len(world_prompt)}字)")
        
        return True
    except Exception as e:
        print(f"  ❌ Prompt渲染测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_storage():
    """测试数据存储"""
    print("\n测试6: 数据存储...")
    
    try:
        from models import NovelState
        from storage import save_novel_state, load_novel_state
        from pathlib import Path
        
        # 创建测试小说状态
        novel = NovelState(
            genre="测试题材",
            theme="测试主题",
            total_chapters_planned=10
        )
        
        # 保存
        save_path = save_novel_state(novel)
        print(f"  ✅ 保存成功: {save_path}")
        
        # 加载
        loaded = load_novel_state()
        if loaded:
            print(f"  ✅ 加载成功: {loaded.genre}")
            
            # 清理测试文件
            if save_path.exists():
                save_path.unlink()
                print(f"  ✅ 清理测试文件")
        
        return True
    except Exception as e:
        print(f"  ❌ 存储测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """运行所有测试"""
    print("=" * 50)
    print("自动化网文写作系统 - 基础功能测试")
    print("=" * 50)
    
    tests = [
        ("模块导入", test_imports),
        ("配置加载", test_config),
        ("数据模型", test_models),
        ("Prompt模板", test_prompt_templates),
        ("Prompt渲染", test_prompt_engine),
        ("数据存储", test_storage),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} 测试异常: {e}")
            results.append((name, False))
    
    # 汇总结果
    print("\n" + "=" * 50)
    print("测试结果汇总")
    print("=" * 50)
    
    passed = sum(1 for _, r in results if r)
    total = len(results)
    
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status} - {name}")
    
    print("\n" + "=" * 50)
    print(f"总计: {passed}/{total} 通过")
    print("=" * 50)
    
    if passed == total:
        print("\n🎉 所有测试通过！系统可以正常使用。")
        return 0
    else:
        print(f"\n⚠️  有 {total - passed} 个测试失败，请检查问题。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
