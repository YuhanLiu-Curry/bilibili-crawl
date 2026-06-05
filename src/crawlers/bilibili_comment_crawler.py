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

def crawl_bilibili_comments(opus_id, output_file='bilibili_comments.csv'):
    """
    爬取B站动态评论区评论
    :param opus_id: B站动态ID
    :param output_file: 输出CSV文件名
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
        'bili_ticket': 'eyJhbGciOiJIUzI1NiIsImtpZCI6InMwMyIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3NzgzNDQ5MjQsImlhdCI6MTc3ODA4NTY2NCwicGx0IjotMX0.faurVG44W9TRf-G2vgOyCocBTHzERmE6_GAoLWMiWnc',
    }
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://www.bilibili.com/',
    }
    
    comments = []
    
    print(f"开始爬取B站动态 {opus_id} 的评论...")
    
    try:
        # 第一步：获取动态详情，提取评论ID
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
            return
        
        # 提取评论ID (comment_id_str)
        comment_id = detail_data.get('data', {}).get('item', {}).get('basic', {}).get('comment_id_str', '')
        
        print(f"提取到的评论ID: '{comment_id}'")
        
        if not comment_id:
            print("未能提取到评论ID")
            return
        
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

def crawl_from_url_file(input_file='logs/urls_to_crawl.txt', crawled_file='logs/crawled_urls.txt'):
    """
    从URL文件中读取链接并批量爬取评论（自动去重）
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
            # 爬取动态评论
            output_file = f'bilibili_comments_opus_{id_value}.csv'
            crawl_bilibili_comments(id_value, output_file)
            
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

if __name__ == '__main__':
    # 从URL文件批量爬取（自动去重）
    crawl_from_url_file()