#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单统一爬取方法
"""

import re
from media_agent.xhs_search import search_and_scrape_xiaohongshu
from media_agent.db_search import search_and_scrape_douban
from media_agent.zh_search import search_zhihu_respectfully
from media_agent.url_scrape import scrape_url_content
from media_agent.browser_manager import close_browser


def scrape_all(keyword):
    """爬取三个平台"""
    print(f"开始爬取: {keyword}")
    
    results = {
        "keyword": keyword,
        "xiaohongshu": [],
        "douban": None,
        "zhihu": []
    }
    
    # 小红书
    import time
    try:
        xhs_keyword = f"{keyword} 影评"
        xhs_results = search_and_scrape_xiaohongshu(xhs_keyword)
        if xhs_results and "未找到" not in xhs_results:
            urls = re.findall(r'https?://[^\s\)]+', xhs_results)
            for url in urls[:3]:
                content = scrape_url_content(url)
                results["xiaohongshu"].append({"url": url, "content": content})
                time.sleep(1)  # 每个帖子暂停一下
        print("小红书完成")
    except:
        print("小红书失败")
    
    # 豆瓣
    try:
        results["douban"] = search_and_scrape_douban(keyword)
        print("豆瓣完成")
    except:
        print("豆瓣失败")
    
    # 知乎
    try:
        zhihu_keyword = f"{keyword} 影评"
        zhihu_results = search_zhihu_respectfully(zhihu_keyword)
        if zhihu_results and "未找到" not in zhihu_results:
            urls = zhihu_results.split('\n')
            for url in urls[:3]:
                if url.strip():
                    content = scrape_url_content(url.strip())
                    results["zhihu"].append({"url": url.strip(), "content": content})
        print("知乎完成")
    except:
        print("知乎失败")
    
    return results


if __name__ == "__main__":
    try:
        keyword = input("请输入关键词: ")
        results = scrape_all(keyword)
        print(results)
    finally:
        close_browser()
