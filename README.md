# 刘玉杰号源监控 · GitHub 云端版说明

## 它能做什么

- 在 GitHub 服务器上**每 5 分钟自动查一次**号源，不依赖你的手机和电脑，关机也在跑。
- 一旦健康160上刘玉杰有号，**立即推送微信消息**给你，点消息里的链接就能挂号。
- 同一批号只推一次，不会每 5 分钟重复轰炸。

## 必须先把两件事说清楚（很重要）

1. **最快 5 分钟一次，不是秒级**。GitHub 免费定时任务是 5 分钟粒度，高峰期可能延迟到 10 分钟。放号那一刻未必能"马上"。
2. **它查的是健康160公开接口**。刘玉杰的号主要在**医院微信公众号**里，程序进不去，抓不到。也就是说：这个工具能盯着健康160，但健康160上他若不放号，就永远不推。这是平台限制，不是工具坏了。
3. GitHub Actions **公开仓库免费**、私有仓库每月 2000 分钟免费额度。每 5 分钟跑一次建议用**公开仓库**（代码公开但 token 存在 secrets 里，不会泄露）。

## 需要你提供（两样）

### ① GitHub 个人访问令牌（Token）
用途：让我帮你自动创建仓库、上传文件、配置定时任务。

生成步骤：
1. 打开 https://github.com/settings/tokens
2. 点 **Generate new token → Generate new token (classic)**
3. Note 随便填（如 `号源监控`），Expiration 选 **No expiration**
4. 勾选权限：**repo**（全部勾上）和 **workflow**
5. 点最下方 **Generate token**，复制那串 `ghp_` 开头的字符发给我

> 安全提醒：之前会话里你发过的旧 token 建议去 https://github.com/settings/tokens 撤销（Delete）。新 token 用完我也可以教你撤销。

### ② PushPlus 令牌（用于微信推送）
用途：有号时把消息推到你的微信。

获取步骤：
1. 手机微信扫码关注公众号 **「PushPlus 推送加」**
2. 打开 https://www.pushplus.plus/ 用微信扫码登录
3. 首页会显示一串 **token**（32位），复制发给我
4. （可选）在公众号里绑定，确保能收到消息

## 拿到这两样后我来做

- 创建 GitHub 仓库并上传监控脚本和定时任务
- 把 PushPlus token 存进仓库 Secrets（安全，不明文显示）
- 启用 Actions，手动触发一次验证能收到微信测试消息
- 之后它就 7×24 自动跑，有号推微信

## 项目文件

| 文件 | 作用 |
|---|---|
| `monitor.py` | 查号 + 去重 + 微信推送脚本（纯标准库） |
| `.github/workflows/monitor.yml` | 每 5 分钟定时触发 |
| `state.json` | 记录已通知的号，防止重复推送 |
| `README.md` | 本说明 |

## 你随时可以做的

- 在仓库 Actions 页面点 **Run workflow** 手动查一次
- 改 `monitor.yml` 里的 cron 调整频率（GitHub 最快 5 分钟）
- 在 Settings → Secrets 更新 PushPlus token
