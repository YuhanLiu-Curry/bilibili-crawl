#本人运行在虚拟环境demo中

import requests
import csv
import time
import os

def parse_url(url):
    """
    从URL中提取动态ID或视频ID
    :param url: B站动态或视频URL
    :return: (id_type, id_value) 或 (None, None)
    """
    url = url.strip()

    # 处理动态URL: https://www.bilibili.com/opus/1120159292268216339
    if '/opus/' in url:
        opus_id = url.split('/opus/')[-1].split('?')[0]
        if opus_id.isdigit():
            return ('opus', opus_id)

    # 处理视频URL: https://www.bilibili.com/video/BV1pNnuzYER9/
    if '/video/' in url:
        video_id = url.split('/video/')[-1].split('?')[0].split('/')[0]
        if video_id.startswith('BV'):
            return ('video', video_id)

    return (None, None)

def load_crawled_urls(filepath='logs/crawled_urls.txt'):
    """
    加载已爬取的URL列表
    """
    if not os.path.exists(filepath):
        return set()

    with open(filepath, 'r', encoding='utf-8') as f:
        return set(line.strip() for line in f if line.strip())

def save_crawled_url(url, filepath='logs/crawled_urls.txt'):
    """
    保存已爬取的URL
    """
    crawled_urls = load_crawled_urls(filepath)
    if url not in crawled_urls:
        with open(filepath, 'a', encoding='utf-8') as f:
            f.write(url + '\n')

def extract_post_content(detail_data):
    """
    从动态详情API响应中提取帖文正文
    :param detail_data: 动态详情API返回的JSON数据
    :return: dict {'post_text': str, 'post_title': str, 'post_time': str, 'author': str}
    """
    result = {
        'post_text': '',
        'post_title': '',
        'post_time': '',
        'author': ''
    }

    try:
        item = detail_data.get('data', {}).get('item', {})
        modules = item.get('modules', {})

        # 提取作者信息
        author_module = modules.get('module_author', {})
        result['author'] = author_module.get('name', '')
        pub_time = author_module.get('pub_time', '')
        if pub_time:
            try:
                if isinstance(pub_time, str):
                    result['post_time'] = pub_time  # 已经是格式化字符串
                else:
                    result['post_time'] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(int(pub_time)))
            except Exception:
                result['post_time'] = str(pub_time)

        # 提取帖文正文 —— 尝试多种路径
        # 调试：打印 modules 下有哪些模块
        print(f"  [DEBUG] modules keys: {list(modules.keys())}")
        md = modules.get('module_dynamic', {})
        if md:
            print(f"  [DEBUG] module_dynamic keys: {list(md.keys())}")
            major = md.get('major')
            print(f"  [DEBUG] major type: {type(major).__name__}, keys: {list(major.keys()) if isinstance(major, dict) else 'N/A'}")
            desc_text = md.get('desc', {})
            if isinstance(desc_text, dict):
                print(f"  [DEBUG] desc.text: {desc_text.get('text', '')[:100]}")
            elif isinstance(desc_text, str):
                print(f"  [DEBUG] desc: {desc_text[:100]}")
        else:
            print(f"  [DEBUG] module_dynamic 不存在！")
            major = None

        if major is None:
            major = {}

        # 路径1: opus 类型（新版动态）
        opus = major.get('opus', {})
        if opus:
            summary = opus.get('summary', {})
            result['post_text'] = summary.get('text', '')
            title_module = opus.get('title', {})
            if isinstance(title_module, dict):
                result['post_title'] = title_module.get('text', '')
            elif isinstance(title_module, str):
                result['post_title'] = title_module

        # 路径2: draw 类型（图文动态）
        if not result['post_text']:
            draw = major.get('draw', {})
            items = draw.get('items', [])
            texts = []
            for item in items:
                desc = item.get('description', '')
                if desc:
                    texts.append(desc)
            result['post_text'] = '\n'.join(texts)

        # 路径3: article 类型（文章动态）
        if not result['post_text']:
            article = major.get('article', {})
            if article:
                result['post_title'] = article.get('title', result['post_title'])
                desc = article.get('desc', '')
                result['post_text'] = desc

        # 路径4: 通用 type + 文本字段
        if not result['post_text']:
            # 有些动态把文本放在 major 的直接字段里
            result['post_text'] = major.get('text', '') or major.get('content', '')

        # 路径3: 纯文本动态（旧版）
        if not result['post_text']:
            desc = major.get('description', '')
            if isinstance(desc, dict):
                result['post_text'] = desc.get('text', '')
            elif isinstance(desc, str):
                result['post_text'] = desc

        # 兜底1: module_dynamic.desc（很多帖子的文字在这里）
        if not result['post_text']:
            desc_text = md.get('desc')
            if isinstance(desc_text, dict):
                result['post_text'] = desc_text.get('text', '')
            elif isinstance(desc_text, str):
                result['post_text'] = desc_text

        # 兜底2: 尝试从 basic 中提取
        basic = item.get('basic', {})
        if not result['post_text']:
            result['post_text'] = basic.get('content', '')

        # 补充 title
        if not result['post_title']:
            title = basic.get('title', '')
            if isinstance(title, dict):
                result['post_title'] = title.get('text', '')
            elif isinstance(title, str):
                result['post_title'] = title

        # 清理文本
        result['post_text'] = result['post_text'].replace('\n', ' ').replace('\r', '').strip()
        result['post_title'] = result['post_title'].replace('\n', ' ').replace('\r', '').strip()

    except Exception as e:
        print(f"  提取帖文内容时出错: {e}")

    return result


def save_post_content(opus_id, url, post_data, filepath='data/post_contents.csv'):
    """
    保存帖文正文到CSV文件（自动去重）
    """
    file_exists = os.path.exists(filepath)
    existing_ids = set()

    if file_exists:
        with open(filepath, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                existing_ids.add(row.get('动态ID', ''))

    if opus_id in existing_ids:
        print(f"  帖文 {opus_id} 已存在，跳过保存")
        return

    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    with open(filepath, 'a', newline='', encoding='utf-8-sig') as f:
        fieldnames = ['动态ID', 'URL', '帖文标题', '帖文正文', '发布时间', '作者']
        writer = csv.DictWriter(f, fieldnames=fieldnames)

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            '动态ID': opus_id,
            'URL': url,
            '帖文标题': post_data.get('post_title', ''),
            '帖文正文': post_data.get('post_text', ''),
            '发布时间': post_data.get('post_time', ''),
            '作者': post_data.get('author', '')
        })

    print(f"  帖文正文已保存: {post_data.get('post_text', '')[:80]}...")


def crawl_bilibili_comments(opus_id, url, output_file='bilibili_comments.csv'):
    """
    爬取B站动态评论区评论 + 帖文正文
    :param opus_id: B站动态ID
    :param url: 原始URL（用于记录）
    :param output_file: 输出CSV文件名
    :return: (comments_list, post_data_dict)
    """
    # ========== 注意：请替换为你自己的B站登录Cookie ==========
    cookies = {
        'buvid3': '051E50F8-C959-1FBF-B14A-186069DD644566779infoc',
        'b_nut': '1777312366',
        '_uuid': '99D215E5-6592-7DC9-EBF5-B56B4796A14567977infoc',
        'buvid4': '7C4C69A1-B36E-60EC-297A-49AF0DE9300D67119-026042801-OxsUwHOn6TI4ftcFDQIDeA%3D%3D',
        'buvid_fp': '7263f451060a38a38cb2ef3bd41c8d8f',
        'SESSDATA': '496d312f%2C1792864385%2C4545f%2A42CjC5Ph93HZSY1YhrdhrBslv2Eq4F10lqanrcqoV_1idSPXPVewZS_LVpbElLTDMebu4SVkQ3bnRhbFczLTlGWUtrcjB6WFJ1WXVESlZXSjdxY1hNSG05anlOekVBTUVsSnRjZFVtYzhEbXg4QzlLMnoyNE8wdHQ1NXg4MUVwSHlJSHRNejhNaGN3IIEC',
        'bili_jct': '68be890da0226075ef62815307ac72f3',
        'DedeUserID': '473271484',
        'DedeUserID__ckMd5': '7a240a6c5b27f5b0',
        'sid': '8p4b5nbi',
        'CURRENT_FNVAL': '4048',
        'bili_ticket': 'eyJhbGciOiJIUzI1NiIsImtpZCI6InMwMyIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3Nzg3NjUzNzYsImlhdCI6MTc3ODUwNjExNiwicGx0IjotMX0.a5M1maWDONfsAEgKHz9RXCxFUIkyE3ds6VqHbvVB60I',
        'bili_ticket_expires': '1778765316',
        'b_lsid': 'F9E77B6A_19E173AA267',
    }

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://www.bilibili.com/',
    }

    comments = []
    post_data = {}

    print(f"开始爬取B站动态 {opus_id} 的评论和帖文...")

    try:
        # 第一步：获取动态详情，提取评论ID和帖文内容
        detail_url = 'https://api.bilibili.com/x/polymer/web-dynamic/v1/detail'
        detail_params = {'id': opus_id}

        print(f"正在获取动态详情...")
        response = requests.get(detail_url, headers=headers, cookies=cookies, params=detail_params)
        print(f"详情API状态码: {response.status_code}")
        response.raise_for_status()
        detail_data = response.json()
        print(f"详情API响应代码: {detail_data.get('code')}")

        if detail_data.get('code') != 0:
            print(f"获取动态详情失败: {detail_data.get('message')}")
            return [], {}

        # 提取并保存帖文正文
        print("正在提取帖文正文...")
        post_data = extract_post_content(detail_data)
        print(f"  标题: {post_data['post_title'][:60] or '(无)'}")
        print(f"  正文: {post_data['post_text'][:80] or '(无)'}")
        print(f"  作者: {post_data['author'] or '(未知)'}")
        print(f"  时间: {post_data['post_time'] or '(未知)'}")
        save_post_content(opus_id, url, post_data)

        # 提取评论ID (comment_id_str)
        comment_id = detail_data.get('data', {}).get('item', {}).get('basic', {}).get('comment_id_str', '')

        print(f"提取到的评论ID: '{comment_id}'")

        if not comment_id:
            print("未能提取到评论ID")
            return comments, post_data

        print(f"提取到评论ID: {comment_id}")

        # 第二步：使用评论ID获取评论列表
        api_url = 'https://api.bilibili.com/x/v2/reply/main'
        params = {
            'jsonp': 'jsonp',
            'next': 0,
            'type': 11,
            'oid': comment_id,
            'mode': 3,
            'plat': 1,
            'page_size': 20
        }

        next_offset = 0
        max_pages = 100

        for page in range(max_pages):
            params['next'] = next_offset

            response = requests.get(api_url, headers=headers, cookies=cookies, params=params)
            response.raise_for_status()
            data = response.json()

            if data.get('code') != 0:
                print(f"请求失败，错误码: {data.get('code')}, 消息: {data.get('message')}")
                break

            replies = data.get('data', {}).get('replies', [])

            if not replies:
                print("没有更多评论")
                break

            for reply in replies:
                user_id = reply.get('member', {}).get('mid', '')
                comment = reply.get('content', {}).get('message', '').replace('\n', ' ').replace('\r', '')
                ctime = reply.get('ctime', '')

                if ctime:
                    comment_time = time.strftime('%Y-%m-%d', time.localtime(ctime))
                else:
                    comment_time = ''

                comments.append({
                    '用户ID': user_id,
                    '用户评论': comment,
                    '评论时间': comment_time
                })

            next_offset = data.get('data', {}).get('cursor', {}).get('next', 0)

            if next_offset == 0:
                break

            print(f"已爬取第 {page + 1} 页，共 {len(comments)} 条评论")
            time.sleep(1)

    except Exception as e:
        print(f"爬取过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

    # 写入CSV文件
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as f:
        fieldnames = ['用户ID', '用户评论', '评论时间']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(comments)

    print(f"\n爬取完成！共获取 {len(comments)} 条评论，已保存到 {output_file}")
    return comments, post_data


def crawl_from_url_file(input_file='logs/urls_to_crawl.txt', crawled_file='logs/crawled_urls.txt'):
    """
    从URL文件中读取链接并批量爬取评论和帖文（自动去重）
    :param input_file: 待爬取URL列表文件
    :param crawled_file: 已爬取URL记录文件
    """
    # 加载已爬取的URL列表
    crawled_urls = load_crawled_urls(crawled_file)
    print(f"已爬取URL数量: {len(crawled_urls)}")

    # 读取待爬取的URL列表
    if not os.path.exists(input_file):
        print(f"错误：文件 {input_file} 不存在！")
        return

    with open(input_file, 'r', encoding='utf-8') as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]

    print(f"待爬取URL数量: {len(urls)}")

    # 过滤已爬取的URL
    new_urls = [url for url in urls if url not in crawled_urls]
    print(f"新增待爬取URL数量: {len(new_urls)}")

    if not new_urls:
        print("没有新的URL需要爬取！")
        return

    # 逐个爬取
    for url in new_urls:
        print(f"\n{'='*60}")
        print(f"处理URL: {url}")

        # 解析URL
        id_type, id_value = parse_url(url)

        if id_type is None:
            print(f"无法解析URL: {url}")
            continue

        if id_type == 'opus':
            # 爬取动态评论 + 帖文正文
            output_file = f'bilibili_comments_opus_{id_value}.csv'
            crawl_bilibili_comments(id_value, url, output_file)

            # 标记为已爬取
            save_crawled_url(url, crawled_file)
            print(f"已标记URL为已爬取")

        elif id_type == 'video':
            print(f"视频URL暂不支持，跳过: {url}")
            # 视频评论爬取需要不同的API，这里暂时跳过
            save_crawled_url(url, crawled_file)

        # 爬取间隔
        time.sleep(2)

    print(f"\n{'='*60}")
    print("批量爬取完成！")


def crawl_post_only(input_file='logs/urls_to_crawl.txt'):
    """
    仅爬取帖文正文，不爬评论（用于单独补充帖文数据）
    :param input_file: 待爬取URL列表文件
    """
    if not os.path.exists(input_file):
        print(f"错误：文件 {input_file} 不存在！")
        return

    with open(input_file, 'r', encoding='utf-8') as f:
        urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]

    print(f"待爬取URL数量: {len(urls)}")

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://www.bilibili.com/',
    }

    cookies = {
        'buvid3': '051E50F8-C959-1FBF-B14A-186069DD644566779infoc',
        'b_nut': '1777312366',
        '_uuid': '99D215E5-6592-7DC9-EBF5-B56B4796A14567977infoc',
        'buvid4': '7C4C69A1-B36E-60EC-297A-49AF0DE9300D67119-026042801-OxsUwHOn6TI4ftcFDQIDeA%3D%3D',
        'buvid_fp': '7263f451060a38a38cb2ef3bd41c8d8f',
        'SESSDATA': '496d312f%2C1792864385%2C4545f%2A42CjC5Ph93HZSY1YhrdhrBslv2Eq4F10lqanrcqoV_1idSPXPVewZS_LVpbElLTDMebu4SVkQ3bnRhbFczLTlGWUtrcjB6WFJ1WXVESlZXSjdxY1hNSG05anlOekVBTUVsSnRjZFVtYzhEbXg4QzlLMnoyNE8wdHQ1NXg4MUVwSHlJSHRNejhNaGN3IIEC',
        'bili_jct': '68be890da0226075ef62815307ac72f3',
        'DedeUserID': '473271484',
        'DedeUserID__ckMd5': '7a240a6c5b27f5b0',
        'sid': '8p4b5nbi',
        'CURRENT_FNVAL': '4048',
        'bili_ticket': 'eyJhbGciOiJIUzI1NiIsImtpZCI6InMwMyIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3Nzg3NjUzNzYsImlhdCI6MTc3ODUwNjExNiwicGx0IjotMX0.a5M1maWDONfsAEgKHz9RXCxFUIkyE3ds6VqHbvVB60I',
        'bili_ticket_expires': '1778765316',
        'b_lsid': 'F9E77B6A_19E173AA267',
    }

    detail_url = 'https://api.bilibili.com/x/polymer/web-dynamic/v1/detail'

    for url in urls:
        print(f"\n{'='*60}")
        print(f"处理URL: {url}")

        id_type, id_value = parse_url(url)

        if id_type != 'opus':
            print(f"  非动态URL，跳过")
            continue

        try:
            response = requests.get(detail_url, headers=headers, cookies=cookies, params={'id': id_value})
            response.raise_for_status()
            detail_data = response.json()

            if detail_data.get('code') != 0:
                print(f"  获取详情失败: {detail_data.get('message')}")
                continue

            # 调试：打印原始返回结构
            import json
            raw_str = json.dumps(detail_data, ensure_ascii=False, indent=2)
            print(f"  [DEBUG] API response (first 800 chars):\n{raw_str[:800]}")

            post_data = extract_post_content(detail_data)
            print(f"  标题: {post_data['post_title'][:60] or '(无)'}")
            print(f"  正文: {post_data['post_text'][:100] or '(无)'}")
            print(f"  作者: {post_data['author'] or '(未知)'}")
            print(f"  时间: {post_data['post_time'] or '(未知)'}")
            save_post_content(id_value, url, post_data)

        except Exception as e:
            print(f"  出错: {e}")

        time.sleep(1)

    print(f"\n{'='*60}")
    print("帖文爬取完成！")


if __name__ == '__main__':
    print("=" * 40)
    print("B站爬虫工具")
    print("1. 爬取评论")
    print("2. 爬取帖文正文")
    print("3. 评论 + 帖文 一起爬")
    print("=" * 40)

    choice = input("请输入选项 (1/2/3): ").strip()

    if choice == '1':
        # 仅爬评论（使用原版逻辑）
        from bilibili_comment_crawler import crawl_from_url_file as crawl_comments
        crawl_comments()
    elif choice == '2':
        crawl_post_only()
    elif choice == '3':
        crawl_from_url_file()
    else:
        print("无效选项，请输入 1、2 或 3")
