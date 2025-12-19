#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基于 Gradio 的电影分析完整工作流前端
优势：无需自动打开浏览器，手动访问链接即可
"""

import os
import re
from typing import List, Dict, Tuple, Optional
from dotenv import load_dotenv
import gradio as gr

# 导入各个模块
from web_agent.search_all import hybrid_movie_recommendation
from media_agent.unified_scraper import scrape_all
from media_agent.browser_manager import close_browser
from media_agent.main import MovieVectorStore, MovieRecommendationAgent
from pc_agent.sea_pic import search_and_download_images
from pc_agent.ana_pic import analyze_images_with_tongyi

load_dotenv()


class MovieAnalysisWorkflow:
    """电影分析完整工作流"""

    def __init__(self):
        self.recommended_movies = []
        self.vector_store = None
        self.agent = None
        self._vstore_created = False

    def _extract_movie_names(self, recommendation_text: str) -> List[str]:
        """
        从推荐文本中提取电影名称
        适配格式如：1. 电影名：精武英雄 (Fist of Legend)
        """
        movie_names = []
        # 匹配 "电影名："之后，直到下一个"**"之前的内容，适配如"1. 电影名：大话西游之大圣娶亲**"
        # 支持可能有星号、空格、换行等
        pattern = r'电影名[：:]\s*(.+?)\*\*'
        matches = re.findall(pattern, recommendation_text)
        for name in matches:
            name = name.strip(' *。,.，、\n\r\t')
            if name and len(name) > 1:
                movie_names.append(name)
        # 去重
        cleaned = []
        seen = set()
        for name in movie_names:
            if name not in seen:
                seen.add(name)
                cleaned.append(name)
        return cleaned

    def step1_search_movies(self, user_requirement: str) -> Tuple[List[str], str]:
        """搜索推荐电影"""
        try:
            final_result = hybrid_movie_recommendation(user_requirement)
            movie_names = self._extract_movie_names(final_result)
            self.recommended_movies = movie_names
            
            # 保存报告
            os.makedirs("li", exist_ok=True)
            with open("li/step1_recommendation.txt", "w", encoding="utf-8") as f:
                f.write(f"用户需求：{user_requirement}\n\n")
                f.write(f"推荐结果：\n{final_result}\n\n")
                f.write(f"提取的电影：{', '.join(movie_names)}\n")
            
            return movie_names, final_result
        except Exception as e:
            return [], f"搜索失败: {str(e)}"

    def analyze_one_movie_review(self, movie: str) -> str:
        """
        爬取并分析单个电影影评, 返回原始文本(string)即可
        """
        try:
            if not self._vstore_created:
                self.vector_store = MovieVectorStore()
                self._vstore_created = True

            try:
                movie_data = scrape_all(movie)
                self.vector_store.add_to_vectorstore(movie_data)
            except Exception as e:
                return f"爬取影评失败: {str(e)}"

            # 初始化智能体,每次复用相同vectorstore
            if not self.agent:
                self.agent = MovieRecommendationAgent(self.vector_store.vectorstore)

            question = f"请对电影《{movie}》进行深度评价,严格按照三个维度进行详细评价"
            response = self.agent.query(question)

            os.makedirs("li", exist_ok=True)
            with open("li/step2_reviews_analysis.txt", "a", encoding="utf-8") as f:
                f.write(f"《{movie}》:\n{response}\n\n" + "-"*48 + "\n\n")

            return response

        except Exception as e:
            return f"分析失败: {str(e)}"

    def analyze_one_movie_poster(self, movie: str) -> Tuple[List[str], str]:
        """爬取并分析单个电影海报并返回图片和分析"""
        try:
            os.makedirs("li", exist_ok=True)
            image_paths = search_and_download_images(f"{movie} 电影海报", n_images=5)
            if not image_paths:
                msg = "未找到海报图片"
                with open("li/step3_posters_analysis.txt", "a", encoding="utf-8") as f:
                    f.write(f"《{movie}》: 未找到海报\n\n")
                return [], msg
            
            analysis = analyze_images_with_tongyi(image_paths)
            with open("li/step3_posters_analysis.txt", "a", encoding="utf-8") as f:
                f.write(f"《{movie}》:\n{analysis}\n\n" + "-"*48 + "\n\n")
            return image_paths, analysis
        except Exception as e:
            msg = f"海报分析失败: {str(e)}"
            with open("li/step3_posters_analysis.txt", "a", encoding="utf-8") as f:
                f.write(f"《{movie}》: {msg}\n\n")
            return [], msg



def analyze_movies_stream(user_requirement: str):
    """Gradio 流式：推荐、影评和海报爬取/分析，逐部返回，便于前端分开放入 subwindow"""
    if not user_requirement.strip():
        yield {
            "step1": "请输入需求",
            "movie_names": [],
            "reviews": {},
            "posters": {},
            "poster_images": {},
            "status": "",
        }
        return

    workflow = MovieAnalysisWorkflow()
    # 1. 搜索推荐
    yield {
        "step1": "🌟 正在搜索电影...",
        "movie_names": [],
        "reviews": {},
        "posters": {},
        "poster_images": {},
        "status": "",
    }
    movies, reco_result = workflow.step1_search_movies(user_requirement)
    if not movies:
        yield {
            "step1": "❌ 未找到推荐电影",
            "movie_names": [],
            "reviews": {},
            "posters": {},
            "poster_images": {},
            "status": reco_result
        }
        return

    movie_list = [f"《{m}》" for m in movies]
    step1_output = f"✅ 共推荐 {len(movies)} 部电影：\n{'、'.join(movie_list)}\n\n完整推荐：\n{reco_result}"
    yield {
        "step1": step1_output,
        "movie_names": movies,
        "reviews": {},
        "posters": {},
        "poster_images": {},
        "status": "",
    }

    review_results = {}
    poster_results = {}
    poster_images = {}

    for idx, movie in enumerate(movies):
        # 逐部爬取+分析影评
        review_txt = workflow.analyze_one_movie_review(movie)
        review_results[movie] = review_txt
        yield {
            "step1": step1_output,
            "movie_names": movies,
            "reviews": review_results.copy(),
            "posters": poster_results.copy(),
            "poster_images": poster_images.copy(),
            "status": f"已完成影评分析：{idx+1}/{len(movies)}"
        }
        # 逐部爬取+分析海报
        images, poster_txt = workflow.analyze_one_movie_poster(movie)
        poster_results[movie] = poster_txt
        poster_images[movie] = images
        yield {
            "step1": step1_output,
            "movie_names": movies,
            "reviews": review_results.copy(),
            "posters": poster_results.copy(),
            "poster_images": poster_images.copy(),
            "status": f"已完成海报分析：{idx+1}/{len(movies)}"
        }

    yield {
        "step1": step1_output,
        "movie_names": movies,
        "reviews": review_results.copy(),
        "posters": poster_results.copy(),
        "poster_images": poster_images.copy(),
        "status": "🎉 分析完成！所有报告已保存到 li/ 文件夹"
    }


# ---- Gradio 界面 ----

with gr.Blocks(
    title="🎬 AI电影分析系统",
    theme=gr.themes.Soft(primary_hue="rose", secondary_hue="amber"),
) as demo:

    gr.Markdown(
        """
        # 🎬 AI 电影分析系统
        ### 一站式智能搜索推荐、影评深度解读与海报美学分析
        """
    )

    with gr.Row():
        with gr.Column(scale=4):
            user_input = gr.Textbox(
                label="🎯 您的观影需求",
                placeholder="例如：科幻电影、动作片、2024年新片、高分悬疑片...",
                value="2024年高分电影",
                lines=2
            )
        with gr.Column(scale=1):
            analyze_btn = gr.Button("🚀 开始分析", variant="primary", size="lg")

    gr.Markdown("---")

    # 用于推荐结果
    with gr.Tab("📋 推荐榜单"):
        step1_output = gr.Textbox(
            label="电影推荐结果",
            lines=15,
            show_copy_button=True
        )

    # 用于影评和海报的 per-movie 子窗口选择
    with gr.Tabs():
        with gr.Tab("📊 影评解读"):
            select_movie_review = gr.Dropdown(
                choices=[], label="选择电影查看影评解读", interactive=True
            )
            review_display = gr.Textbox(
                label="影评分析结果",
                lines=15,
                show_copy_button=True,
                max_lines=30,
                visible=True,
                elem_id="review_result_box",
            )
        with gr.Tab("🖼️ 海报分析"):
            select_movie_poster = gr.Dropdown(
                choices=[], label="选择电影查看海报分析", interactive=True
            )
            # 增加图片支持
            poster_gallery = gr.Gallery(
                label="电影海报图片", show_label=True, height=320, columns=[5], elem_id="poster_img_gallery"
            )
            poster_analysis_display = gr.Textbox(
                label="海报分析结果",
                lines=10,
                show_copy_button=True,
                max_lines=25,
                visible=True,
                elem_id="poster_result_box",
                autoscroll=True,
                scale=1,
            )

    status_msg = gr.Textbox(label="📢 状态信息", interactive=False)
    
    # 使用 State 组件存储流式数据（关键修改）
    analyze_stream = gr.State(value={})
    
    # 实现影评与海报的movie dropdown动态原子性
    def sync_review_choices(data):
        # 保证下拉框choices刷新
        movies = data.get("movie_names", [])
        return gr.Dropdown(choices=movies, value=movies[0] if movies else None)

    def sync_poster_choices(data):
        movies = data.get("movie_names", [])
        return gr.Dropdown(choices=movies, value=movies[0] if movies else None)

    def update_review_box(data, movie):
        # 返回该movie的影评内容
        txt = data.get("reviews", {}).get(movie, "")
        return txt

    def update_poster_box(data, movie):
        poster_txt = data.get("posters", {}).get(movie, "")
        img_paths = data.get("poster_images", {}).get(movie, [])
        display_imgs = [[img, None] for img in img_paths] if img_paths else []
        return display_imgs, poster_txt

    # 包装函数，处理流式输出并更新所有组件
    def analyze_and_update(user_requirement):
        """处理流式输出并返回所有组件的更新值"""
        last_data = {}
        for data in analyze_movies_stream(user_requirement):
            last_data = data
            # 提取各个组件的值
            step1 = data.get("step1", "")
            status = data.get("status", "")
            movies = data.get("movie_names", [])
            
            # 如果有电影，显示第一部的影评和海报
            first_movie = movies[0] if movies else None
            review_text = data.get("reviews", {}).get(first_movie, "") if first_movie else ""
            poster_text = data.get("posters", {}).get(first_movie, "") if first_movie else ""
            poster_imgs = data.get("poster_images", {}).get(first_movie, []) if first_movie else []
            display_imgs = [[img, None] for img in poster_imgs] if poster_imgs else []
            
            yield (
                last_data,  # analyze_stream state
                step1,  # step1_output
                gr.Dropdown(choices=movies, value=first_movie),  # select_movie_review
                gr.Dropdown(choices=movies, value=first_movie),  # select_movie_poster
                review_text,  # review_display
                display_imgs,  # poster_gallery
                poster_text,  # poster_analysis_display
                status  # status_msg
            )

    # 绑定按钮点击事件
    analyze_btn.click(
        analyze_and_update,
        inputs=[user_input],
        outputs=[
            analyze_stream,
            step1_output,
            select_movie_review,
            select_movie_poster,
            review_display,
            poster_gallery,
            poster_analysis_display,
            status_msg
        ],
        api_name=False
    )

    # 影评框随下拉菜单变化
    select_movie_review.change(
        lambda movie, data: update_review_box(data, movie),
        [select_movie_review, analyze_stream],
        review_display
    )

    # 海报分析和图片随下拉菜单变化
    select_movie_poster.change(
        lambda movie, data: update_poster_box(data, movie),
        [select_movie_poster, analyze_stream],
        [poster_gallery, poster_analysis_display]
    )

    gr.Markdown(
        """
        ---
        💡 **提示**：所有分析报告自动保存在 `li/` 文件夹中
        - step1_recommendation.txt
        - step2_reviews_analysis.txt  
        """
    )

if __name__ == "__main__":
    # 启动服务，不自动打开浏览器
    demo.launch(
        server_name="127.0.0.1",
        # server_port=7860,
        share=False,
        inbrowser=False,  # 关键：不自动打开浏览器
        show_error=True
    )