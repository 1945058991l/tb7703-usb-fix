# msm8916 boot.img 云端编译包 (nt35590 屏 + USB D+ 上拉修复)

为 Lenovo TB-7703N (msm8916, nt35590 720p 屏) 编译 postmarketOS boot.img，
在今早成功的配置基础上，加入基于联想原厂 3.10 内核源码对比得出的 USB D+ 上拉修复。

## 与之前版本的区别

之前 `boot_diag_phosh.img` 能进 Phosh GUI 但 USB 不通。本包修正：

1. **内核补丁 1** (`ci_hdrc_msm.c`): flags 加 `CI_HDRC_FORCE_VBUS_ACTIVE_ALWAYS`
   —— peripheral 模式下 gadget 才会调用 `usb_gadget_vbus_connect()`
2. **内核补丁 2** (`ci_hdrc_msm.c`): 无条件设置 `SESS_VLD_CTRL`
   —— 原厂 `ci13xxx_msm_connect()` 的正确行为
3. **内核补丁 3** (`phy-qcom-usb-hs.c`): `set_mode()` 的 `!vbus_edev` 分支
   写入 `ULPI_MISC_A` 的 `VBUSVLDEXT|VBUSVLDEXTSEL` —— 手动上拉 D+
4. **DTB**: 删 USB 控制器 + PHY 节点的 extcon/vbus，`dr_mode=peripheral`
   —— 避免指向 disabled smb1360 导致 EPROBE_DEFER

## 关键：使用完整正确的内核配置

- 源码：`msm8916-mainline/linux` tag `v6.12.1-msm8916`（完整，binder 等齐全）
- 配置：`pmos_config.aarch64`（1944 项，含 `CONFIG_ANDROID_BINDER_IPC=y`）
- **不要**用本地 `D:/build_612` 的残缺配置（比正确内核小 6MB，缺 binder → 进不了 GUI）
- vermagic 保持 `6.12.1-msm8916`（LOCALVERSION 干净，与 ramdisk 模块匹配）

## 文件说明

- `.github/workflows/build.yml` — GitHub Actions 编译流程
- `apply_patch.sh` — 注入 nt35590 驱动 + USB 三处补丁 + 配置
- `usb_patch.py` — 三处内核源码补丁（已本地验证全部成功）
- `pmos_config.aarch64` — 完整的 postmarketOS 内核配置
- `panel-lenovo-nt35590.c` — nt35590 面板驱动
- `usb_dtb.bin` — 基于今早成功 DTB 改的 USB 修复版（56417 字节）
- `ramdisk.gz` — 今早成功的 ramdisk（MD5 c5f9bdcf，含正确 UUID 配套）
- `repack_bootimg.py` — 打包脚本，cmdline 与今早成功镜像完全一致

## 使用步骤

1. GitHub 创建新空仓库（public/private 均可）
2. 把本目录**所有文件**（含 `.github` 隐藏目录）上传/推到仓库根目录
   ```
   cd usb_cloud_build
   git init
   git add -A
   git commit -m "msm8916 usb fix build"
   git remote add origin <仓库URL>
   git push -u origin main
   ```
3. Actions 自动触发（或手动 Run workflow），等待约 10-20 分钟
4. 下载 artifact `boot_usb_fix`，解压得 `boot_usb_fix.img`
5. 刷入（lk2nd fastboot 会话）：
   ```
   fastboot erase boot
   fastboot boot lk2nd-msm8916.img      # 切 lk2nd 上下文
   fastboot flash boot boot_usb_fix.img
   fastboot flash userdata pmos_phosh_rootfs.img
   fastboot continue
   ```
6. 验证：进 Phosh GUI + 电脑端出现 USB 设备

## 本地已验证

- 三处 USB 补丁应用到 v6.12.1 源码：全部 OK
- 补丁后 C 代码括号平衡：OK
- DTB 反编译/重编译：OK，USB 节点 extcon 已删、peripheral 已设
- repack 脚本产出的 cmdline 与今早成功镜像：完全一致
