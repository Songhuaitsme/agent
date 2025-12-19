from selenium import webdriver
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
import time
import os
import requests
SEARCH_ENGINE = "https://www.bing.com/images/search?q={query}"
N_IMAGES = 5  # 下载前多少张图片
SAVE_DIR = "downloaded_images"
os.makedirs(SAVE_DIR, exist_ok=True)
openai_api_key=os.getenv("DASHSCOPE_API_KEY")
# ========== 初始化 Edge ==========
edge_options = Options()
edge_options.add_argument("--disable-gpu")
edge_options.add_argument("--no-sandbox")
edge_options.add_argument("--disable-dev-shm-usage")
edge_options.add_argument("--window-size=1920,1080")
driver = webdriver.Edge(options=edge_options)
def search_and_download_images(keyword, n_images=N_IMAGES):
    driver.get(SEARCH_ENGINE.format(query=keyword))
    time.sleep(1)

    img_elements = driver.find_elements(By.CSS_SELECTOR, "img.mimg")
    img_urls = [img.get_attribute("src") for img in img_elements if img.get_attribute("src")]
    img_urls = img_urls[:n_images]

    paths = []
    for i, url in enumerate(img_urls):
        try:
            img_data = requests.get(url, timeout=5).content
            file_path = os.path.join(SAVE_DIR, f"{keyword}_{i}.jpg")
            with open(file_path, "wb") as f:
                f.write(img_data)
            paths.append(file_path)
            print(f"✅ 下载成功：{file_path}")
        except Exception as e:
            print(f"❌ 下载失败：{e}")
    return paths
