# from media_agent.main import fetch_and_store_movies, get_movie_agent
# from media_agent.browser_manager import close_browser
# close_browser()
# # 批量爬取并存库
# movies = ["功夫"]
# fetch_and_store_movies(movies)
#
# # 获取Agent并对任意问题进行问答
# agent = get_movie_agent()
# answer = agent.query("请对电影《功夫》进行深度评价，严格按照十个维度进行详细评价")
# print(answer)
#
# test.py 修改版本
from media_agent.browser_manager import close_browser
import time

# 先关闭所有可能的浏览器实例
close_browser()
time.sleep(2)  # 等待完全关闭

# 然后再执行其他操作
from media_agent.main import fetch_and_store_movies, get_movie_agent

# 批量爬取并存库
movies = ["功夫"]
fetch_and_store_movies(movies)

# 获取Agent并对任意问题进行问答
agent = get_movie_agent()
answer = agent.query("请对电影《功夫》进行深度评价，严格按照十个维度进行详细评价")
print(answer)

# 最后关闭浏览器
close_browser()

# from web_agent.search_all import get_bigmodel_movie_recommendations_with_search,get_hunyuan_movie_recommendations_with_search,get_tongyi_agent_recommendation

# user_requirement = "科幻冒险，适合亲子一起看的"
# result1 = get_bigmodel_movie_recommendations_with_search(user_requirement)
# result2 = get_hunyuan_movie_recommendations_with_search(user_requirement)
# result3 = get_tongyi_agent_recommendation(result1,result2,user_requirement)
# print(result3)


# from pc_agent.pic import analyze_movie_posters, shutdown_driver

# movie_name = "阿凡达"
# print(f"正在分析电影《{movie_name}》的海报内容...\n")
# result = analyze_movie_posters(movie_name)
# print("分析结果：\n", result)
# shutdown_driver()
# from media_agent.main import fetch_and_store_movies, get_movie_agent
# #
# # # 批量爬取并存库
# movies = ["十二生肖"]
# fetch_and_store_movies(movies)

# # 获取Agent并对任意问题进行问答
# agent = get_movie_agent()
# answer = agent.query("请对电影《十二生肖》进行深度评价，严格按照三个维度进行详细评价")
# print(answer)