# demos/userpromptsubmit-attachments

本地夹具：只读 `prompt` 的 `UserPromptSubmit` 钩子，看不到随提示一起发送的图片和文档。Claude Code 2.1.348 起，这类钩子的输入多了 `attachments` 数组，列出随提示发送的图片和文档；每项有 `type`（`image` 或 `document`），可以带 `media_type` 和保存下来的图片的 `file_path`。用 `@` 这类按路径引用的文件不在里面。

依据：changelog 2.1.348 的 Added 一条；Hooks 参考页「UserPromptSubmit input」一节（2026-12-16 08:30 前后，Asia/Shanghai 核对）。

不联网，不运行 Claude Code。样例输入是按文档点名的字段构造的示意，不是从真实会话抓下来的。截图内容在夹具里用一个文本文件代替，代表「图片已被 OCR 成文字」这一步，不代表钩子能直接读懂图片。

对照组：
- 密钥写在提示文本里：只看文本的钩子本来就能拦。
- 2.1.347 发了截图：钩子输入里没有 attachments，只看文本的钩子和「看附件」的钩子都放行。
- 2.1.348 发了截图：attachments 列出图片和路径，「看附件」的钩子读到内容后拦下，只看文本的钩子仍放行。
- 2.1.348 用 `@shot.txt` 引用文件：文档说按路径引用的文件不列进 attachments，两种钩子都放行。

```bash
python3 run_demo.py
```

最后一行应为 `result=pass`。
