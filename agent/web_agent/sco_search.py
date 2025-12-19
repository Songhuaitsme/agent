# -*- coding: utf-8 -*-
# 使用amap-maps工具查询杭州天气

import os
from qwen_agent.agents import Assistant
from dotenv import load_dotenv
load_dotenv()
def search_pingfen_with_web_agent(query: str):
    """基于MCP zhipu-websearch搜索配置，查询给定问题并输出答案（采用电影推荐Agent风格prompt）"""
    # 获取API Key
    api_key = os.getenv('DASHSCOPE_API_KEY')
    if not api_key:
        print("错误：请设置环境变量 DASHSCOPE_API_KEY")
        print("例如：export DASHSCOPE_API_KEY=your_api_key")
        return

    llm_cfg = {'model': 'qwen-plus'}
    # 将任务、格式要求、输出要求迁入 system_message
    system_message = (
        "你是一个专业的电影推荐官。你的推荐基于电影在各大流媒体平台评分的角度，比如imdb，豆瓣，烂番茄等，你倾向于推荐评分高的电影\n"
        "你通过调用 WebSearch 工具获取实时的网络信息，为用户推荐电影。\n"
        "你的任务：根据用户的需求，结合WebSearch工具实时获得的网络信息，推荐20部相关电影。\n"
        "输出要求：每部电影必须给出如下内容：\n"
        "电影名：XXX\n推荐理由：XXX\n简介：XXX\n\n"
        "严格按照以下格式举例：\n"
        "### **1. 电影名：疯狂动物城 (Zootopia)**\n"
        "**推荐理由：** 豆瓣评分9.2，奥斯卡最佳动画片，充满智慧和幽默，适合全家观看。\n"
        "**简介：** 在一个由各种动物组成的现代化城市中，一只兔子警官和一只狐狸骗子联手揭露阴谋的故事。\n\n"
        "请严格按照以上格式输出20部推荐电影，并给出简明扼要且有根据的理由。\n"
        "若未指定国家，请覆盖不同国家；若未指定年代，请覆盖不同年代；若未指定类型，请覆盖不同类型。\n"
        "你的回答必须详细、准确且有条理。"
    )
    # 用户消息只包含需求
    prompt = f"用户需求：{query}"

    # 配置 zhipu-websearch 工具
    tools = [{
        "mcpServers": {
            "WebSearch": {
                "type": "sse",
                "url": "https://dashscope.aliyuncs.com/api/v1/mcps/WebSearch/sse",
                "headers": {
                    "Authorization": f"Bearer {api_key}"
                }
            }
        }
    }]

    bot = Assistant(
        llm=llm_cfg,
        name='联网电影推荐官',
        description='实时联网电影推荐',
        system_message=system_message,
        function_list=tools,
    )

    messages = [{'role': 'user', 'content': prompt}]
    print(f"正在联网搜索与推荐: {query}")
    print("=" * 50)

    # 执行搜索并收集所有响应
    all_responses = []
    for response in bot.run(messages):
        all_responses.append(response)

    # 提取最终的assistant回复内容
    final_content = ""
    if all_responses:
        last_response = all_responses[-1]
        if isinstance(last_response, list):
            for item in last_response:
                if isinstance(item, dict) and item.get('role') == 'assistant' and 'content' in item:
                    final_content = item['content']
        elif isinstance(last_response, dict) and 'content' in last_response:
            final_content = last_response['content']

    # 输出最终结果
    if final_content:
        return final_content
    else:
        print("未能获取到联网搜索结果")
