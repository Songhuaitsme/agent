from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
import time
from media_agent.browser_manager import get_browser


def search_and_scrape_xiaohongshu(keyword: str):
    """
    以与 test.py 相同的可直接运行脚本格式，实现小红书关键词搜索，
    返回前若干条搜索结果的标题与链接。
    """
    driver = get_browser()

    results = []
    try:
        driver.get("https://www.xiaohongshu.com/")
        # time.sleep(1)

        # 等待搜索栏出现
        search_input = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located(
                (By.XPATH, "/html/body/div[2]/div[1]/div[1]/header/div[1]/input")
            )
        )
        search_input.clear()
        search_input.send_keys(keyword)
        search_input.send_keys(Keys.ENTER)
        # time.sleep(1)  # 等待页面响应

        # 可选：等待搜索结果页面加载
        time.sleep(1)
        results = []
        for i in range(1, 11):
            try:                  
                section_xpath = f"/html/body/div[2]/div[1]/div[2]/div[2]/div/div/div[3]/div[1]/section[{i}]/div/a[2]"
                link_elem = driver.find_element(By.XPATH, section_xpath)
                url = link_elem.get_attribute("href")
                title = link_elem.text.strip()
                results.append(f"{title}: {url}")
            except Exception:
                continue

        if results:
            return "\n".join(results)
        else:
            return "未找到小红书搜索结果"
    except Exception as e:
        return f"小红书搜索失败: {str(e)}"


if __name__ == "__main__":
    print("⚠️  注意：请确保你的使用符合小红书服务条款\n")
    keyword = input("请输入搜索关键词：").strip()
    if keyword:
        search_and_scrape_xiaohongshu(keyword)
    


