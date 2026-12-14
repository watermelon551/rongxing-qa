# 蓉行问答 · 成都出行助手

用自然语言查成都地铁、限行、票务和天气。先问“从春熙路到万家湾怎么坐地铁”，再问“带大件行李选哪条”或“反过来呢”，系统会沿用站点、重新计算路线，再由本地 Qwen3.5-4B 生成解释。

![蓉行问答首页](docs/home.png)

## 可以试试

| 功能 | 第一问 | 接着问 |
| --- | --- | --- |
| 地铁路线 | 春熙路到万家湾怎么坐地铁？ | 终点改成天府广场 |
| 交管政策 | 周三尾号 8 的燃油小客车能进绕城内吗？ | 那周四呢？ |
| 成都天气 | 今天成都需要带伞吗？ | 明天呢？ |
| 出行建议 | 路况拥堵，结合天气给我出行建议 | 如果路况缓行呢？ |
| 流量预测 | 测点 42 第 240 窗未来一小时车流量如何？ | 只看一刻钟呢？ |

点击路线卡片切换换乘次数最少和站数最少的方案，展开分段查看沿途车站。流量图支持悬停、触摸、方向键和逐点表格。交管回答下方可以查看资料摘录和来源链接。

| 地铁换乘 | 历史预测 |
| --- | --- |
| ![路线方案](docs/route.png) | ![流量回放](docs/flow.png) |

<details>
<summary>查看手机布局</summary>

<img src="docs/mobile.png" width="310" alt="手机首页"> <img src="docs/phone-route.png" width="310" alt="手机换乘详情">

</details>

## Windows 本机运行

已验证的环境为 Windows、Python 3.10、RTX 4060 Laptop 8 GB 和 CUDA 版 PyTorch 2.10.0。需要支持 BF16 的 NVIDIA 显卡和兼容驱动。仓库包含 LoRA 适配器、流量模型、历史窗口、知识库和地铁图。首次恢复 Qwen 与 BGE 模型需要联网，建议为下载和合并预留至少 20 GB 额外空间。

在 PowerShell 里运行以下命令。私有仓库需要当前账号拥有读取权限。

```powershell
git clone https://github.com/watermelon551/rongxing-qa.git
cd rongxing-qa
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cu130
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe restore.py
.\.venv\Scripts\python.exe -u app.py
```

等待终端出现 `ASTG ready` 后访问 [本机页面](http://127.0.0.1:7866/)。前端由 Flask 直接提供，无需安装 Node.js。后续可双击 `启动系统.cmd` 和 `关闭系统.cmd`，也可在服务窗口按 Ctrl+C。若 CUDA Graph 捕获失败，先在当前 PowerShell 设置 `$env:RONG_GRAPH="0"`，再启动应用。

- `restore.py` 根据 `base/manifest.json` 和 `bge/manifest.json` 从 ModelScope 分块恢复权重，按 SHA-256 校验。若已有同版本的完整目录，复制到对应位置后再次运行脚本即可核验。
- 服务只监听 127.0.0.1，模型留在本机，单 GPU 串行推理。配置文件和本地服务均按个人演示场景设计，请勿直接暴露到公网。
- 当前标签页以 `sessionStorage` 保留最多 12 个会话，每个最多显示 30 轮。服务端保存最近三轮上下文与结构化条件，空闲超过 30 分钟或服务重启后需要重新说明条件。侧栏可删除记录。常规事件日志只记录阶段统计、类型、耗时和资料编号等，不保存问题原文。

## 系统实现

1. `index.html` 和 `web/` 负责问题输入、工具参数、历史记录与结果展示。`POST /stream` 以 NDJSON 传输生成进度，校验完成后返回完整回答。`POST /ask` 提供相同结果的普通 JSON 接口。
2. `app.py` 调用模型预测工具，`trip.py` 结合用户选择、站名、关键词与会话状态确定参数。`kb.py` 以 BM25 与 BGE 排名融合检索资料。`metro.py` 在站点和线路构成的图上计算两种路线。
3. `weather.py` 读取成都中心网格预报。`flow.py` 用 ASTG-Former 对指定历史窗口推理，预测完成后叠加实测值。流量字段按 5 分钟统计，另两个字段为日内时刻比例和星期编号。
4. `language.py` 和 `decode.py` 执行 Qwen3.5-4B 文本分支推理。部分问题以工具确认的尾号结论或乘车首段开头，模型结合证据和历史生成后续解释。检查发现冲突时会再生成一次，仍不一致则提示查看明细。

## 验证与复现

在项目根目录、对应 Python 虚拟环境下运行。浏览器测试和接口测试需要先启动应用，天气场景会请求 Open-Meteo。运行浏览器测试时使用独立的浏览器上下文。

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe tests/browser.py
.\.venv\Scripts\python.exe check.py
.\.venv\Scripts\python.exe tool_checks.py
.\.venv\Scripts\python.exe audit.py
```

浏览器测试默认使用已安装的 Edge。也可安装 Playwright Chromium 并传入 `--channel chromium`。可选参数 `--shots <目录>` 会保存测试截图。后面三项检查会重写各自的结果文件。

| 既有实验 | 结果与范围 | 记录 |
| --- | --- | --- |
| 工具分类 | 4B 基座 48/60，微调后 55/60 | [evaluation.json](evaluation.json) |
| 回答复核 | 20 题 AI 复核中，基座 17 题通过，微调后 16 题通过。追问由 8/10 升至 9/10，单轮由 9/10 降至 7/10 | [answer_review.json](answer_review.json) |
| 资料检索 | 融合检索前三条命中目标材料 35/36 | [retrieval.json](retrieval.json) |
| 流量预测 | 3,555 个窗口，MAE 为 14.76 辆，持续值基线为 25.23 辆 | [flow_eval.json](flow_eval.json) |

工具分类的改善不能推出全部回答质量提升。复核只针对当时保存的输出，重新生成后需要重新评阅。接口测试只覆盖指定条件与字段。

`corpus.py` 从训练问题和本地资料构造 180 条工具指令与 90 条回答指令，部分天气和流量样本使用构造值。`train.py` 在 96 个冻结前馈投影上使用 NF4，训练第 28、32 层的 LoRA 参数。请先关闭服务，并在副本中复现训练，避免覆盖适配器和评测结果。`bench.py` 和 `review_answers.py` 分别保存对照题和既有复核标注。独立运行 `language.py` 或 `decode.py` 使用随机张量做诊断。

## 数据来源与限制

- 基座为 [Qwen3.5-4B](https://modelscope.cn/models/Qwen/Qwen3.5-4B)，中文检索模型为 [BAAI/bge-small-zh-v1.5](https://huggingface.co/BAAI/bge-small-zh-v1.5)。使用模型请遵守各自许可。
- 地铁边表来自前期课程整理，依据 [DPCau / Open-Metro-PIS](https://github.com/DPCau/Open-Metro-PIS/tree/main/data/chengdu) 和 [成都轨道交通线网图](https://www.chengdurail.com/ckfw/xlt.htm) 修订。沿用 [CC BY-NC-SA 4.0](candidate-LICENSE)，变更见 [manifest.json](manifest.json)。线网快照日期为 2026-11-03，暂未计入候车时间和临时停运。
- 交管与票务来源见 [kb.py](kb.py)，资料核对至 2026-12-14。临时管制、节假日调整等应查阅当日官方公告。
- 天气由 [Open-Meteo](https://open-meteo.com/) 提供，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。仅请求固定成都网格。断网时优先读取本机缓存，无缓存则显示 [历史样本](fixtures/open-meteo.json)。过期数据仅供演示。路况由用户输入。
- [PeMS08](https://github.com/XDZhelheim/STAEformer) 和前期 SmartTraffic_Solution 课程实验的流量网络用于历史回放，不能用于判断成都当前拥堵情况。
- 首页使用 AI 场景插画。界面图标摘自 [Lucide](https://lucide.dev/) 0.468.0，许可见 [LUCIDE-LICENSE](web/LUCIDE-LICENSE)。
