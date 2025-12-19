from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys

# from media_agent.browser_manager import get_browser, browser_manager
from media_agent.browser_manager import get_browser, browser_manager

def search_and_scrape_douban(keyword: str):
    """
    模拟人类操作，在豆瓣上搜索关键词并爬取电影详情与短评
    """
    driver = get_browser()
    results = []

    try:
        driver.get("https://www.douban.com/")
        # 模拟人类加载页面后的自然等待
        browser_manager._human_delay(base=1.0, var=0.5)

        # 等待豆瓣搜索栏出现
        search_input = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located(
                (By.XPATH, "/html/body/div[2]/div/div/div[2]/form/fieldset/div[1]/input[2]")
            )
        )

        search_input.clear()
        # 使用人类式输入，模拟真实用户打字
        browser_manager.human_type(search_input, keyword)
        search_input.send_keys(Keys.ENTER)
        browser_manager._human_delay(base=1, var=0.5)

        # 点击“电影”tab
        movie_tab = WebDriverWait(driver, 15).until(
            EC.element_to_be_clickable(
                (By.XPATH, "/html/body/div[3]/div[1]/div/div[1]/div[2]/ul/li[2]/a")
            )
        )
        movie_tab.click()

        # 模拟人类浏览行为：随机滚动页面

        browser_manager._human_delay(base=1.0, var=0.5)

        # 进入第一个电影结果详情页
        # 等待并获取第一个搜索结果中的电影链接（即将进入第一个电影的详情页）
        first_movie_link = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located(
                (By.XPATH, "/html/body/div[3]/div[1]/div/div[1]/div[3]/div/div[1]/div[1]/a")
            )
        )
        movie_url = first_movie_link.get_attribute("href")


        driver.get(movie_url)
        browser_manager._human_delay(base=2.0, var=1.0)
        try:
            desc_elem = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located(
                    (By.XPATH, "/html/body/div[3]/div[1]/div[2]/div[1]/div[1]/div[1]/div[1]/div[2]")
                )
            )
            desc_text = desc_elem.text.strip()
            results.append(f"简介: {desc_text}")
        except Exception as e:
            results.append("简介: 获取失败")



        results.append(f"简介: {desc_text}")

        # 获取短评（最多爬取5页）
        comments = []
        # 顺序尝试第9、10、11个div下的短评按钮xpath，每次尝试提取评论，直到能爬到有效评论的url为止，否则继续下一个
        # 先爬取9、10、11的url
        candidate_btn_xpaths = [
            f"/html/body/div[3]/div[1]/div[2]/div[1]/div[{idx}]/div[1]/h2/span/a"
            for idx in [9, 10, 11]
        ]
        candidate_btn_urls = []
        for btn_xpath in candidate_btn_xpaths:
            try:
                temp_btn = WebDriverWait(driver, 3).until(
                    EC.presence_of_element_located((By.XPATH, btn_xpath))
                )
                url = temp_btn.get_attribute("href")
                if url:
                    candidate_btn_urls.append(url)
            except Exception:
                continue



            
        tried_page_urls = set()
        candidate_xpaths = [
            '//*[@id="comments"]/div[{idx}]/div[2]/p/span',
            '//*[@id="comments"]/div[{idx}]/div[2]/p',
            '//*[@id="comments"]/div[{idx}]/div[2]/h2/span',
        ]

        def try_extract_comments_on_current_page():
            found_any_comment = False
            for xpath_template in candidate_xpaths:
                idx = 1
                while True:
                    try:
                        comment_xpath = xpath_template.format(idx=idx)
                        elems = driver.find_elements(By.XPATH, comment_xpath)
                        if not elems:
                            break
                        for comment_elem in elems:
                            comment_text = comment_elem.text.strip()
                            if comment_text:
                                comments.append(comment_text)
                                print(comment_text)
                                found_any_comment = True
                        idx += 1
                        # 模拟人类阅读评论的停顿
                        if idx % 3 == 0:
                            browser_manager._human_delay(base=0.5, var=0.5)
                    except Exception:
                        break
                if found_any_comment:
                    return True  # 用这个xpath模板提取到了评论
            return False  # 没有任何模板提取到评论

        comment_extracted = False

        # 按要求这里只尝试candidate_btn_urls（通过上文Xpath抓到的有效短评按钮链接）
        for url in candidate_btn_urls:
            if not url or url in tried_page_urls:
                continue
            tried_page_urls.add(url)
            driver.get(url)
            page = 1
            comment_extracted = False
            while page <= 5:
                has_comment = try_extract_comments_on_current_page()
                if has_comment:
                    comment_extracted = True
                # 尝试翻页（仅若本页已抓到评论且没超过5页）
                if has_comment and page < 5:
                    next_btn_xpath = "/html/body/div[3]/div[1]/div/div[1]/div[4]/div[21]/a[3]"
                    try:
                        next_btn = WebDriverWait(driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, next_btn_xpath))
                        )
                        next_url = next_btn.get_attribute("href")
                        if next_url:
                            driver.get(next_url)
                            browser_manager._human_delay(base=1.0, var=0.5)
                        else:
                            break
                    except Exception:
                        break
                    page += 1
                else:
                    break
            if comment_extracted:
                break  # 找到能提取评论的url页，停止继续翻下一个url



        if comments:
            results.append("短评：")
            for i, comment in enumerate(comments, 1):
                results.append(f"{i}. {comment}")
        else:
            results.append("未找到热门短评")

        return "\n".join(results)

    except Exception as e:
        return f"豆瓣搜索失败: {str(e)}"


if __name__ == "__main__":
    print("⚠️ 注意：请确保你的使用符合豆瓣服务条款\n")
    keyword = input("请输入搜索关键词：").strip()
    if keyword:
        print(search_and_scrape_douban(keyword))
