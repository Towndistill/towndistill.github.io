## 01 从一个小任务开始

这本教程面向正在维护个人网站、视频档案或小工具的人。读完后，你应该能把一句“帮我改好”变成一项有范围、有输入、有验收的任务，并判断 AI 交付的是建议、改动，还是已经验证的结果。

我们用“已完成的作品能不能出现在公开列表”做练习。完成、审核通过、已经发布是三个不同状态。这个练习只使用合成数据，不连接线上数据库，也不表示我们的网站存在下面演示的漏洞。

建议先读第 2—4 章，再用第 5 章的三个文件动手，最后对照结果。第一次可以预留半小时；这只是安排练习的建议，不是实测阅读时长。运行代码需要本机已有 Node.js；不运行也可以直接阅读每一步和预期输出。

## 02 给任务一个能检查的终点

Anthropic 当前的最佳实践强调：补充代码库里看不到的条件，并给 Claude 一个可执行的检查。我们把它落实成四件事：目标、范围、材料、验收。这是本教程的任务模板，不是官方命名的框架。

| 要交代什么 | 本次练习的具体内容 |
| --- | --- |
| 目标 | 公开列表只包含完成、审核通过且已发布的条目 |
| 范围 | 只修改筛选函数；不连接网站、不更改发布状态 |
| 材料 | 当前函数、字段含义、8 个输入与预期结果 |
| 验收 | 8 项检查通过，输入不被修改，顺序不变 |

可以这样提出任务：

```text
请先解释 visibleIds 为什么会把部分不应公开的条目返回。
合格条件：status === 'done'、review === 'approved'、published === true，三者必须同时满足。
缺字段时排除；保持输入和原有顺序。
先给出最小修改方案，再修改函数；不修改测试预期。
交付时列出实际执行的命令、结果，以及没有验证的部分。
```

如果结果只是“看起来正确”，还不能算验收。你需要看到执行命令、退出状态和失败项；如果模型没有执行能力，就要求它明确写“尚未运行”。

原始依据：[Claude Code 当前最佳实践](https://code.claude.com/docs/en/best-practices)。

## 03 先确认你手里的 Claude Code

Claude Code 是客户端。客户端能打开、账号显示已登录，并不能单独证明后端模型可用；它也可能按现有配置连接第三方服务。记录版本、服务入口和实际返回的模型身份，有助于别人复现。

```bash
claude --version
claude auth status
claude --help
```

只在自己的终端查看登录状态；分享结果时删掉账号、组织、令牌和请求标识。无需把凭证粘到聊天里。客户端和在线文档会更新，实际参数请同时对照本机帮助；无需公开自己使用的服务入口或账号配置。

对于想先审阅方案的改动，可以从官方支持的计划模式开始：

```bash
claude --permission-mode plan
```

计划模式适合先读代码、讨论修改范围。复杂任务可先明确方案，小改动也不必机械增加许多阶段。真正执行前再按客户端提示授权必要操作，不把关闭权限检查当作提效方法。

原始依据：[官方常见工作流：Plan before editing](https://code.claude.com/docs/en/common-workflows)。

## 04 把重复条件写短，把硬约束交给程序

项目里的 CLAUDE.md 适合放你每次都会纠正的事情。例如，开发数据库不是运营主库、验收命令是什么、哪些改动需要先看方案。不要把所有文档复制进去。

这是一份为本教程练习写的简短示例：

```markdown
# 本练习的约定
- 目标：修正公开列表筛选；不能改变条目的发布状态。
- 数据：只使用本目录的合成样例。
- 验收：node check-visible.cjs ./visible-after.cjs
- 不允许用改测试预期的方式消除失败。
- 报告中区分“已运行”“仅阅读”“仍待验证”。
```

CLAUDE.md 是给模型的上下文，不是访问控制。网站“完成不等于公开”的规则仍要由服务端、权限和测试保证。即使提示词写了“不发布”，也不应给一个练习任务配置生产发布权限。

原始依据：[项目记忆与 CLAUDE.md](https://code.claude.com/docs/en/memory)、[权限配置](https://code.claude.com/docs/en/permissions)。

## 05 动手：复制三个文件，复现一次修复

新建一个空文件夹，把下面三个代码块分别保存为对应文件名。第一个文件是故意不完整的实现；第二个是修复版；第三个独立检查两者。示例由我们编写，适合在空目录中练习。

先保存 visible-before.cjs：

```javascript
module.exports = function visibleIds(records) {
  return records.filter(x => x.status === 'done').map(x => x.id);
};
```

再保存 visible-after.cjs。它把“完成”改成三个条件的交集，没有自动替任何条目批准或发布：

```javascript
module.exports = function visibleIds(records) {
  return records.filter(x => x.status === 'done' &&
    x.review === 'approved' && x.published === true).map(x => x.id);
};
```

最后保存 check-visible.cjs：

```javascript
const assert = require('node:assert/strict');
const visibleIds = require(process.argv[2] || './visible-after.cjs');
const base = {id:'a',status:'done',review:'approved',published:true};
const cases = [
  ['全部满足', [base], ['a']],
  ['待审核', [{...base,review:'pending'}], []],
  ['未完成', [{...base,status:'progress'}], []],
  ['未发布', [{...base,published:false}], []],
  ['缺发布状态', [{id:'a',status:'done',review:'approved'}], []],
  ['缺审核状态', [{id:'a',status:'done',published:true}], []],
  ['空列表', [], []],
  ['保留顺序', [{...base,id:'b'},base], ['b','a']]
];
let passed = 0;
for (const [name,input,expected] of cases) {
  const before = JSON.stringify(input);
  try {
    assert.deepEqual(visibleIds(input), expected);
    assert.equal(JSON.stringify(input), before);
    passed++;
    console.log('PASS', name);
  } catch {
    console.log('FAIL', name);
  }
}
console.log(`${passed}/${cases.length}`);
process.exitCode = passed === cases.length ? 0 : 1;
```

在这个文件夹的终端中，分两次运行：

```bash
node check-visible.cjs ./visible-before.cjs
node check-visible.cjs ./visible-after.cjs
```

第一条应该失败四项，第二条应通过全部八项。若两次都通过，先看你是否把两个文件保存成了同一个版本；若出现找不到模块，检查终端所在文件夹和文件名。

## 06 我们真正跑到了哪一步

2026-11-25，用 Node.js 运行本教程的原创合成练习。下载包中保留命令、运行环境、输出与退出码，便于独立复现。

| 执行对象 | 通过 | 退出码 | 说明 |
| --- | --- | --- | --- |
| 不完整的筛选函数 | 4 / 8 | 1 | 待审核、未发布、缺发布状态、缺审核状态均被错误返回 |
| 修复后的筛选函数 | 8 / 8 | 0 | 三条件同时满足，顺序与输入检查也通过 |
| 补充边界检查 | 4 / 4 | 0 | 检查字符串 true、错误拼写、混合顺序和相同 ID |

这是程序检查，不是 Claude 模型效果测试。本教程没有可供评估的模型回答，不能据此声称 Claude 自主完成修复或比较不同模型的能力。代码与验证由 Codex 辅助完成。

这些结果只支持“给定样例符合规格”，不能证明任意输入、网站鉴权或数据库发布流程都正确。

## 07 把失败变成下一次能用的信息

遇到问题，先分清发生在哪一层。不要反复改提示词去修复订阅、网络或文件路径问题。

| 看见的现象 | 先检查什么 | 合适的下一步 |
| --- | --- | --- |
| 客户端打不开 | 安装、路径、版本 | 对照官方快速开始与本机帮助 |
| 已登录但请求失败 | 实际服务配置、订阅可用性 | 在服务商自己的控制台核对；不猜测模型结果 |
| 代码能运行但结果不对 | 输入、字段定义、预期输出 | 留下最小失败样例，再改实现 |
| 自动测试通过但页面不好用 | 真正的操作路径 | 打开页面，检查手机布局、键盘操作和空状态 |
| 修复后又影响旧功能 | 修改范围与回归覆盖 | 回到原规格，增加对应反例后重验 |

若要评估模型，请使用相同输入、任务提示和测试，另行记录实际模型身份与输出。不要把程序参考答案署名给未运行的模型。

## 08 用到一个网站，怎样才算交付

真实网站的边界比这段练习更复杂。本教程不能替代登录鉴权、数据库事务、发布快照和媒体访问隔离。它练的是如何把规则变成可核验的输入与输出。

以一个教程网站为例，验收可以包含：正文能打开；来源链接能找到；代码可以复制；章节可以定位；手机没有横向溢出；原有内容仍可访问；待审内容没有进入公开 API。视觉截图证明排版，接口与数据检查证明边界，两种证据用途不同。

给下一次改动留下这样一条交接记录即可：

```text
改动：
对应需求：
使用的客户端 / 模型（无法确认就写无法确认）：
实际执行的检查与结果：
未覆盖的情况：
可回退的版本：
发布状态：仅待审 / 已获批准发布
```

## 09 你的练习与验收

自己增加一个条目：status 为 done，review 为 approved，但 published 是字符串 "true"。按本教程规格，它应被排除，因为布尔值 true 与字符串不同。把这个反例加入测试后再运行修复版。

第二个练习：让 AI 给函数添加注释，但不能改行为。验收不是“注释写得多”，而是八项原检查仍通过，注释准确说明三个条件。第三个练习：把任务换成你网站上的一次小修改，先写验收，再交给工具执行。

当你能解释每个失败为什么失败、每个通过证明了什么，以及哪些情况没有覆盖时，才真正掌握了这套方法。

## 10 来源、版本与使用范围

教程整理日期：2026-11-17；最佳实践与常见工作流入口复核、练习复跑：2026-11-25。它是小镇蒸馏家的原创操作教程，结合官方资料组织；不是 Anthropic 官方教程、授权译本或产品性能评测。

- [当前最佳实践](https://code.claude.com/docs/en/best-practices)：核对任务描述与可执行验证的原则。
- [常见工作流](https://code.claude.com/docs/en/common-workflows)：核对计划模式等操作。
- [CLAUDE.md 与项目记忆](https://code.claude.com/docs/en/memory)：区分上下文提示和强制规则。
- [权限配置](https://code.claude.com/docs/en/permissions)：权限应由客户端与执行环境管理。
- [官方快速开始](https://code.claude.com/docs/en/quickstart)：首次安装时查看当前步骤。
- [2025 年旧文章](https://www.anthropic.com/research/claude-code-best-practices)：保留历史出处；原页已注明不再维护并指向当前文档。

此页正文与原创示例先供待审。原始资料权利归原作者；代码与文字的最终对外许可由所有者审核后确定。不要据此把第三方文章或原视频打包转载。
