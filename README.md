# Playwright Runner 安装和运行指南

## 一、安装 Playwright

如果你还没安装过 Playwright，打开命令行（CMD或PowerShell）运行：

```bash
pip install playwright
playwright install chromium
```

如果提示网络慢，可以用国内镜像：

```bash
pip install playwright -i https://pypi.tuna.tsinghua.edu.cn/simple
playwright install chromium
```

## 二、创建测试任务

确保 FastAPI 服务在运行（如果没有，先开一个命令行窗口运行）：

```bash
cd d:\auto-copy-project
python main.py
```

创建测试任务：

```bash
curl -X POST http://127.0.0.1:8000/publish -d "product_name=测试帽子&usp=显脸小"
```

## 三、运行脚本

```bash
cd d:\auto-copy-project
python playwright_runner.py
```

## 四、完整流程说明

1. 脚本会打开 Chrome 浏览器
2. 如果没有 Cookie，会提示微信扫码登录
3. 登录成功后：
   - 填写标题（第一行文案）
   - 填写正文（剩余文案）
   - 检查表单验证
   - 点击"保存至草稿箱"
   - 截图保存
4. 任务状态会更新到 tasks.json

## 五、查看结果

tasks.json 中任务会变成：
- SUCCESS + result_link：成功并有链接
- FAILED + fail_reason：失败并有原因

截图保存在同目录下 result_*.png

## 六、常见问题

Q: 提示 "No module named 'playwright'"
A: 运行 `pip install playwright` 再运行 `playwright install chromium`

Q: 浏览器打不开
A: 确保用 `python playwright_runner.py` 而不是直接双击

Q: 登录过期
A: 删除 cookies.json，重新运行脚本扫码登录