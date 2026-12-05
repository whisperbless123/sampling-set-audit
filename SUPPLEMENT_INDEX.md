# Supplement index

编号按正文首现顺序；冻结指针与活动缺项分栏。活动项也列本轮快照的内容哈希，不将其视为完成。

| 编号 | 标题 | path @ commit | 冻结 / 活动项 | 原始 blob 内容 sha256 |
|---|---|---|---|---|
| S1 | Per-work literature facts | supp/literature_facts.md @ 9871b35d746855ccf9393d61208448f5d676225f | 待补：页码级缺项 | 2145828e8c958ee0695ed7c2d709689998e85ff2271ff36b4ca6dc132c9a4bce |
| S2 | 60-cell design table | supp/design_table.md @ 9871b35d746855ccf9393d61208448f5d676225f | 待补：cell_id 缺项；独立特征分解耗时见文内表及文末索引 | 2a72992503b6540a767fd7a89cb0256dc8960e0128cbb03cdee82e4fada9176c |
| S3 | Block D redraw counts | runs/block_D_summary.json @ cf8a7a25fc5986e73824a502f211706a36a7347d | 冻结 | b2593ea1afd3a7dbd47cffcbfd3d4f1488ae0ce14278eb30affc4db04fad0ab5 |
| S4 | Separation threshold formula and example | supp/delta_table.md @ 9871b35d746855ccf9393d61208448f5d676225f | 冻结 | 9c0b60424f5b3875ee35a6ec90a30e13a6c91143190160c41c30bf4f65876f01 |
| S5 | Preregistered robustness exits | runs/robustness_exits.md @ 958fb6f82e3d1481fece59e1a8bff6c7db99c343 | 冻结 | e50b76ff594913ee0cbe752f129bc86325c8ada28f5d15b01dba994eb8822418 |
| S6 | Threshold sensitivity | supp/threshold_sensitivity.md @ e58c9ffd4036cd452d7016cffc12643c29fde747 | 冻结 | be99f37c4c22adfd2eb9b07663a6eb8b0841f5c0edaba9070ece8b289cedae38 |
| S7 | Best-of-budget control | supp/best_of_budget.md @ 9871b35d746855ccf9393d61208448f5d676225f | 已披露；单元布尔不补，§2.2 另附指针 | ee3b956293f4de936af8a593ad1b69b600d23e8c0b188f7dfea6ef12c1220995 |
| S8 | DQN descriptive comparison | supp/dqn_descriptive_comparison.md @ 07ddda9ef9d7c08f0c5550f53d6b6d18e4fb82cd | 冻结 | 8eb7e8365f0d0903d30af3cc6da5af98bfb109dd6e94da8b2d570c979bafc14c |
| S9 | μ sensitivity strata | supp/mu_sensitivity_strata.md @ c9d14229cccc83cce16127ca3aca915b9877395c | 冻结 | e0dc18de8afb19001009b1ddce30a384e63cdd235ae9cd15e11613086546cc6d |

## Original and excerpt checksums

| Path | Original source commit | Original sha256 | Published excerpt sha256 |
|---|---|---|---|
| protocol/D0_experiment_protocol.md | 90f3204a476a0431e17de6c333a5b91fc0364807 | 33d02885962f3c00fff96e6a884b7696d80140e7a291d22b5fad4b947a40c850 | 5acc546ad74c557cee103a9006f4aec8ac0ad40868d85c9d47853dd47cc1b0c6 |
| runs/robustness_exits.md | 90f3204a476a0431e17de6c333a5b91fc0364807 | 8cc484e7cca7edf7b14a327907f8ae03abb098e54e86da0dce14e747cdccf08b | e50b76ff594913ee0cbe752f129bc86325c8ada28f5d15b01dba994eb8822418 |

## Supplemental diagnostics and interval tables

| Item | Path | Content sha256 | Notes |
|---|---|---|---|
| Paired NMSE intervals | `runs/paired_nmse_intervals.json` | `645fa22e994119d23347326cff0902f573eb10200200e6094579ae274f4c6c3d` | 135-row signed paired NMSE differences, $s_d$, 95% $t$-intervals ($n=10$), and $\rho=15\%$ `ddof0`/`ddof1` counts; table archived in `supp/effect_sizes_z.md` (§5) via `diagnostics/paired_nmse_intervals.py` |
| Single-thread timing | `runs/single_instance_timing.json` | `fa05f3221afa2453bef85a1542b20559d3d82041d4d3c863a9663c2756f8b9da` | Single-thread `G1_S1` ($N=100, k=10$) eigendecomposition, closed-form selection, and logged search runtime breakdown; summarized in `supp/design_table.md` via `diagnostics/single_instance_timing.py` |
