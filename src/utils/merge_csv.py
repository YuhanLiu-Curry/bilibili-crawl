import os
import csv

def merge_csv_files(input_dir, output_file):
    """合并目录下所有CSV文件到一个文件"""
    # 获取所有CSV文件
    csv_files = [f for f in os.listdir(input_dir) if f.endswith('.csv')]
    
    if not csv_files:
        print("没有找到CSV文件")
        return
    
    print(f"找到 {len(csv_files)} 个CSV文件:")
    for f in csv_files:
        file_size = os.path.getsize(os.path.join(input_dir, f)) / 1024 / 1024  # MB
        print(f"  - {f} ({file_size:.2f} MB)")
    
    # 合并所有文件
    all_comments = []
    header_written = False
    
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as out_f:
        writer = None
        
        for csv_file in csv_files:
            file_path = os.path.join(input_dir, csv_file)
            
            try:
                with open(file_path, 'r', newline='', encoding='utf-8-sig') as in_f:
                    reader = csv.DictReader(in_f)
                    
                    # 获取表头
                    if not header_written:
                        fieldnames = reader.fieldnames
                        writer = csv.DictWriter(out_f, fieldnames=fieldnames)
                        writer.writeheader()
                        header_written = True
                    
                    # 读取数据
                    row_count = 0
                    for row in reader:
                        all_comments.append(row)
                        writer.writerow(row)
                        row_count += 1
                    
                    print(f"  已合并 {row_count} 条评论: {csv_file}")
                    
            except Exception as e:
                print(f"  读取文件失败 {csv_file}: {e}")
    
    print(f"\n合并完成！共 {len(all_comments)} 条评论")
    print(f"输出文件: {output_file}")
    print(f"文件大小: {os.path.getsize(output_file) / 1024 / 1024:.2f} MB")

if __name__ == '__main__':
    input_directory = 'd:\\projects\\bilibili_crawl'
    output_filename = 'd:\\projects\\bilibili_crawl\\merged_comments.csv'
    
    print("===== 开始合并CSV文件 =====")
    merge_csv_files(input_directory, output_filename)
