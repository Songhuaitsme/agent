import os
from openai import OpenAI
# from zai import ZhipuAiClient
from zhipuai import ZhipuAI  # 替代原来的 ZhipuAiClient
from langchain_community.tools import DuckDuckGoSearchRun
from langchain.agents import initialize_agent, Tool, AgentType
from langchain_community.chat_models import ChatOpenAI
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
import re
from datetime import datetime
from web_agent.pul_search import search_renqi_with_web_agent
from web_agent.sco_search import search_pingfen_with_web_agent
load_dotenv()
search = DuckDuckGoSearchRun()
from qwen_agent.agents import Assistant


def call_redu(user_requirement):
    """直接调用基于实时热度的推荐Agent"""
    # 这里只用调用已有的search_renqi_with_web_agent即可
    # 忽略search_results参数
    return search_renqi_with_web_agent(user_requirement)

def call_pingfen(user_requirement):
    """直接调用基于评分的推荐Agent"""
    # 这里只用调用已有的search_pingfen_with_web_agent即可
    # 忽略search_results参数
    return search_pingfen_with_web_agent(user_requirement)


def get_top_similar_movies(all_movies, user_requirement, topk=20, save_path=None):
    """用BERT+FAISS筛选前K个最相关电影，并保存详细相似度信息"""
    model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
    movie_texts = [m['title'] + (m.get("desc","") or "") + (m.get("reason","") or "") for m in all_movies]
    user_emb = model.encode([user_requirement])[0]
    movie_embs = model.encode(movie_texts)
    dim = movie_embs.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(np.array(movie_embs).astype('float32'))
    D, I = index.search(np.array([user_emb]).astype('float32'), len(all_movies))
    D = D[0]  # 距离
    I = I[0]  # index
    sorted_movies = []
    for idx, dist in zip(I, D):
        movie = dict(all_movies[idx])  # 深拷贝
        movie['similarity'] = float(-dist)  # FAISS距离负号更高代表相关性强
        sorted_movies.append(movie)
    # 只保留前topk个
    top_movies = sorted_movies[:topk]
    # 如果需要保存相似度信息到文件
    if save_path is not None:
        with open(save_path, "w", encoding="utf-8") as f:
            for i, m in enumerate(top_movies, 1):
                f.write(f"{i}. {m['title']}\n")
                f.write(f"    推荐理由：{m.get('reason', '')}\n")
                f.write(f"    简介：{m.get('desc', '')}\n")
                f.write(f"    相似度：{m['similarity']}\n")
                f.write("-" * 40 + "\n")
    return top_movies
def tongyi_agent_recommendation(top_movies, user_requirement):
    """
    基于MCP zhipu-websearch，根据user_requirement和top_movies结合网络搜索，
    最终只推荐最好的5部电影，并输出推荐理由/简介。
    """

    api_key = os.getenv('DASHSCOPE_API_KEY')
    llm_cfg = {'model': 'qwen-plus'}

    # 构建候选电影列表内容
    movie_list_text = ""
    for idx, m in enumerate(top_movies, 1):
        movie_list_text += (
            f"{idx}. 电影名：{m['title']}\n"
            f"推荐理由：{m.get('reason','')}\n"
            f"简介：{m.get('desc','')}\n\n"
        )

    # 新的system_message，指明只推荐5部并结合网络搜索
    system_message = (
        "你是一个专业的电影推荐官。\n"
        "你倾向于推荐评分高，口碑好且大家都爱看，票房热度也高的电影。\n"
        "请严格从如下候选列表（由系统根据用户需求初筛的电影）中，"
        "结合WebSearch工具实时获得的网络信息，挑出5部最值得推荐的电影。\n"
        "你必须结合最新的评分与点评等网络信息进行判断。\n"
        "输出要求：每部电影必须给出如下内容：\n"
        "电影名：XXX\n推荐理由：XXX\n简介：XXX\n\n"
        "严格按照以下格式举例：\n"
        "### **1. 电影名：疯狂动物城 (Zootopia)**\n"
        "**推荐理由：** 豆瓣评分9.2，奥斯卡最佳动画片，充满智慧和幽默，适合全家观看。\n"
        "**简介：** 在一个由各种动物组成的现代化城市中，一只兔子警官和一只狐狸骗子联手揭露阴谋的故事。\n\n"
        "请只输出5部最终推荐的电影，且必须基于候选列表和网络实时信息给出明确、具体的推荐理由和简介。"
    )

    # prompt包含用户需求和候选电影
    prompt = (
        f"用户需求：{user_requirement}\n"
        f"候选电影列表（共{len(top_movies)}部）：\n"
        f"{movie_list_text}\n"
        f"请结合网络最新评分和点评信息，从中挑选五部最推荐的电影，以上面示例格式输出。"
    )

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
        description='结合实时评分与口碑数据，智能筛选最值得看的5部电影',
        system_message=system_message,
        function_list=tools,
    )

    messages = [{'role': 'user', 'content': prompt}]
    print(f"正在联网搜索并智能筛选最优电影（共{len(top_movies)}部候选）：")
    print("=" * 50)

    all_responses = []
    for response in bot.run(messages):
        all_responses.append(response)

    final_content = ""
    if all_responses:
        last_response = all_responses[-1]
        if isinstance(last_response, list):
            for item in last_response:
                if isinstance(item, dict) and item.get('role') == 'assistant' and 'content' in item:
                    final_content = item['content']
        elif isinstance(last_response, dict) and 'content' in last_response:
            final_content = last_response['content']

    if final_content:
        print(final_content)
        return final_content
    else:
        print("未能获取到联网搜索结果")
        return None


def hybrid_movie_recommendation(user_requirement, save_report_dir="movie_report_output"):
    """
    混元+质谱API返回100电影，BERT+FAISS选前20，通义Agent最终推荐
    并把每个模型的原始报告以及相似度top20信息保存到输出目录
    """
    # 输出文件夹创建
    os.makedirs(save_report_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    redu_raw = call_redu(user_requirement)
    # print(zhishu_raw)
    pingfen_raw = call_pingfen(user_requirement)
    # print(hunyuan_raw)
    # 保存原始模型报告
    redu_path = os.path.join(save_report_dir, f"redu_report_{timestamp}.txt")
    pingfen_path = os.path.join(save_report_dir, f"pingfen_report_{timestamp}.txt")
    with open(redu_path, "w", encoding="utf-8") as f:
        f.write(redu_raw)
    with open(pingfen_path, "w", encoding="utf-8") as f:
        f.write(pingfen_raw)
    def parse_movies(raw_text):
        import re
        movies = []
        # 兼容两种格式的正则
        pattern = re.compile(
            r"(?:^|\n)#+\s*\**\d+\.\s*电影名：(.+?)\**\s*[\r\n]+"
            r"((?:[\s\S]*?)(?=^###|\Z))",  # 捕获本部电影到下一个标题前的所有内容
            re.MULTILINE
        )

        # 推荐理由、简介正则，适配两种文件格式
        reason_patterns = [
            re.compile(r"推荐理由[：:] ?(.+?)[\r\n]+"),
            re.compile(r"\*\*推荐理由：\*\* ?(.+?)[\r\n]+"),
        ]
        desc_patterns = [
            re.compile(r"简介[：:] ?(.+?)[\r\n]+"),
            re.compile(r"\*\*简介：\*\* ?(.+?)[\r\n]+"),
        ]

        for match in pattern.finditer(raw_text):
            title = match.group(1).strip(' \n\r*')
            segment = match.group(2)
            # 推荐理由
            reason = ""
            for rp in reason_patterns:
                m_r = rp.search(segment)
                if m_r:
                    reason = m_r.group(1).strip()
                    break
            # 简介
            desc = ""
            for dp in desc_patterns:
                m_d = dp.search(segment)
                if m_d:
                    desc = m_d.group(1).strip()
                    break
            movies.append({"title": title, "reason": reason, "desc": desc})
        return movies

    zhishu_list = parse_movies(redu_raw)
    hunyuan_list = parse_movies(pingfen_raw)
    # print(zhishu_list)
    # print(hunyuan_list)
    # 标题去重，首遇优先
    seen = set()
    all_movies = []
    for m in zhishu_list + hunyuan_list:
        norm = re.sub(r'\s+', '', m['title']).lower()
        if norm not in seen:
            seen.add(norm)
            all_movies.append(m)
    all_movies = all_movies[:100]
    # print(all_movies[:5])
    # 保存前20相似度计算
    similarity_path = os.path.join(save_report_dir, f"top20_similarity_{timestamp}.txt")
    top_movies = get_top_similar_movies(all_movies, user_requirement, topk=20, save_path=similarity_path)
    result = tongyi_agent_recommendation(top_movies, user_requirement)
    # 保存最终榜单
    final_rank_path = os.path.join(save_report_dir, f"final_recommendation_{timestamp}.txt")
    with open(final_rank_path, "w", encoding="utf-8") as f:
        f.write(result)
    return result

__all__ = [
    "hybrid_movie_recommendation",
]

if __name__ == "__main__":
    # 简单测试
    user_requirement = "中国喜剧电影,沈腾，周星驰"
    result = hybrid_movie_recommendation(user_requirement)
    print("最终推荐结果：\n", result)

