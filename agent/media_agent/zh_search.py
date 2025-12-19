from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
import time
import random
from media_agent.browser_manager import get_browser

def search_zhihu_respectfully(keyword):
    """
    以尊重网站资源的方式进行知乎搜索，仅返回前若干条结果的URL字符串，便于其他.py文件直接调用。
    """
    driver = get_browser()

    results = []
    try:
        driver.get("https://www.zhihu.com/")
        time.sleep(random.uniform(2, 3))

        # 使用相对XPath（比绝对路径更稳定）
        search_input = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located(

                (By.XPATH, "/html/body/div[1]/div/div[3]/header/div/div[1]/div[1]/div[1]/div/form/div/div/label/input")
            )
        )

        search_input.clear()
        search_input.send_keys(keyword)
        search_input.send_keys(Keys.ENTER)
        # 等待结果页面加载
        time.sleep(random.uniform(3, 4))

        # 多种XPath尝试，提高抓取成功率
        xpath_patterns = [
            "//h2//a[contains(@href, 'question') or contains(@href, 'answer')]",
            "//div[contains(@class, 'List-item')]//h2//a",
            "//*[@class='List']//h2//a"
        ]
        a_elems = []
        for xpath in xpath_patterns:
            try:
                elems = driver.find_elements(By.XPATH, xpath)
                if elems:
                    a_elems = elems
                    break
            except Exception:
                continue

        for a in a_elems:
            try:
                href = a.get_attribute("href")
                text = a.text.strip()
                if href and text:
                    results.append(href)
            except Exception:
                continue

        if results:
            # 默认只返回前10条URL
            return "\n".join(results[:11])
        else:
            return "未找到知乎搜索结果"

    except Exception as e:
        return f"知乎搜索失败: {str(e)}"

if __name__ == "__main__":
    print("⚠️  注意：请确保你的使用符合知乎服务条款\n")
    keyword = input("请输入搜索关键词：").strip()
    if keyword:
        res = search_zhihu_respectfully(keyword)
        print(res)