import random
import time
from selenium import webdriver
from selenium.webdriver.edge.options import Options
import tempfile
import os

class BrowserManager:
    """浏览器管理器，支持人类式输入与滚动"""

    def __init__(self):
        self.driver = None
        self._setup_driver()

    def _setup_driver(self):
        """设置‘类人’浏览器"""

        # user_data_dir = r"C:\Users\www27\AppData\Local\Microsoft\Edge\User Data"
        user_data_dir = r"C:\Users\17665\AppData\Local\Microsoft\Edge\User Data"
        options = Options()
        # options.add_argument('--headless') 
        options.add_argument(f"user-data-dir={user_data_dir}")
        options.add_argument("--profile-directory=Default")
        options.add_argument("--start-maximized")
        options.add_argument("--disable-infobars")
        options.add_argument("--disable-notifications")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--log-level=3")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument('--remote-debugging-port=9222') 
        options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
        options.add_experimental_option("useAutomationExtension", False)

        # 随机User-Agent（模仿真实人类浏览器）
        ua_list = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Edg/121.0.2277.83",
        ]
        ua = random.choice(ua_list)
        options.add_argument(f"--user-agent={ua}")

        driver = webdriver.Edge(options=options)

        # 注入反检测脚本
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': '''
                Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
                window.chrome = { runtime: {} };
                Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
                Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en'] });
                Object.defineProperty(navigator, 'platform', { get: () => 'Win32' });
            '''
        })

        self.driver = driver

    def _human_delay(self, base=1.5, var=1.5):
        """模拟人类延迟"""
        t = base + random.random() * var
        time.sleep(t)

    def human_type(self, element, text, min_delay=0.07, max_delay=0.18):
        """
        人类式延迟输入，通过逐字符输入内容
        :param element: selenium 的可输字元素
        :param text: 欲输入的文字
        :param min_delay: 两个字符之间最小延迟
        :param max_delay: 两个字符之间最大延迟
        """
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(min_delay, max_delay))

    def human_scroll(self, step=300, base_delay=0.5, var_delay=1.0, max_scrolls=None):
        """
        模拟人类滚动网页
        :param step: 单次滚动像素
        :param base_delay: 滚动间最小等待秒数
        :param var_delay: 额外最大等待秒数
        :param max_scrolls: 最大滚动次数（防止极端长页面死循环）
        """
        height = self.driver.execute_script("return document.body.scrollHeight")
        pos = 0
        scrolls = 0
        while pos < height:
            pos += random.randint(step - 100, step + 100)
            self.driver.execute_script(f"window.scrollTo(0, {pos});")
            time.sleep(base_delay + random.random() * var_delay)
            scrolls += 1
            if max_scrolls is not None and scrolls >= max_scrolls:
                break
            # 实时更新页面最大高度
            height = self.driver.execute_script("return document.body.scrollHeight")

    def get_driver(self):
        """获取浏览器实例"""
        return self.driver

    def close(self):
        """关闭浏览器"""
        if self.driver:
            self.driver.quit()
            self.driver = None


# 全局浏览器管理器实例
browser_manager = BrowserManager()


def get_browser():
    """获取共享浏览器实例"""
    return browser_manager.get_driver()


def close_browser():
    """关闭浏览器"""
    browser_manager.close()
