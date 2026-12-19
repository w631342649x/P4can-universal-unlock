# P4CAN stable.1（中文后台 · 防重启 + 毫秒级注入）

本分支 `stable-tlssc` 在上游主线 v3.35.3 之上只增加「TLSSC 免重启」与上电抢发，其余主线代码一行未改。

## 组成

- 基座：`06066060606060/P4can-universal-unlock` v3.35.3（本仓库即其 fork）
- `tlssc_norestart.h`：TLSSC 免重启，取自 `VictorHall6055/P4can-universal-noreboot-plus` v3.35.3.10，另加上电抢发（`tlssNrFastArm` / `tlssNrFastTransmit`，本分支自行实现）
- `tlssc_nr_web.h`：后台接口 `/api/tlssc-nr/status`、`/api/tlssc-nr/set`
- `P4-CAN-Universal-v3.35.3.ino`：启动免重启任务；毫秒级注入启用时，Wi-Fi 与蓝牙延后 2 秒启动
- `zh-CN/tlssc_nr_panel.zh-CN.html` + `tools/prepare_chinese_build.py`：中文后台的「TLSSC 免重启」面板，在打包中文版时注入上游页面，上游页面文件本身不改

`can_runtime.h`、`web_api.h`、`zh-CN/dashboard_source.zh-CN.html` 均保持上游原样。

## 编译（中文版）

需要 Python 3 与 arduino-cli，ESP32 开发板核心版本 3.3.12。

```
python tools/prepare_chinese_build.py --project . --destination build_zh --output-root .
arduino-cli compile -b "esp32:esp32:esp32p4:ChipVariant=postv3,FlashSize=32M,PartitionScheme=app3M_fat9M_16MB,PSRAM=enabled,USBMode=hwcdc,CDCOnBoot=cdc,FlashMode=qio" <上一步输出的目录>
```

输出目录里的 `.ino.merged.bin` 是 32MB 整包，`.ino.bin` 是 OTA 包，仅适用于 32MB 的 REV3.X 板（ESP32-P4 C5 / C6）。

整包刷写：地址 `0x0`，Flash 大小 32MB，模式 `dio`，频率 `80m`，先擦除整片。

## 使用

1. 后台「设置 → CAN GPIO」按载板实际接线修改（默认 20/21、22/23、26/27）。
2. 「设置 → TLSSC 免重启」里打开三个开关：被封车辆、TLSSC 恢复、免重启补发。
3. 新板里没有缓存时面板显示「等待首帧」。让车辆上电发一次配置报文（0x331），缓存写入后，下一次上电才会抢发。
4. 面板里的「抢发首帧（上电后毫秒）」「抢发成功 / 失败」是抢发是否生效的直接读数。

只支持标准 Model 3 / Y；Model Y L 上三个开关不可用。

## 说明

- 毫秒级注入只在底盘总线上已经有报文时才发。总线没醒时发一帧会被硬件反复重传，直到控制器进入总线关闭状态。
- 本分支不含 plus 版 v3.35.3.11 及之后的功能与修复（那些版本未公开源码）。
- 本分支的固件已编译通过并校验过整包结构，但尚未上车或上台架验证。
- 上游代码与免重启模块的著作权归各自原作者，请保留其许可证与出处标注。
