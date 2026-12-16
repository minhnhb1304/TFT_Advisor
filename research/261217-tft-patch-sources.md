# Nguon du lieu loi theo tung patch (Set 18, 18.2 -> 18.6)

Research low (EN + ZH) + kiem tra truc tiep web.archive.org, 2026-12-17. Chi tiet: [261217-tft-patch-sources/](261217-tft-patch-sources/).

## Ket luan

- **Dung duoc ngay:** web.archive.org luu NGUYEN payload API bang tier:
  - TFT Academy `/api/tierlist/augments?set=18`: 17/09 (18.2), **26/09** va 03/10 (18.3). Du theo bac loi va theo vong (2-1/3-2/4-2/All).
  - MetaTFT `/tft-stat-api/augments_tiers`: **26/09** (18.3), 29/10 (18.5), 06/12.
  - Ban luu tho: [wayback/](261217-tft-patch-sources/wayback/). Dung `data/patches/18.3` bang `scripts/build_patch_from_wayback.py`.
- Kiem chung: ban 17/09 khop file `data/patches/18.2/augment_tiers.json` (crawl 15/09) 240/245 loi.
- CDragon theo phien ban 16.18-16.24 = mo ta + chi so loi tung patch (18.2 = 16.18, 18.3 = 16.19).
- Patch notes Riot (`teamfighttactics.leagueoflegends.com/.../teamfight-tactics-patch-18-N`) co muc AUGMENTS cho 18.2-18.4.
- op.gg buff-and-nerf, seemeta, blitz: nay chi hien Set 19; ban cu chi con qua Wayback (chua thu).
- Doi hinh meta 18.3: khong co ban luu dung endpoint (TFT Academy comps khong luu; MetaTFT chi luu `comps_data`/`comps_stats`) -> giu 18.2.

## Thay doi 18.2 -> 18.3 (TFT Academy, All)

21 loi doi bac, vd Qua Tang Them / + B -> A; Khu Giao Dich, Tiem Nang Ren, Luyen Kim Di Dong S -> A; Chung Ta Doan Ket B -> S.

## Related

- [261216-tft-orb-value.md](261216-tft-orb-value.md)
