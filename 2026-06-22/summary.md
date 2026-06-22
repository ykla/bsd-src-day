# FreeBSD 变更日志

**覆盖范围**: 2026-06-22 (过去 24 小时, UTC+8)

---

## 重要合并 (Important Merges)

- **[freebsd-src]** LinuxKPI: 802.11: add/change rate related tracing
  - Author: Bjoern A. Zeeb
  - Hash: `42cf2798`

- **[freebsd-src]** LinuxKPI: 802.11: add function to update some rate related fields
  - Author: Bjoern A. Zeeb
  - Hash: `0d3cd546`

- **[freebsd-src]** LinuxKPI: 802.11: add 11g check to lkpi_ic_getradiocaps()
  - Author: Bjoern A. Zeeb
  - Hash: `d4a529ad`

## 稳定性与可靠性 (Stability & Reliability)

- **[freebsd-src]** LinuxKPI: 802.11: introduce TRACE_RATES()
  - Author: Bjoern A. Zeeb
  - Hash: `b58d8df5`

- **[freebsd-src]** x86/ucode.c: supposedly fix i386 compilation
  - Author: Konstantin Belousov
  - Hash: `f4cd9913`

- **[freebsd-src]** gss_impl.c: Fix a nfsd hang when the kgssapi.ko is loaded, but no gssd
  - Author: Rick Macklem
  - Hash: `455c354d`

## 安全与依赖 (Security & Dependencies)

- **[freebsd-doc]** Documentation: Remove manual pages
  - Author: Sergio Carlavilla Delgado
  - Hash: `6fc2900c`

- **[freebsd-ports]** security/courier-authlib: Update to 0.73.0
  - Author: Guido Falsi
  - Hash: `d0cefe49`

- **[freebsd-ports]** security/vuxml: Fix month error on latest MariaDB entry
  - Author: Bernard Spil
  - Hash: `1326b4fc`

## 待跟进事项 (Follow-up Items)

- **[freebsd-src]** LinuxKPI: 802.11: adjust timing of sync_from_ni in lkpi_sta_assoc_to_run()
  - Author: Bjoern A. Zeeb
  - Hash: `75aadc90`

- **[freebsd-src]** LinuxKPI: 802.11: track bandwidth/rx_nss change in lkpi_sta_sync_from_ni()
  - Author: Bjoern A. Zeeb
  - Hash: `53d9c14a`

- **[freebsd-src]** LinuxKPI: 802.11: consider emulate_chanctx in lkpi_sync_chanctx_cw_from_rx_bw()
  - Author: Bjoern A. Zeeb
  - Hash: `cff565a4`

---

## 需要关注 (Needs Attention)

- **freebsd-doc**: Documentation: Remove manual pages (`6fc2900c`)
- **freebsd-src**: LinuxKPI: 802.11: introduce TRACE_RATES() (`b58d8df5`)
- **freebsd-src**: LinuxKPI: 802.11: add/change rate related tracing (`42cf2798`)


---
*报告生成时间: 2026-06-22 09:02:06 UTC+8*
