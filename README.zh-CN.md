# mechfreq

[![tests](https://github.com/N1konikoni/mechfreq/actions/workflows/tests.yml/badge.svg)](https://github.com/N1konikoni/mechfreq/actions/workflows/tests.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25617365.svg)](https://doi.org/10.5281/zenodo.25617365)

[English](README.md) | 简体中文

机械传动系统的特征频率计算与谱峰匹配工具。根据转速、皮带、齿轮和轴承参数，计算转频、皮带通过频率、齿轮啮合频率及边带、轴承故障特征频率，并在实测振动信号的频谱或包络谱中查找对应谱峰，给出频率、幅值和信噪比。

支持命令行和 Python 调用。

**[在线演示](https://n1konikoni.github.io/mechfreq/?lang=zh)**：无需安装，可直接打开 CSV、LabVIEW 和 MATLAB 数据文件。数据在浏览器本地处理，不上传。

[![在线演示](https://raw.githubusercontent.com/N1konikoni/mechfreq/main/docs/img/demo.zh-CN.gif)](https://n1konikoni.github.io/mechfreq/?lang=zh)

## 安装

需要 Python 3.11 及以上版本。

```bash
python -m pip install mechfreq
```

## 快速开始

安装包附带三组示例数据，两组实测，一组仿真。运行：

```console
$ mechfreq demo
```

示例数据和分析结果（图、CSV 表格）保存在 `mechfreq-demo` 目录下。第一组是外圈有裂纹的 6205 轴承，信噪比最高的五条谱线如下：

```text
label             line_hz    found_hz   amplitude  snr_db  also
brg 1xBPFO        89.2772     90.0000      0.2933    45.3
brg 2xBPFO       178.5544    180.0000      0.2497    43.1
brg 5xBPFO       446.3860    450.0000      0.1786    41.7
brg 2xBPFI       269.2856    270.0000      0.2116    41.7  brg 3xBPFO
brg 4xBPFO       357.1088    360.0000      0.1968    41.1
```

外圈故障特征频率 BPFO 的 1～5 倍频全部出现。其中 3 倍频与 BPFI 的 2 倍频基本重合，列在 `also` 一栏。

如果提示找不到 `mechfreq` 命令，改用 `python -m mechfreq`。

## 分析自己的数据

新建 `machine.toml`，填写机器参数。单个轴承的写法：

```toml
shafts = ["shaft"]

[reference]
shaft = "shaft"
rpm = 1492.8

[bearing.brg]
shaft = "shaft"
geometry = { n = 9, d = 7.8, D = 38.5, contact_deg = 0 }    # 滚动体数、滚动体直径、节圆直径、接触角
```

运行分析：

```bash
mechfreq annotate machine.toml recording.mat --fs 51200 --envelope --band 1000 5000
```

| 参数 | 说明 |
|---|---|
| `--fs` | 采样率，单位 Hz。数据文件有时间列时可省略 |
| `--envelope` | 使用包络谱，用于轴承故障分析 |
| `--band` | 包络解调的带通范围，单位 Hz |

结果图和表格保存在数据文件所在目录。皮带和齿轮的写法、支持的文件格式、频带的选取方法见[使用指南](docs/guide.md)（英文）。

## Python 调用

```python
import mechfreq as mf

machine = mf.load("mechfreq-demo/conveyor.toml")            # 电机、V 带、两级齿轮、三个轴承
signal = mf.read_signal("mechfreq-demo/conveyor_signal.csv")
spectrum = mf.envelope_spectrum(signal, band=(2000, 4000))
for m in mf.match(spectrum, mf.lines(machine, sidebands=0)):
    if m.present:
        print(f"{m.line.label:16s} {m.found_hz:7.2f} Hz  {m.snr_db:.1f} dB")
```

输出：

```text
motor_de 1xBPFO    88.50 Hz  32.6 dB
motor_de 2xBPFO   177.00 Hz  28.9 dB
motor_de 3xBPFO   265.25 Hz  25.4 dB
motor_de 2xBPFI   265.25 Hz  24.7 dB
```

`mf.plot` 绘制带标注的频谱图，`mf.band_power` 计算各特征频率处的频带功率，可作为分类模型的输入特征。

## 验证结果

特征频率计算结果与 MathWorks 文档算例和 CWRU 公布的数据一致。

故障部位识别在三个公开轴承数据集上测试，共 205 条记录，全部使用默认参数。以平均信噪比最高的一组谱线对应的部位作为识别结果：

| 数据集 | 损伤类型 | 识别正确 | 轴承尺寸错误时（对照） | 正常轴承出现故障频率 |
|---|---|---|---|---|
| HUST | 线切割裂纹 | **40/42** | 31 % | 11/15 |
| CWRU | 电火花加工单点损伤 | **72/105** | 34 % | 4/8 |
| UORED | 自然损伤 | **3/15** | 31 % | 14/20 |

测试方法、失败案例和复现脚本见[验证报告](docs/VALIDATION.md)（英文）。

## 局限

- 只做谱线匹配，不做故障诊断。正常轴承也可能出现故障特征频率（见上表最后一列），需结合整组谐波判断。
- 对轴承尺寸敏感。HUST 数据集改用产品目录中的常见尺寸后，识别正确数降为 29/42。
- 仅适用于恒定转速，不支持行星齿轮。
- 只在实验室试验台数据上验证过，尚未用现场设备数据验证。

## 文档

- [使用指南](docs/guide.md)（英文）：文件格式、机器参数、命令选项、计算约定
- [验证报告](docs/VALIDATION.md)（英文）和[逐条结果](docs/validation_results.csv)
- [设计说明](docs/DESIGN.md)（英文）
- [更新日志](CHANGELOG.md)（英文）

问题反馈请提交 [Issue](https://github.com/N1konikoni/mechfreq/issues)，中英文均可。参与开发见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 引用

在 GitHub 仓库页面点击 “Cite this repository” 获取引用格式。DOI 为 [10.5281/zenodo.25617365](https://doi.org/10.5281/zenodo.25617365)，始终指向最新版本。

## 许可证

代码采用 [MIT 许可证](LICENSE)。`examples/` 中的两组实测数据取自 HUST 轴承数据集，采用 CC BY 4.0，来源见 [examples/README.md](examples/README.md)。
