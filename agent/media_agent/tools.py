def search_plot_clips(vectorstore, query: str) -> str:
    """
    查找所有平台中关于电影故事情节（剧本、结构、剧情发展等）的评论切片。
    
    Args:
        vectorstore: Chroma 向量数据库对象
        query: 查询字符串（电影名或关键词）
    """
    keywords = [
        "剧情", "故事", "情节", "结构", "脚本", "叙事", "主题", "主线", "支线", "结尾", "高潮", "铺垫", 
        "故事性", "叙述"
    ]
    composite_query = query + " " + " ".join(keywords)
    # 拉取所有平台，且不做数量和配额限制
    sources_priority = ["zhihu", "douban", "xiaohongshu"]

    seen_content = set()
    cleaned_results = {k: [] for k in sources_priority}
    platform_name_map = {"zhihu": "知乎", "douban": "豆瓣", "xiaohongshu": "小红书"}
    idx = 1
    output = []

    for source in sources_priority:
        results = vectorstore.similarity_search(
            composite_query, 
            k=10,
            filter={"source": source}
        )
        for doc in results:
            # 用内容+chunk编号做唯一键（也能考虑只用内容，如果 chunk_index 有误可导致多重复）
            content_id = (doc.page_content.strip(), doc.metadata.get("chunk_index"))
            if content_id in seen_content:
                continue
            seen_content.add(content_id)
            cleaned_results[source].append((content_id, doc, source))

    # 顺序输出各平台，无需二次去重
    for platform in sources_priority:
        for item in cleaned_results[platform]:
            content_id, doc, source = item
            metadata = doc.metadata
            chunk_idx = metadata.get("chunk_index")
            total_chunks = metadata.get("total_chunks", 1)
            platform_name = platform_name_map.get(source, source)
            info_line = f"[{platform_name}]"
            if chunk_idx is not None:
                info_line += f" 切片{chunk_idx + 1}/{total_chunks}"
            output.append(f"{platform_name} 剧情相关内容 {idx} {info_line}:\n{doc.page_content}\n")
            idx += 1

    if not output:
        return "未找到有关剧情/故事情节的评论"

    return "\n".join(output)


def search_character_clips(vectorstore, query: str) -> str:
    """
    查找所有平台中关于电影人物塑造相关评论（角色、表演、情感等）的切片。
    
    Args:
        vectorstore: Chroma 向量数据库对象
        query: 查询字符串（电影名或关键词）
    """
    keywords = [
        "角色", "人物", "主角", "配角", "表演", "演技", "演员", "塑造", "人物成长", "情感", 
        "个性", "性格", "人物关系", "人设", "角色变化"
    ]
    composite_query = query + " " + " ".join(keywords)
    # 拉取所有平台，且不做数量和配额限制
    sources_priority = ["zhihu", "douban", "xiaohongshu"]

    seen_content = set()
    cleaned_results = {k: [] for k in sources_priority}
    platform_name_map = {"zhihu": "知乎", "douban": "豆瓣", "xiaohongshu": "小红书"}
    idx = 1
    output = []

    for source in sources_priority:
        results = vectorstore.similarity_search(
            composite_query, 
            k=10,
            filter={"source": source}
        )
        for doc in results:
            # 用内容+chunk编号做唯一键（也能考虑只用内容，如果 chunk_index 有误可导致多重复）
            content_id = (doc.page_content.strip(), doc.metadata.get("chunk_index"))
            if content_id in seen_content:
                continue
            seen_content.add(content_id)
            cleaned_results[source].append((content_id, doc, source))

    # 顺序输出各平台，无需二次去重
    for platform in sources_priority:
        for item in cleaned_results[platform]:
            content_id, doc, source = item
            metadata = doc.metadata
            chunk_idx = metadata.get("chunk_index")
            total_chunks = metadata.get("total_chunks", 1)
            platform_name = platform_name_map.get(source, source)
            info_line = f"[{platform_name}]"
            if chunk_idx is not None:
                info_line += f" 切片{chunk_idx + 1}/{total_chunks}"
            output.append(f"{platform_name} 人物相关内容 {idx} {info_line}:\n{doc.page_content}\n")
            idx += 1

    if not output:
        return "未找到有关人物塑造情节的评论"

    return "\n".join(output)


def search_visual_clips(vectorstore, query: str) -> str:
    """
    查找所有平台中关于电影视觉体验相关评论（视觉、摄影、美术、画面、色彩、镜头等）的切片。
    
    Args:
        vectorstore: Chroma 向量数据库对象
        query: 查询字符串（电影名或关键词）
    """
    keywords = [
        "视觉", "画面", "镜头", "摄影", "色彩", "美术", "视觉效果", "视听", "构图", "特效", "光影",
        "色调", "布景", "场景", "美感", "视觉风格"
    ]
    composite_query = query + " " + " ".join(keywords)
    # 拉取所有平台，且不做数量和配额限制
    sources_priority = ["zhihu", "douban", "xiaohongshu"]

    seen_content = set()
    cleaned_results = {k: [] for k in sources_priority}
    platform_name_map = {"zhihu": "知乎", "douban": "豆瓣", "xiaohongshu": "小红书"}
    idx = 1
    output = []

    for source in sources_priority:
        results = vectorstore.similarity_search(
            composite_query, 
            k=10,
            filter={"source": source}
        )
        for doc in results:
            # 用内容+chunk编号做唯一键（也能考虑只用内容，如果 chunk_index 有误可导致多重复）
            content_id = (doc.page_content.strip(), doc.metadata.get("chunk_index"))
            if content_id in seen_content:
                continue
            seen_content.add(content_id)
            cleaned_results[source].append((content_id, doc, source))

    # 顺序输出各平台，无需二次去重
    for platform in sources_priority:
        for item in cleaned_results[platform]:
            content_id, doc, source = item
            metadata = doc.metadata
            chunk_idx = metadata.get("chunk_index")
            total_chunks = metadata.get("total_chunks", 1)
            platform_name = platform_name_map.get(source, source)
            info_line = f"[{platform_name}]"
            if chunk_idx is not None:
                info_line += f" 切片{chunk_idx + 1}/{total_chunks}"
            output.append(f"{platform_name} 视觉，美术相关内容 {idx} {info_line}:\n{doc.page_content}\n")
            idx += 1

    if not output:
        return "未找到有关视觉、美术情节的评论"

    return "\n".join(output)
