# mechfreq

[![tests](https://github.com/N1konikoni/mechfreq/actions/workflows/tests.yml/badge.svg)](https://github.com/N1konikoni/mechfreq/actions/workflows/tests.yml)

[English](README.md) | 简体中文

**这个振动峰是机器里哪个零件的？** 告诉 mechfreq 机器的转速、皮带、齿轮和轴承，再给它一段振动记录。它会算出每根轴、每条皮带、每对齿轮和每种轴承缺陷的特征频率，在频谱或包络谱里逐条查找，告诉你哪些高出噪声、高出多少。

**[在浏览器里直接试用](https://n1konikoni.github.io/mechfreq/?lang=zh)**，不用安装。也能打开你自己的 CSV、LabVIEW 或 MATLAB 文件，文件不会离开你的电脑。

[![在线演示：有裂纹的轴承、健康轴承、输送机传动，最后是自己的数据](https://raw.githubusercontent.com/N1konikoni/mechfreq/main/docs/img/demo.gif)](https://n1konikoni.github.io/mechfreq/?lang=zh)

适合三类人：手里有振动记录、却认不出某个峰的设备维护工程师；需要 BPFO、BPFI 等轴承频率和对应谱图的学生；想把故障频带特征整理成表格的人。

## 安装并得到第一个结果

需要 Python 3.11 或更新版本。

```bash
python -m pip install https://github.com/N1konikoni/mechfreq/archive/refs/heads/main.zip
```

安装包自带三段记录，其中两段是实测的。下面这条命令会依次分析它们，并把图、表格和输入文件放进 `mechfreq-demo` 文件夹：

```console
$ mechfreq demo
```

第一段来自外圈切出裂纹的 6205 轴承，最强的五条谱线是：

```text
label             line_hz    found_hz   amplitude  snr_db  also
brg 1xBPFO        89.2772     90.0000      0.2933    45.3
brg 2xBPFO       178.5544    180.0000      0.2497    43.1
brg 5xBPFO       446.3860    450.0000      0.1786    41.7
brg 2xBPFI       269.2856    270.0000      0.2116    41.7  brg 3xBPFO
brg 4xBPFO       357.1088    360.0000      0.1968    41.1
```

BPFO 是外圈故障频率，它的 1 到 5 倍全都在。如果装好后提示找不到 `mechfreq`，改用 `python -m mechfreq`。

## 分析自己的记录

用一个文本文件描述机器，这里叫 `machine.toml`。只有一个轴承时这样写就够了：

```toml
shafts = ["shaft"]

[reference]
shaft = "shaft"
rpm = 1492.8

[bearing.brg]
shaft = "shaft"
geometry = { n = 9, d = 7.8, D = 38.5, contact_deg = 0 }    # 滚动体个数、滚动体直径、节圆直径、接触角
```

然后指定振动记录。文件里没有时间列时，要给出采样率：

```bash
mechfreq annotate machine.toml recording.mat --fs 51200 --envelope --band 1000 5000
```

图和表格会写在记录文件旁边。皮带和齿轮怎么写、支持哪些文件格式、频带怎么选，见[使用指南](docs/guide.md)（英文）。

## 在 Python 里使用

```python
import mechfreq as mf

machine = mf.load("mechfreq-demo/conveyor.toml")            # 电机、V 带、两级齿轮、三个轴承
signal = mf.read_signal("mechfreq-demo/conveyor_signal.csv")
spectrum = mf.envelope_spectrum(signal, band=(2000, 4000))
for m in mf.match(spectrum, mf.lines(machine, sidebands=0)):
    if m.present:
        print(f"{m.line.label:16s} {m.found_hz:7.2f} Hz  {m.snr_db:.1f} dB")
```

```text
motor_de 1xBPFO    88.50 Hz  32.6 dB
motor_de 2xBPFO   177.00 Hz  28.9 dB
motor_de 3xBPFO   265.25 Hz  25.4 dB
motor_de 2xBPFI   265.25 Hz  24.7 dB
```

`mf.plot` 把这些谱线画在谱图上，`mf.band_power` 为每条谱线给出一个频带功率特征，可以直接用于分类器。

## 结果有多可信

算出的频率与 MathWorks 和 CWRU 的参考值一致。判断哪个零件坏了要难得多。用默认设置分析三个试验台的 205 段公开记录，谱线最强的零件正好是损坏零件的次数如下：

| 试验台 | 损伤来源 | 说对零件 | 故意用错轴承尺寸时 | 健康记录里也出现故障频率谱线 |
|---|---|---|---|---|
| HUST | 线切割裂纹 | **40/42** | 31 % | 11/15 |
| CWRU | 电火花加工的凹坑 | **72/105** | 34 % | 4/8 |
| UORED | 自然损伤，运行至失效 | **3/15** | 31 % | 14/20 |

- mechfreq 只报告有哪些谱线，不判断机器是否健康。最后一列说明了原因：故障频率上有谱线，不等于有故障。
- 轴承尺寸必须准确。把论文给出的尺寸换成产品目录上的常见值，HUST 的结果就降到 29/42。
- 只适用于恒定转速，不支持行星齿轮。
- 还没有用现场运行的设备验证过。

验证规则、所有失败的情况和可以重复验证的脚本，见[验证报告](docs/VALIDATION.md)（英文）。

## 更多内容

- [使用指南](docs/guide.md)：文件格式、机器文件、全部选项、约定和限制（英文）
- [验证报告](docs/VALIDATION.md)和[逐条记录的结果](docs/validation_results.csv)
- [设计说明](docs/DESIGN.md)和[更新记录](CHANGELOG.md)
- [反馈错误结果或参与开发](CONTRIBUTING.md)，中文也可以

## 引用与许可证

点 GitHub 页面上的 “Cite this repository” 即可得到引用格式，内容来自 [CITATION.cff](CITATION.cff)。代码采用 [MIT 许可证](LICENSE)。`examples/` 里的两段实测记录来自 HUST 轴承数据集，采用 CC BY 4.0，[出处见此](examples/README.md)。
