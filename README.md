# 京东云 RE-CS-08 固件

为京东云 RE-CS-08 提供 **ImmortalWrt** 和 **LEDE** 两套有线路由固件，均预装 LuCI Dockerman。

[固件下载](#固件下载) · [首次登录](#首次登录) · [源码与构建](#源码与构建)

## 固件下载

使用下表的固定下载链接。下载时请区分镜像用途。

| 镜像 | 用途 |
| --- | --- |
| `factory.bin` | 用于设备的首次刷写流程 |
| `sysupgrade.bin` | 用于从已运行的 OpenWrt 系统升级 |

| 固件 | 首次刷写 | 系统升级 |
| --- | --- | --- |
| ImmortalWrt | [factory.bin](https://github.com/vvoidon/OpenWrt-CI-JDC-ER2/releases/download/immortalwrt-re-cs-08/immortalwrt-qualcommbe-ipq53xx-jdcloud_re-cs-08-squashfs-factory.bin) | [sysupgrade.bin](https://github.com/vvoidon/OpenWrt-CI-JDC-ER2/releases/download/immortalwrt-re-cs-08/immortalwrt-qualcommbe-ipq53xx-jdcloud_re-cs-08-squashfs-sysupgrade.bin) |
| LEDE | [factory.bin](https://github.com/vvoidon/OpenWrt-CI-JDC-ER2/releases/download/lede-re-cs-08/openwrt-qualcommbe-ipq53xx-jdcloud_re-cs-08-squashfs-factory.bin) | [sysupgrade.bin](https://github.com/vvoidon/OpenWrt-CI-JDC-ER2/releases/download/lede-re-cs-08/openwrt-qualcommbe-ipq53xx-jdcloud_re-cs-08-squashfs-sysupgrade.bin) |

每套固件在自己的固定标签下更新。 [查看 Releases](https://github.com/vvoidon/OpenWrt-CI-JDC-ER2/releases)

## 首次登录

两套固件均使用管理地址 `192.168.10.1`，用户名为 `root`。管理地址由 [共享配置](config/management-ip.conf) 定义。

| 固件 | 初始密码 |
| --- | --- |
| ImmortalWrt | 留空 |
| LEDE | `password` |

首次登录后请设置新密码。

## 源码与构建

工作流每天北京时间 **04:00** 检查更新，有相关变更时自动构建。也可以在 GitHub Actions 中选择对应工作流手动运行。 [查看构建记录](https://github.com/vvoidon/OpenWrt-CI-JDC-ER2/actions)

- ImmortalWrt 使用 `owrt` 分支。 [源码](https://github.com/VIKINGYFY/immortalwrt/tree/owrt) · [工作流配置](.github/workflows/immortalwrt.yml)
- LEDE 使用 `master` 分支。 [源码](https://github.com/coolsnowwolf/lede/tree/master) · [工作流配置](.github/workflows/lede.yml)
