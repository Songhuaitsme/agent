import os
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.edge.options import Options
from dashscope import MultiModalConversation  # 可能用不到，但保持兼容
from langchain.tools import Tool
from langchain.agents import initialize_agent, AgentType
from langchain_community.llms import Tongyi
from pc_agent.ana_pic import analyze_images_with_tongyi
from pc_agent.sea_pic import search_and_download_images

# =================== 环境初始化 ===================
load_dotenv()
import dashscope
dashscope.api_key = os.getenv("DASHSCOPE_API_KEY")
openai_api_key = dashscope.api_key

# ========== 全局配置 ==========
SEARCH_ENGINE = "https://www.bing.com/images/search?q={query}+movie+poster"
SAVE_DIR = "movie_posters"
os.makedirs(SAVE_DIR, exist_ok=True)
N_IMAGES = 5  # 下载图片数

# ========== Agent组件初始化（仅初始化一次） ==========
_edge_driver = None
_agent = None

def get_driver():
    # 单例模式，确保driver只初始化/存在一次
    global _edge_driver
    if _edge_driver is not None:
        return _edge_driver
    edge_options = Options()
    edge_options.add_argument("--disable-gpu")
    edge_options.add_argument("--no-sandbox")
    edge_options.add_argument("--disable-dev-shm-usage")
    edge_options.add_argument("--window-size=1920,1080")
    _edge_driver = webdriver.Edge(options=edge_options)
    return _edge_driver

def _search_tool_func(query: str):
    # 在sea_pic中已经使用了driver，直接调用即可
    return search_and_download_images(query)

def _analyze_tool_func(movie_name: str):
    paths = search_and_download_images(movie_name)
    return analyze_images_with_tongyi(paths)

def get_movie_poster_agent():
    """
    返回可调用的LangChain Agent对象（已配置好工具和LLM）。
    """
    global _agent
    if _agent is not None:
        return _agent
    search_tool = Tool(
        name="SearchMoviePosters",
        func=_search_tool_func,
        description="根据电影名搜索并下载海报图片。输入：电影名。输出：图片路径列表。"
    )
    analyze_tool = Tool(
        name="AnalyzeMoviePosters",
        func=_analyze_tool_func,
        description="分析指定电影的海报，输出图像内容和风格分析。输入：电影名。"
    )
    llm = Tongyi(model="qwen-plus", dashscope_api_key=openai_api_key)
    _agent = initialize_agent(
        tools=[search_tool, analyze_tool],
        llm=llm,
        agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True
    )
    return _agent

def analyze_movie_posters(movie_name: str):
    """
    外部可直接调用：给定电影名，自动下载/搜索海报，并调用Agent分析，返回分析结果。
    """
    agent = get_movie_poster_agent()
    prompt = f"请分析电影《{movie_name}》的海报内容。"
    return agent.run(prompt)

def shutdown_driver():
    """
    释放Edge driver资源。用在主进程退出前。
    """
    global _edge_driver
    if _edge_driver is not None:
        try:
            _edge_driver.quit()
        except Exception:
            pass
        _edge_driver = None

# 便于外部直接调用的API
__all__ = [
    "get_movie_poster_agent",
    "analyze_movie_posters",
    "shutdown_driver",
]

