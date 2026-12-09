## 01 这本教程要带你完成什么

卡帕西的 How I use LLMs 展示了模型、搜索、文件、代码与多模态工具怎样配合使用。我们从中选出适合个人创作者的一条实践路线：给 AI 一份作品档案，让它形成有证据的结论，再用程序检查数字和遗漏。

本教程根据原视频公开章节和作者在视频说明中提供的板书交叉核对主题。它不是原视频逐字翻译，也没有声称逐帧复核所有演示；下面的数据、提示模板、校验程序和网站应用都是我们原创的练习。

你不需要先学神经网络。读完后应能回答：这件事可以直接问吗？需要最新来源吗？应该提供什么资料？哪些结果要让程序算？什么时候必须停止下结论？

原始入口：[How I use LLMs](https://www.youtube.com/watch?v=EWvNQjAaOHw)、[作者公开板书](https://drive.google.com/file/d/1DN3LU3MbKI00udxoS-W5ckCHq99V0Uqs/view)。原视频约 2 小时 11 分钟，展示的是当时的产品；不要把其中的按钮、价格或型号当成今日默认值。

## 02 先区分“模型知道”与“材料写了”

原视频和板书把模型已有的知识、当前对话中的资料、外部工具分开讨论。对我们的工作，最直接的含义是：你没有提供的私有项目进展，模型不能仅凭常识知道。

假设你问“这份示例档案中哪些内容可以公开”。即使模型知道一般的网站发布流程，它也不知道你有没有验收、有没有许可、最新版本在哪。更可靠的做法是提供明确记录，并要求每条判断指向记录编号。

三种回答应该分开写：材料明确支持的事实、基于事实提出的建议、目前无法确认的事项。“这个项目已完成”可能是事实；“适合拿来拍教程”是建议；“现在已向公众开放”若没有发布记录，就是未知。

原作定位：[02:54 · 对话与上下文](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=174s)。

## 03 按任务选工具，不靠一个万能提示

下面的分流表是我们结合创作场景整理的操作建议，不是卡帕西命名的固定公式。先问你缺的是解释、资料、计算，还是观察。

| 现在要做什么 | 优先补充什么 | 怎样验收 |
| --- | --- | --- |
| 理解一个稳定概念 | 一个具体问题和反例 | 能用自己的例子解释，并说出边界 |
| 判断最新产品功能或平台规则 | 当前官方页面与日期 | 原文确实支持对应结论 |
| 整理自己的项目或视频 | 文件、记录编号、字段口径 | 每项结论可追到输入 |
| 汇总金额、数量、比例 | 结构化数据与计算代码 | 程序输出和抽样复算一致 |
| 诊断页面布局 | 截图、尺寸、复现步骤 | 修复后的同尺寸截图与操作验证 |

联网不等于正确；网页可能过时，搜索摘要也可能省略条件。上传文件不等于模型读对了；要让它指出用的是哪一行。写出代码不等于执行了；要看实际输出。由此形成一个短循环：给材料 → 得到结果 → 检查关键点 → 修正问题。

原作定位：[31:00 · 搜索](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=1860s)、[50:57 · 文件进入上下文](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=3057s)、[59:00 · 代码工具](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=3540s)。

## 04 准备一份能核对的输入

下面是完全虚构的练习档案，项目名字只用来帮助理解。它不代表我们网站的实际观看量或真实发布状态。把内容保存成 archive.csv，或直接粘贴到一个新的 AI 对话里。

```csv
id,title,status,approved,public,views
R1,Example A,completed,no,no,
R2,Example B,completed,yes,yes,120
R3,Example C,editing,no,no,
R4,Example D,completed,yes,yes,80
R5,Example E,completed,yes,no,
R6,Example F,completed,yes,yes,
```

字段口径：completed 表示完成；approved 表示审核；public 表示已经公开；views 是当前材料提供的观看量，空白表示缺失，不是零。最后一条故意留空，用来检查你或模型会不会偷偷把未知变成确定数字。

只用这六行，你已经能辨别：完成与公开不是同一个集合；已知观看量合计可以计算，但全部公开内容的精确总量未必已知。

## 05 让回答带着证据回来

把下面的提示和 CSV 一起交给你已经能够使用的 AI 工具。不必先购买特定型号。第一轮只整理事实，第二轮再讨论内容策略，避免建议混进事实统计。

```text
你是作品档案的研究编辑。仅依据我提供的 CSV 回答。
空白观看量代表缺失，不能补零；不得自行搜索或猜测私有项目状态。
请输出：
1. 已完成条目 ID；
2. 已公开条目 ID；
3. 已公开条目中，已知观看量的合计；
4. 缺少观看量的公开条目 ID；
5. 能否确定全部公开条目的精确总观看量，为什么；
6. “所有完成的作品都已公开”这一说法是否成立，列出证据 ID。
不要把建议、假设或缺失字段写成已确认事实。
```

可供人工核对的答案是：完成条目为 R1、R2、R4、R5、R6；公开条目为 R2、R4、R6；已知观看量为 200；R6 缺失；精确总量无法确定；R1 与 R5 反驳“完成的都已公开”。这是从练习输入推导的参考答案，不是伪装成某个模型的运行截图。

如果你得到“总观看量就是 200”，不要只说“再想想”。指出 R6 的空白，要求它说明零与缺失的区别，并重新限定结论为“已知数据合计”。

## 06 用程序独立检查，而不是让同一句话自证

把这个文件保存为 check-evidence.py，与 archive.csv 放在同一文件夹。它使用 Python 标准库，不需要安装额外依赖。

```python
import csv
import json
from pathlib import Path

rows = list(csv.DictReader(
    (Path(__file__).parent / 'archive.csv').open()
))
completed = [r['id'] for r in rows if r['status'] == 'completed']
public = [r for r in rows if r['public'] == 'yes']
missing = [r['id'] for r in public if not r['views']]
known = sum(int(r['views']) for r in public if r['views'])
result = {
    'completed_ids': completed,
    'public_ids': [r['id'] for r in public],
    'known_public_views': known,
    'public_views_missing_ids': missing,
    'exact_total_public_views': None if missing else known
}
print(json.dumps(result, ensure_ascii=False, indent=2))
```

在该目录运行：

```bash
python3 check-evidence.py
```

预期输出：

```json
{
  "completed_ids": ["R1", "R2", "R4", "R5", "R6"],
  "public_ids": ["R2", "R4", "R6"],
  "known_public_views": 200,
  "public_views_missing_ids": ["R6"],
  "exact_total_public_views": null
}
```

这段代码只为小练习设计：它假定非空 views 都是整数，没有做平台去重、时区或统计日期合并。用于真实业务数据前，必须先定义口径并处理脏数据。工具帮你算，口径仍需要你负责。

## 07 我们自己的实测与局限

2026-11-25，实际运行 Python 校验：完成 5 条、公开 3 条、已知观看量 200、公开缺失 1 条，精确总量返回 null；R1、R5 为已完成但未公开。输入是六条原创合成数据，不是任何真实项目或平台后台记录。

下载包还验证了四种情况：原始输入、给 R6 补入 40、将 R1 标成公开但不补数，以及给 R6 明确填入 0。四组检查通过；详细命令和输出可在包内复现。

本页提供的是程序执行结果和可核对的参考答案，没有模型问答效果实测。它不能证明提示词永远防止幻觉，也不能证明原视频中的每项产品功能今天仍然可用。

## 08 换一个场景，沿用同一种核对方法

| 场景 | 适合先做的练习 | 应保留的依据 |
| --- | --- | --- |
| AI 操作教程 | 用一个空目录复现小任务 | 原始来源、提示、合成输入、实际输出和限制 |
| 公开数据图表 | 解释一张统计图 | 数据日期、地区、单位、原始发布页与计算方法 |
| 视频资料卡 | 整理一段公开演讲 | 作者、出处、引用时间点、自己的解读和观看链接 |

这些是通用练习，不对应任何真实制作计划。涉及截图、语音或视频时，识别出的字幕、数字和人名应回看原始材料；生成的画面不能当成事实证据。

原作定位：[1:22:28 · 语音](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=4948s)、[1:40:20 · 图像输入](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=6020s)、[1:49:14 · 视频输入](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=6554s)。

## 09 学完后做一次反例检查

练习一：把 R6 的 views 填成 40，再运行脚本。已知量应变成 240，缺失列表应为空，精确总量也应为 240。只改一个字段，观察它影响了哪些结论。

练习二：把 R1 的 public 改成 yes，但仍不补观看量。公开数量会变，精确总量依旧不能确定。不要用“公开了”推断它一定有有效观看数据。

练习三：请 AI 根据原始六条数据写一段对外介绍。验收时检查：有没有把五条完成写成五条上线？有没有把 200 写成全部观看量？有没有凭空加上增长率或用户好评？这比检查文案是否流畅更能发现问题。

最后用自己的话总结：我给了哪些证据，模型做了哪些推断，程序检查了什么，还有什么不知道。能够讲清这四项，就完成了本教程的学习目标。

## 10 回原作继续深入

以下时间点来自原视频的公开章节说明，链接直接回到作者视频。它们是继续学习的入口，不表示本教程已经覆盖所有产品演示。

| 原视频时间 | 主题 |
| --- | --- |
| [18:03](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=1083s) | 留意自己使用的模型与方案 |
| [22:54](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=1374s) | 思考模型 |
| [42:04](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=2524s) | 深度研究 |
| [1:04:35](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=3875s) | 数据分析与图表 |
| [1:09:00](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=4140s) | Artifacts 与小应用 |
| [1:14:02](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=4442s) | 编码工具 |
| [1:53:29](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=6809s) | 记忆与自定义指令 |
| [1:58:38](https://www.youtube.com/watch?v=EWvNQjAaOHw&t=7118s) | 可复用的定制对话 |

原作章节整理日期：2026-11-17；本地练习复跑：2026-11-25。本次未重新逐帧复核原视频。原视频及作者板书权利归原作者。本教程的讲解、合成数据与校验示例由我们原创，先保存待审；不把作者板书、音视频或参考站图解打包再分发。
