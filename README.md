# TrendPack Pages — 免费托管站（GitHub Pages，$0）

热点 → 多平台内容包引擎（TrendPack）的**免费公开托管**：每天 01:00 UTC（北京 09:00）
GitHub Actions 自动跑 `main.py --once`（live 源 + fixture 兜底，模板模式无需 LLM key），
`sitegen.py` 渲染成静态站，GitHub Pages 直接发布。

- 站点：https://bruce0madao.github.io/trendpack-pages/
- 成本：$0（GitHub Actions 公共仓库免费额度 2000 min/月；本 job 约 2 min/天）
- 支付：无（总司令 12-26 裁定：不支付，纯免费自跑）
- 手动触发：GitHub → Actions → daily-publish → Run workflow

## 本地跑

```
python main.py --once        # 生成 data/packs/
python sitegen.py            # 渲染 site/
```

纯 stdlib，零依赖，Python 3.9+。
