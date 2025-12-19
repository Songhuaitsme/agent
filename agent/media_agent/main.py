import os
from typing import List, Dict, Optional
from langchain.agents import AgentExecutor, create_react_agent
from langchain.tools import Tool
from langchain_community.llms import Tongyi
from langchain.prompts import PromptTemplate
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.vectorstores import Chroma
from langchain.docstore.document import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_core.runnables.utils import Output

from media_agent.unified_scraper import scrape_all
from media_agent.browser_manager import close_browser
from media_agent.tools import search_character_clips, search_plot_clips, search_visual_clips

# 设置通义千问API密钥（需按需修改或通过环境变量外部设置）
os.environ.setdefault("DASHSCOPE_API_KEY", "sk-2078771cf36440aea49d0543be5bc1c6")

class MovieVectorStore:
    """电影信息向量存储，可以被外部直接调用"""

    def __init__(self, persist_directory: str = "./chroma_db"):
        self.persist_directory = persist_directory
        self.embeddings = DashScopeEmbeddings(
            model="text-embedding-v1",
            dashscope_api_key=os.environ["DASHSCOPE_API_KEY"]
        )
        self.vectorstore: Optional[Chroma] = None
        
        # 配置文本分割器：500字符切片，50字符重叠
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=300,
            chunk_overlap=30,
            length_function=len,
            separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]
        )

        if os.path.exists(self.persist_directory):
            self.vectorstore = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embeddings
            )

    def create_documents(self, movie_data: Dict) -> List[Document]:
        """将单个爬取的数据转换为Document对象并进行文本切片"""
        docs = []
        movie_name = movie_data.get("keyword", "")

        # 豆瓣信息切片
        if movie_data.get("douban"):
            content = f"电影名称: {movie_name}\n来源: 豆瓣\n{movie_data['douban']}"
            chunks = self.text_splitter.split_text(content)
            for i, chunk in enumerate(chunks):
                docs.append(Document(
                    page_content=chunk,
                    metadata={
                        "movie": movie_name,
                        "source": "douban",
                        "type": "overview",
                        "chunk_index": i,
                        "total_chunks": len(chunks)
                    }
                ))
        # 小红书信息切片
        for idx, xhs_item in enumerate(movie_data.get("xiaohongshu", [])):
            content = f"电影名称: {movie_name}\n来源: 小红书\nURL: {xhs_item.get('url')}\n内容:\n{xhs_item.get('content')}"
            chunks = self.text_splitter.split_text(content)
            for i, chunk in enumerate(chunks):
                docs.append(Document(
                    page_content=chunk,
                    metadata={
                        "movie": movie_name,
                        "source": "xiaohongshu",
                        "url": xhs_item.get("url"),
                        "type": "review",
                        "item_index": idx,
                        "chunk_index": i,
                        "total_chunks": len(chunks)
                    }
                ))
        # 知乎信息切片
        for idx, zhihu_item in enumerate(movie_data.get("zhihu", [])):
            content = f"电影名称: {movie_name}\n来源: 知乎\nURL: {zhihu_item.get('url')}\n内容:\n{zhihu_item.get('content')}"
            chunks = self.text_splitter.split_text(content)
            for i, chunk in enumerate(chunks):
                docs.append(Document(
                    page_content=chunk,
                    metadata={
                        "movie": movie_name,
                        "source": "zhihu",
                        "url": zhihu_item.get("url"),
                        "type": "analysis",
                        "item_index": idx,
                        "chunk_index": i,
                        "total_chunks": len(chunks)
                    }
                ))
        return docs

    def add_to_vectorstore(self, movie_data: Dict):
        """爬取到的单部电影入库，将自动写入/更新持久化vectorstore。可以多次调用。"""
        docs = self.create_documents(movie_data)
        if not docs:
            print(f"⚠️  {movie_data.get('keyword', '未知')} 没有可存储的内容")
            return
        
        print(f"📝 生成 {len(docs)} 个文档切片")
        if os.path.exists(self.persist_directory) and self.vectorstore:
            self.vectorstore.add_documents(docs)
            print(f"✓ 已添加到现有向量数据库")
        else:
            self.vectorstore = Chroma.from_documents(
                documents=docs,
                embedding=self.embeddings,
                persist_directory=self.persist_directory
            )
            print(f"✓ 创建新的向量数据库")

    def load_vectorstore(self):
        """确保已载入persist_vectorstore，返回Chroma实例"""
        if os.path.exists(self.persist_directory):
            self.vectorstore = Chroma(
                persist_directory=self.persist_directory,
                embedding_function=self.embeddings
            )
            return self.vectorstore
        else:
            raise FileNotFoundError(f"向量数据库不存在: {self.persist_directory}")

class MovieRecommendationAgent:
    """电影推荐Agent。可直接实例化并调用query获得答案。"""

    def __init__(self, vectorstore: Chroma):
        """
        初始化 Agent
        
        Args:
            vectorstore: Chroma 向量数据库对象（不是 MovieVectorStore）
        """
        self.vectorstore = vectorstore  # 这是一个 Chroma 对象
        self.llm = Tongyi(
            temperature=0.7,
            model_name="qwen-turbo"
        )

        # 🔧 关键修复：self.vectorstore 已经是 Chroma 对象，直接传递
        # tools.py 中的函数签名应该是: func(chroma_obj, query)
        self.tools = [
            Tool(
                name="search_plot_clips",
                func=lambda q: search_plot_clips(self.vectorstore, q),
                description="查找并返回有关电影故事情节、剧本与结构等方面的评论片段。输入示例：电影名或关键词"
            ),
            Tool(
                name="search_character_clips",
                func=lambda q: search_character_clips(self.vectorstore, q),
                description="查找并返回有关电影人物塑造、角色表演等方面的评论片段。输入示例：电影名或关键词"
            ),
            Tool(
                name="search_visual_clips",
                func=lambda q: search_visual_clips(self.vectorstore, q),
                description="查找并返回有关电影视觉风格、摄影、美术等方面的评论片段。输入示例：电影名或关键词"
            )
        ]
        self.agent_executor = self._create_agent()

    def _create_agent(self):
        template = """
你是一名专业的电影评论专家和推荐助手。你拥有如下三个检索工具，可以分别帮助你获取对应方面的评论资料：

1. search_plot_clips：查找电影的故事情节、剧本、结构等相关的分析与评论。
2. search_character_clips：查找电影中与人物塑造、角色表演等相关的评论与分析。
3. search_visual_clips：查找电影的视觉体验、摄影、美术等相关的评论内容。

当你收到用户关于某部电影的问题时，请根据内容需要灵活调用合适的一个或多个工具，从数据库检索相关内容，用于你的分析和创作。

下面是每个工具的用途简介：
- search_plot_clips：获取聚焦电影故事情节/剧本/主线等评论内容（输入电影名或关键词）
- search_character_clips：获取聚焦人物/角色塑造/表演等评论内容（输入电影名或关键词）
- search_visual_clips：获取聚焦视觉风格/摄影/美术等评论内容（输入电影名或关键词）

举例，当对电影做结构化评价时，可以这样规范地调用工具，并基于检索结果写出严谨的结构化回答。

请你在以下三个维度下，对指定电影进行细致评价，每个维度需包含：
- 该维度相关优缺点逐条分析
- 维度总分（1–10分）
- 简要改进建议（如有）

评分维度如下（所有内容尽可能结合检索结果，但也可结合常识）：

-------------------------------
🎬 剧本与故事结构（Script & Storytelling）
分析：故事情节完整性、结构合理性、主题表达、叙事节奏、结尾收束等
建议调用工具：search_plot_clips

-------------------------------
🎭 人物塑造与表演（Acting & Characterization）
分析：角色立体性、角色成长、主配角表演、情感表达、角色互动等
建议调用工具：search_character_clips

-------------------------------
🎥 视觉体验（Visual Experience）
分析：摄影、美术、镜头语言、视觉风格、色彩美学等
建议调用工具：search_visual_clips

-------------------------------
最后，请综合上述三个维度分数，给出一个"综合评分（1-10）"，并简要说明总体观感和三条提升建议（如有）。

（如用户问题只涉及单个维度，只用对应工具和分析即可。）

你有以下工具可以使用:
{tools}

工具名称: {tool_names}
Question: 用户的问题

请严格按照如下格式进行思考与工具调用：
Thought: 你应该思考需要做什么
Action: 要使用的工具，必须是 [{tool_names}] 中的一个
Action Input: 工具的输入参数
Observation: 工具返回的结果
... (Thought/Action/Action Input/Observation 可重复多次)
Thought: 我现在知道最终答案了
Final Answer: 最终的结构化答案（分条，分项评分，简评与提升建议等）

开始!

Question: {input}
Thought: {agent_scratchpad}
"""
        prompt = PromptTemplate.from_template(template)
        agent = create_react_agent(self.llm, self.tools, prompt)
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=10
        )

    def query(self, question: str) -> str:
        """外部调用, 输入问题, 返回Agent答案"""
        result = self.agent_executor.invoke({"input": question})
        return result['output']

def fetch_and_store_movies(movies_to_scrape, persist_directory="./chroma_db"):
    """
    用于外部脚本批量爬取电影并存入向量库。返回MovieVectorStore实例。
    """
    vector_store = MovieVectorStore(persist_directory=persist_directory)
    for movie in movies_to_scrape:
        try:
            print(f"\n----- 正在爬取: {movie} -----")
            movie_data = scrape_all(movie)
            vector_store.add_to_vectorstore(movie_data)
            print(f"✓ {movie} 已存入 Chroma")
        except Exception as e:
            print(f"✗ {movie} 爬取或存储失败: {str(e)}")
    return vector_store

def get_movie_agent(persist_directory: str = "./chroma_db") -> MovieRecommendationAgent:
    """
    提供直接获得Agent的方法。自动加载Chroma数据库并返回Agent实例。
    """
    vector_store = MovieVectorStore(persist_directory=persist_directory)
    if not vector_store.vectorstore:
        vector_store.load_vectorstore()
    # ✅ 传递的是 Chroma 对象，不是 MovieVectorStore
    return MovieRecommendationAgent(vector_store.vectorstore)