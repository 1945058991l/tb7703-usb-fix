#!/usr/bin/env python3
"""注入三处 USB 修复到 msm8916-mainline/linux v6.12.1-msm8916 源码树。
运行目录 = 内核源码树根目录。
"""
import os

# ---------- 补丁1: ci_hdrc_msm.c 加 FORCE_VBUS flag ----------
p = 'drivers/usb/chipidea/ci_hdrc_msm.c'
s = open(p).read()
old = '''\tci->pdata.flags\t= CI_HDRC_REGS_SHARED | CI_HDRC_DISABLE_STREAMING |
\t\t\t  CI_HDRC_OVERRIDE_AHB_BURST |
\t\t\t  CI_HDRC_OVERRIDE_PHY_CONTROL;'''
new = '''\tci->pdata.flags\t= CI_HDRC_REGS_SHARED | CI_HDRC_DISABLE_STREAMING |
\t\t\t  CI_HDRC_OVERRIDE_AHB_BURST |
\t\t\t  CI_HDRC_OVERRIDE_PHY_CONTROL |
\t\t\t  CI_HDRC_FORCE_VBUS_ACTIVE_ALWAYS;'''
if old not in s:
    raise SystemExit('PATCH1 FAILED: flags block not found in ' + p)
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('PATCH1 OK: FORCE_VBUS flag added')

# ---------- 补丁2: ci_hdrc_msm.c notify_event 强制 SESS_VLD ----------
# 在 CONTROLLER_RESET_EVENT 里, 无条件设置 SESS_VLD_CTRL (device/peripheral 上拉需要)
p = 'drivers/usb/chipidea/ci_hdrc_msm.c'
s = open(p).read()
old = '''\t\tif (!IS_ERR(ci->platdata->vbus_extcon.edev) || ci->role_switch) {
\t\t\thw_write_id_reg(ci, HS_PHY_GENCONFIG_2,
\t\t\t\t\tHS_PHY_SESS_VLD_CTRL_EN,
\t\t\t\t\tHS_PHY_SESS_VLD_CTRL_EN);
\t\t\thw_write(ci, OP_USBCMD, HSPHY_SESS_VLD_CTRL,
\t\t\t\t HSPHY_SESS_VLD_CTRL);

\t\t}'''
new = '''\t\t/* Force SESS_VLD in all modes: msm8916 tablets have no working
\t\t * VBUS extcon; without this D+ never gets pulled up in peripheral. */
\t\t{
\t\t\thw_write_id_reg(ci, HS_PHY_GENCONFIG_2,
\t\t\t\t\tHS_PHY_SESS_VLD_CTRL_EN,
\t\t\t\t\tHS_PHY_SESS_VLD_CTRL_EN);
\t\t\thw_write(ci, OP_USBCMD, HSPHY_SESS_VLD_CTRL,
\t\t\t\t HSPHY_SESS_VLD_CTRL);
\t\t}'''
if old not in s:
    raise SystemExit('PATCH2 FAILED: SESS_VLD block not found')
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('PATCH2 OK: SESS_VLD forced')

# ---------- 补丁3: phy-qcom-usb-hs.c set_mode 手动 D+ 上拉 ----------
p = 'drivers/phy/qualcomm/phy-qcom-usb-hs.c'
s = open(p).read()
old = '''\t\tret = ulpi_write(uphy->ulpi, ULPI_USB_INT_EN_RISE, val);
\t\tif (ret)
\t\t\treturn ret;
\t\tret = ulpi_write(uphy->ulpi, ULPI_USB_INT_EN_FALL, val);
\t} else {'''
new = '''\t\tret = ulpi_write(uphy->ulpi, ULPI_USB_INT_EN_RISE, val);
\t\tif (ret)
\t\t\treturn ret;
\t\tret = ulpi_write(uphy->ulpi, ULPI_USB_INT_EN_FALL, val);

\t\t/* Force D+ pull-up in device mode without VBUS extcon,
\t\t * mirroring downstream ci13xxx_msm_connect(): assert
\t\t * VBUSVLDEXT and VBUSVLDEXTSEL in ULPI_MISC_A.
\t\t */
\t\tif (mode == PHY_MODE_USB_DEVICE || mode == PHY_MODE_USB_OTG) {
\t\t\tret = ulpi_write(uphy->ulpi, ULPI_SET(ULPI_PWR_CLK_MNG_REG),
\t\t\t\t\t ULPI_PWR_OTG_COMP_DISABLE);
\t\t\tif (ret)
\t\t\t\treturn ret;
\t\t\tret = ulpi_write(uphy->ulpi, ULPI_SET(ULPI_MISC_A),
\t\t\t\t\t ULPI_MISC_A_VBUSVLDEXTSEL |
\t\t\t\t\t ULPI_MISC_A_VBUSVLDEXT);
\t\t\tif (ret)
\t\t\t\treturn ret;
\t\t}
\t} else {'''
if old not in s:
    raise SystemExit('PATCH3 FAILED: set_mode block not found')
s = s.replace(old, new, 1)
open(p, 'w').write(s)
print('PATCH3 OK: manual D+ pullup added')

print('All USB patches applied successfully')
