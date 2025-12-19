from dashscope import MultiModalConversation
from dotenv import load_dotenv
import os

load_dotenv()
openai_api_key=os.getenv("DASHSCOPE_API_KEY")
poster_eval_prompt = """
你是一名专业的视觉设计与品牌传播评审专家。请你对我提供的海报进行系统性分析与评分。

请严格按照以下五个维度进行对这五张海报详细评价，并在每个维度下给出：
- 分项分析（逐条说明优点与不足）
- 单项评分（1–10分）
- 简短改进建议（如有必要）

最后，请计算出一个综合评分（加权平均），并简要说明总体印象与可提升方向。

-------------------------------
🧩 一、视觉设计维度（Design & Aesthetics）【权重：30%】
请分析以下方面：
1. 构图布局（Layout）：信息层次是否清晰？视觉中心是否突出？文字与图片比例是否协调？留白是否恰当？
2. 色彩搭配（Color Scheme）：色彩是否统一、有主色调？对比是否得当？能否传达正确情感？
3. 字体与排版（Typography）：字体是否易读、风格统一？重点文字是否突出？是否存在字体过多、字号混乱？
4. 图像与视觉元素（Imagery）：图片是否清晰、契合主题？是否原创或合法使用？视觉元素是否增强表达？
👉 输出本维度总分（1–10分）与简短评语。

-------------------------------
🧠 二、内容表达维度（Content & Message）【权重：25%】
请分析以下方面：
1. 信息准确性：内容是否真实、主旨是否明确？
2. 信息简洁性：文字是否简练？是否存在冗余内容？
3. 逻辑与层次：视觉阅读顺序是否自然？逻辑是否连贯？
4. 情感与感染力：是否能打动人心、引发共鸣？是否符合目标受众情感？
👉 输出本维度总分（1–10分）与简短评语。

-------------------------------
🎯 三、传播与目标维度（Communication & Purpose）【权重：25%】
请分析以下方面：
1. 目标受众匹配：是否符合目标人群的审美与认知？内容是否有针对性？
2. 信息传达效果：是否能在几秒内传达主题？是否有明确的行动号召（CTA）？
3. 场景适配性：是否符合展示场所与媒介特征？尺寸与分辨率是否合适？
👉 输出本维度总分（1–10分）与简短评语。

-------------------------------
💬 四、创意与独特性维度（Creativity）【权重：15%】
请分析以下方面：
- 是否具有创新构思与独特风格？
- 是否在众多海报中有辨识度与亮点？
- 是否融合了当代设计趋势或文化元素？
👉 输出本维度总分（1–10分）与简短评语。

-------------------------------
✅ 五、规范与适配性维度（Technical & Context Fit）【权重：5%】
请分析以下方面：
- 分辨率、格式、比例是否符合标准？
- 是否存在版权、排版或印刷风险？
👉 输出本维度总分（1–10分）与简短评语。

-------------------------------
🏁 综合评分与总结
请按以下权重计算综合得分：
视觉设计 30%、内容表达 25%、传播效果 25%、创意与独特性 15%、规范与适配性 5%。

请输出：
- 各维度评分表（带权重）
- 最终综合分（1–10）
- 总体印象（2–3句话）
- 三条改进建议（精准可执行）

（可选）如我提供了图片，请结合图像内容进行视觉与信息分析。
"""

def analyze_images_with_tongyi(image_paths, prompt=poster_eval_prompt):
    """
    使用通义千问多模态API对所提供的海报图片，按照严格的专业评审提示词进行分析和打分。
    """
    messages = [
        {
            "role": "user",
            "content": [
                {"text": prompt},
                *[{"image": path} for path in image_paths],
            ],
        }
    ]

    try:
        response = MultiModalConversation.call(
            model="qwen-vl-plus",
            messages=messages,
            api_key=openai_api_key
        )

        # 正确处理新版 DashScope 返回格式
        result = (
            response["output"]["choices"][0]["message"]["content"][0]["text"]
            if response and "output" in response
            else None
        )

    except Exception as e:
        print("❌ 调用通义千问API失败：", e)
        result = None

    if not result:
        return "未能获取分析结果，请稍后重试或检查图片格式。"
    return result