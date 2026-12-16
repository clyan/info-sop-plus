# 在 Windows 上安装 Python 和 Node.js

> 用途：可直接复制给 AI 助手执行，或发给人照着操作。要求可重复执行，已安装的版本不要重复装或卸载。

## 一、先检测现状

打开 PowerShell（Win+X → Windows PowerShell），依次执行并记录结果：

```powershell
python --version
py --version
node -v
npm -v
```

如果命令能返回版本号，说明已安装，跳过对应安装步骤。

## 二、安装 Python 3

优先用 winget（Win10 1709+ / Win11 自带）：

```powershell
winget install -e --id Python.Python.3.12
```

若 winget 不可用：到 https://www.python.org/downloads/ 下载最新稳定版 64-bit installer，运行安装时务必勾选 **Add Python to PATH**，然后点 Install Now。

## 三、安装 Node.js LTS

优先用 winget：

```powershell
winget install -e --id OpenJS.NodeJS.LTS
```

若 winget 不可用：到 https://nodejs.org/ 下载 LTS 版 .msi 安装包，一路默认安装。

## 四、验证

关闭并重新打开 PowerShell（让环境变量生效），执行：

```powershell
python --version
pip --version
node -v
npm -v
```

四条都能输出版本号即安装成功。

## 五、常见问题处理

- 提示"不是内部或外部命令"：先重开终端；仍不行则检查 PATH 是否包含 Python 安装目录及其 Scripts 子目录、Node 安装目录，缺了就手动添加后重启终端。
- winget 报"找不到包"：改用官网安装包方式。
- 权限不足：右键 PowerShell → 以管理员身份运行，重试。

## 六、输出

用中文汇报：python / pip / node / npm 的最终版本号；如有失败项，说明失败原因和处理办法。
