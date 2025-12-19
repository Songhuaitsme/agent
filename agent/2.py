# 测试 web_agent 是否正常工作
try:
    from web_agent.search_all import hybrid_movie_recommendation

    print("✅ web_agent 导入成功！")

    # 简单测试
    result = hybrid_movie_recommendation("科幻电影")
    print("✅ web_agent 功能正常！")
except ImportError as e:
    print(f"❌ 导入失败: {e}")
except Exception as e:
    print(f"❌ 功能测试失败: {e}")