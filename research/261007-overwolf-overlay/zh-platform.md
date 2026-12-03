# zh-platform

Raw notes, Chinese-language sources only. Scope: Overwolf platform, approval, tech stack. Date: 2026-10-07.

## Verdict

Chinese web has **almost no primary Overwolf developer content**. No CSDN/掘金/知乎/V2EX post found by anyone who
shipped an Overwolf app. What exists: SEO/AI-generated rewrites of official READMEs, old funding news, and
adjacent (useful) material on plain-Electron overlays and Electron+Python packaging. Rely on EN sources for
approval timing, ow-electron, CSP and licensing.

## Findings

| # | Claim | Source | Date | Conf. |
|---|-------|--------|------|-------|
| 1 | Unpacked app loading needs a whitelisted dev account ("只需成为Overwolf的开发者白名单成员") | [CSDN gitblog](https://blog.csdn.net/gitblog_00038/article/details/139980262) | 2024-06 (stale, SEO rewrite of sample-app README) | low |
| 2 | Revenue share 70% to creator on ads/subscriptions | [GameLook](http://www.gamelook.com.cn/2021/11/461257/) | 2021-11 (STALE) | low |
| 3 | Overwolf client had no Chinese UI ("各种好用，就是没有中文") | [知乎](https://www.zhihu.com/question/264715675) | 2020-2022 (STALE) | low |
| 4 | Always-on-top window cannot cover exclusive fullscreen; borderless is a normal window | [知乎专栏](https://zhuanlan.zhihu.com/p/1919089544671768710), [CSDN问答](https://ask.csdn.net/questions/9028918) | 2025 | medium |
| 5 | DLL-injection overlays (goverlay) work with Electron/Qt/CEF, DX9-12, but "many games block DLL injection" | [gitcode goverlay](https://gitcode.com/gh_mirrors/go/goverlay), [知乎](https://zhuanlan.zhihu.com/p/45438134) | 2018 / undated | medium |
| 6 | Electron + PyInstaller exe: launch with `child_process.execFile`, `use_reloader=False`, kill on window close | [博客园](https://www.cnblogs.com/guanfuchang/p/15322947.html) | 2021-09 | medium |
| 7 | Chinese TFT tools are plain Electron, not Overwolf (TFT-Hextech-Helper, vtft, tft-overlay) | GitHub READMEs | 2020-2026 | high |
| 8 | TFT-Hextech-Helper (737 stars, pure vision) is **currently unusable** pending S18 new-architecture adaptation in October | [GitHub](https://github.com/WJZ-P/TFT-Hextech-Helper) | pushed 2026-10-01 | high |
| 9 | GitHub repo search "overwolf 云顶之弈", "overwolf 插件", "英雄联盟 overwolf" returns 0 repos | GitHub search API | 2026-10-07 | high |
| 10 | Plain Electron transparent + click-through + global hotkey + 127.0.0.1 WebSocket all work on Win10/Electron 44 (non-game project) | [GitHub issue](https://github.com/CometDash77/youtubesub/issues/193) | 2026-10-06 | low |

## Implications for the thesis overlay

| Question | What ZH sources say |
|----------|---------------------|
| Whitelist / approval time | Nothing beyond "must be whitelisted". No duration reports |
| Unpacked app on playtesters' machines | Not covered |
| Store QA duration | Not covered |
| Native vs ow-electron | Not covered; ow-electron has zero Chinese write-ups |
| Exclusive fullscreen | Only injected overlays draw there; plain topmost windows need borderless |
| Python backend integration | Only generic Electron pattern: bundle PyInstaller exe, `execFile`, talk over localhost |
| Costs / licence / mandatory ads | Only the 2021 "70%" figure |
| Effort reports | None |

## Retrieval caveats

| Issue | Detail |
|-------|--------|
| Search tool is US-only | Chinese queries mostly returned dev.overwolf.com English pages |
| Baidu / Sogou / Bing CN | Captcha or empty when fetched directly |
| CSDN, 知乎 | 521 / 403 direct; read through r.jina.ai proxy |
| `gh` CLI | Not installed; used unauthenticated GitHub search API |
| Tieba, web.archive.org | Unfetchable |
| Quality | `gitblog_*` CSDN posts and CSDN问答 answers are machine-generated; treat as weak |

## Unresolved

- Whitelist turnaround and whether playtesters need whitelisted accounts.
- Whether ow-electron overlay injects into the new standalone TFT client.
- Overwolf terms for a non-commercial academic app (ads mandatory?).
- Whether Overwolf reaches Chinese-region clients at all (irrelevant unless playtesters use 国服).

## Related

- [vanguard-risk](../vanguard-risk.md)
- [prior-art](../prior-art.md)
- [set-data](../set-data.md)
- [vision-stack overview](../vision-stack/overview.md)
- [open-questions](../open-questions.md)
