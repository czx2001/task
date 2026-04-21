### OATD 爬虫
- 异步高并发
- 自动重试、断点续爬
- 配置化、可长期运行（≥24h）
- 完整日志与监控
- 输出 JSON Lines 格式

### 情感标注系统
- Web 可视化界面
- 音频/视频上传
- 结构化 JSON 输出
- 轻量、可扩展

## 必选字段（论文）
- PDF URL
- 标题
- 作者
- 学位授予机构
- 年份
- 摘要
- 详情页 URL

## 运行方法
# 安装依赖
pip install -r requirements.txt

# 爬取论文
python main.py

# 启动情感标注系统
uvicorn sentiment_annotation:app --reload
# 访问 http://127.0.0.1:8000

## 输出路径
论文：output/theses.jsonl
标注结果：浏览器导出 JSON
日志：logs/crawler.log

## 性能优化
- 异步并发请求
- 随机延时防封禁
- 自动重试机制
- 断点续爬
- 内存友好保存