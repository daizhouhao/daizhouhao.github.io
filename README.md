# daizhouhao.github.io

[主页](https://daizhouhao.github.io/)汇集[每日英文阅读](https://daizhouhao.github.io/daily/)、[过去的互联网摄影机](https://daizhouhao.github.io/pastwebsites/)、[翻棋](https://daizhouhao.github.io/dafanqi/)、[毛概刷题](https://daizhouhao.github.io/maogai-review/)和[入党考试错题复习](https://daizhouhao.github.io/party-exam-review/)。后三项由各项目仓库独立发布。

## 留言簿

首页的 `guestbook.js` 和 `guestbook.css` 负责显示和提交。访客无需登录，昵称留空时显示匿名，成功提交后直接公开。留言存储在独立的 Sites 云端服务中，不写入 Git 历史。打开[站主管理页](https://daizhouhao-guestbook.equalbaton1024.chatgpt.site/admin)并使用站主的 ChatGPT 账号登录后，可逐条删除。请勿把管理凭据写入前端。

## The Curious Mind

每天只将经过公开审阅的一篇主读和两篇备选写入 `daily/issues/YYYY-MM-DD.json`，字段参考首期公开版。日期以原刊为准，文章发布日期或期号无从确认时使用“未标明”。不存放原始聊天、私人反馈、个性化称呼、任务标识或内部引用。使用已核实的 HTTPS 原文链接，导读保留英文和中文。

在 main 分支新增一期 JSON 后，GitHub Actions 运行 `python .github/build_daily.py`，发布最新一期、日期固定页和往期目录，再比对线上三个页面。已存在的往期网页原样保留。手动重试可在 Actions 中运行 Publish The Curious Mind。
