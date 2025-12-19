import time
import random
from bs4 import BeautifulSoup
from media_agent.browser_manager import get_browser


def scrape_url_content(url: str):
    """
    通用内容爬取工具。根据输入 url 自动识别是小红书还是知乎，爬取正文内容。
    参考 douban_spider.py 中的 scrape_url_content，封装为可单独运行的脚本（风格参考 test.py）。
    """
    driver = get_browser()

    try:
        driver.get(url)
        time.sleep(random.uniform(1.5, 2.5))

        soup = BeautifulSoup(driver.page_source, "html.parser")

        if "xiaohongshu.com" in url:
            # 小红书正文
            content = soup.find("div", class_="note-content")
            if not content:
                content = soup.find("div", class_="content")
            content_text = content.get_text(separator="\n", strip=True) if content else "未找到正文"
            print(f"小红书正文:\n{content_text}")
            return content_text

        if "zhihu.com" in url:
            # 知乎正文（简单提取，可按需要扩展）
            main_content = soup.find("div", class_="RichContent-inner")
            if not main_content:
                main_content = soup.find("div", class_="css-q1m7c4")
            content_text = main_content.get_text(separator="\n", strip=True) if main_content else "未找到正文"
            print(f"知乎正文:\n{content_text}")
            return content_text

        print("暂不支持该URL类型的内容爬取")
        return "暂不支持该URL类型的内容爬取"

    except Exception as e:
        print(f"内容爬取失败: {e}")
        return f"内容爬取失败: {str(e)}"


if __name__ == "__main__":
    print("⚠️  注意：请确保你的使用符合目标网站的服务条款\n")
    input_url = input("请输入需要爬取正文的 URL：").strip()
    if input_url:
        scrape_url_content(input_url)


