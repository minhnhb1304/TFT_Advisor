# Button hierarchy / grouping / shortcut display (nguồn tiếng Trung)

4 iterations. Scope: chỉ button hierarchy, grouping, header actions, shortcut display.

## 1. Quy tắc tìm được (đã fetch)

| # | Rule | Nguồn |
|---|------|-------|
| R1 | Tối đa **1 primary button / button area**. "Không chắc chọn loại nào -> secondary là lựa chọn an toàn nhất" | [Ant Design 按钮规范](https://ant.design/docs/spec/buttons-cn) |
| R2 | Mức nhấn mạnh: primary > secondary > dashed > text > icon. 3 mức: cao (fill) / vừa (outline) / thấp (text, icon, không nền) | [B端组件|关于按钮的那些事儿](https://www.woshipm.com/?p=5707217), [按钮设计其实真的很简单](https://www.woshipm.com/pd/5430015.html) |
| R3 | "Một button area nên <= **5 nút**, dư đẩy vào 更多" | [按钮设计其实真的很简单](https://www.woshipm.com/pd/5430015.html) |
| R4 | Action tần suất thấp: dùng icon button hoặc hiện khi hover, tránh rối | cùng nguồn R3 |
| R5 | Toolbar xếp trái->phải: business action -> view control -> other (refresh, share, settings) -> overflow; co dần từ phải sang trái khi hẹp | [Ant Design 按钮规范](https://ant.design/docs/spec/buttons-cn) |
| R6 | Header: nhóm nút căn **phải**; thứ tự: 业务动作, 管理内容, 管理页面布局, 一般动作. Footer: tiến -> thay thế -> tiêu cực -> thoát | [人人都是产品经理 5420361](https://www.woshipm.com/pd/5420361.html) |
| R7 | Phân vùng: Header = thao tác toàn cục (đổi view, batch); Body = sửa trực tiếp nội dung; Footer = hoàn tất (save/cancel) | [woshipm 5430015](https://www.woshipm.com/pd/5430015.html) |
| R8 | Gom nút cùng loại thành nhóm (new/delete/edit vs import/export); dùng **khoảng trống** để tách nhóm, không dùng divider thừa | Ant buttons-cn + woshipm 5430015 |
| R9 | Icon-only button BẮT BUỘC tooltip. Icon+text tăng nhận biết. Text button dùng động từ/kết quả, không "OK/Cancel" | Ant buttons-cn, woshipm 5420361 |
| R10 | Thứ tự trong nhóm theo luồng: action ưu tiên trước, rủi ro/hủy sau | Ant buttons-cn |
| R11 | Spacing là bội số 8: 8 / 16 / 24 px (y = 8 + 8n); quan hệ càng gần càng sát | [Ant Design 亲密性](https://ant.design/docs/spec/proximity-cn) |
| R12 | Size: Large 36-40, Normal 32 (default B-end 28-40), Small 24; height = font x 2.4-2.5 làm tròn bội 4 | woshipm 5430015 + 5707217 |
| R13 | Đặt công cụ gần nội dung nó tác động (context tools): luôn-hiện nếu quan trọng, hover-hiện, toggle, progressive. Fitts: gần + lớn = dễ bấm | [如何运用费茨定律简化交互设计](https://www.woshipm.com/pd/5767652.html), [浅谈Web设计中的上下文工具](https://www.woshipm.com/ucd/197419.html) |

## 2. Shortcut display

- Tooltip hiện tên lệnh + phím tắt khi hover: chuẩn Office, và 剪映专业版 hiện phím tắt khi hover tool button ([剪映电脑版基础功能全解析](https://www.bilibili.com/opus/1181709192938913800), snippet, không fetch). Nguồn Office: [CSDN](https://blog.csdn.net/culintai3473/article/details/108780684) - fetch lỗi 521, chỉ snippet.
- Menu: phím tắt căn phải cùng dòng item (Tauri/WinForms pattern) - [Tauri 托盘菜单快捷键提示](https://juejin.cn/post/7485572202701586472) (snippet).
- Bảng tổng hợp phím tắt (panel có thể search/sort) là chuẩn Altium/Adobe: [Adobe Bridge 键盘快捷键面板](https://helpx.adobe.com/cn/bridge/desktop/get-started/keyboard-shortcuts-panel.html), [Altium 快捷键面板](https://www.altium.com/cn/documentation/altium-designer/shortcut-keys?language=zh-hans) (snippet).
- Android desktop guide: gom shortcut vào 1 helper thống nhất để discover ([Android 桌面键盘](https://developer.android.com/design/ui/desktop/guides/interaction/keyboard?hl=zh-cn)).
- Không tìm thấy nguồn zh nào khuyên inline badge `[F3]` trên nút. Inline badge = quyết định của ta, không có chuẩn zh nào xác nhận hay phản đối.

## 3. Theme toggle

- Chuẩn web: icon button (mặt trời/trăng) góc phải trên, có `title` + `aria-label`, không chôn trong menu ([web.dev 主题切换组件](https://web.dev/articles/building/a-theme-switch-component?hl=zh-cn), [Discourse 讨论](https://meta.discourse.org/t/button-on-header-to-toggle-dark-theme/96409?tl=zh_CN)).

## 4. Không xác nhận / lỗ hổng

- Snippet search nói "primary-secondary spacing 16px ngang, 8px dọc; link button tách 48/32px" - **chưa verify**, trang spacing Ant fetch được chỉ nói 8/16/24 chung, không có số riêng cho nút. Không dùng làm chuẩn.
- TDesign / Arco / Semi button guideline: search không trả được trang guideline; chưa có dữ liệu.
- WeGame 战绩/录像, 网易UU, OBS 中文: không tìm được nguồn dùng được. Chỉ có 剪映 (snippet).
- Thiếu nguồn "bật/tắt theo toggle vs nút hành động" riêng; Ant chỉ nói nhóm nút liền dính dễ nhầm với toggle -> tách rời.

## 5. Khuyến nghị cho app (rút từ R1-R13, là suy luận của tôi)

Hiện tại: header 4 outlined bằng nhau + 2 outlined cạnh bubble + Play filled. Vấn đề: 6 outlined cùng cấp, 2 nơi có "primary" ngầm.

1. Header: giữ **1 nút icon theme** (R-theme) + **1 nút "…"/Menu** gom `Open other video`, `Rescan video`, `Re-read cards [F3]` (R3, R4, R5: tần suất thấp -> overflow). Căn phải (R6). Nếu muốn giữ 1 cái lộ ra, chọn `Open other video` dạng text button.
2. Bỏ outline cho thao tác bảo trì. Header chỉ còn mức "thấp" (icon/text), đúng R2.
3. Panel phải: `Next screen [N]` là hành động chính của panel -> **1 primary** (R1). `Explain` -> secondary hoặc text button. Không để 2 outlined bằng nhau. Khoảng cách giữa 2 nút 8px; tách khỏi tab bằng 16px (R11).
4. `Play` filled giữ nguyên là primary của vùng video (mỗi *area* 1 primary, R1 nói "per button area"; panel video và panel phải là 2 area khác nhau - **rủi ro**: 2 primary trong cùng view; chấp nhận được vì hai vùng tách, nhưng nếu thấy ồn thì hạ `Next screen` về secondary đậm).
5. `-5s/+5s`: icon/text nhẹ, đặt sát `Play` (R8, R13: gần nội dung nó tác động).
6. Shortcut: tooltip hiện "Tên [phím]" trên mọi nút (R9). Inline badge chỉ cho **Next screen [N]** (hành động hay dùng nhất) - phần còn lại ẩn vào tooltip + panel `?` (liệt kê N, Shift+N, A, G, T, F3, Space). Không để badge trên 4 nút header (rối, vi phạm R4).
7. Nhóm: [video-level: Open/Rescan/Re-read] tách [theme] bằng khoảng trống 16-24px, không divider (R8, R11).

## Unresolved

- Có nên coi 2 vùng (video, panel) là 2 button area (cho phép 2 primary)? Nguồn zh không nói rõ.
- Inline badge phím tắt trên nút: không có chuẩn zh, cần thử nghiệm tự thân.
- Con số spacing riêng cho nút Ant chưa verify.
