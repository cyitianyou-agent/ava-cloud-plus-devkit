# 安装与更新指南

新增 AVA CR 报表助手及多客户端分发尚记在 `[Unreleased]`，其工作区应用引用、独立 Codex 市场及其他宿主路径见 [AVA CR 分发说明](AVA_CR_DISTRIBUTION.md)。根市场第三项为工作区连接，独立直连版本只在专属客户端目录中提供，同一宿主选择一项。

以下说明适用于 `0.3.0` 起的多插件 marketplace：Cloud+ 与报表分别安装。`0.2.0` 及更早标签仍是单插件布局。

## 从 GitHub 安装

注册市场：

```powershell
codex plugin marketplace add cyitianyou-agent/ava-cloud-plus-devkit --ref main
```

开发 Cloud+ 业务模块：

```powershell
codex plugin add ava-cloud-plus-devkit@ava-cloud-plus-devkit
```

需要 Crystal/Jasper 报表迁移时另装，也可以只安装此插件：

```powershell
codex plugin add crystal-reports-to-jasper@ava-cloud-plus-devkit
```

安装后新建 Codex 任务，使所选插件的 Skill 进入新任务。两个插件不要求同时安装。

## 从单插件版本迁移

1. 升级到 `0.3.0` 或更高版本时，运行 `codex plugin marketplace upgrade ava-cloud-plus-devkit` 刷新 Git 市场快照。
2. 重新安装所需插件。Cloud+ 插件仍叫 `ava-cloud-plus-devkit`，其源目录由根目录改为 `plugins/ava-cloud-plus-devkit/`。
3. 使用报表的用户另装 `crystal-reports-to-jasper`。原 `converting-crystal-reports-to-jasper` Skill 名称保留，但所属插件已改变。
4. 新建任务。已打开任务或旧插件快照可能仍显示旧的报表能力，不应把它当作新版插件内容。

本次没有替用户修改全局配置、卸载插件或清理缓存。若旧版本曾用稀疏拉取只包含根 `skills/`，需要调整该配置以包含新的 `plugins/` 和市场清单；常规完整拉取无需此操作。

## 获取已发布更新

```powershell
codex plugin marketplace upgrade ava-cloud-plus-devkit
codex plugin add ava-cloud-plus-devkit@ava-cloud-plus-devkit
codex plugin add crystal-reports-to-jasper@ava-cloud-plus-devkit
```

仅执行所需插件的安装命令。`marketplace upgrade` 刷新 Git 来源，不用于刷新本地目录；后台刷新策略由客户端控制。

## 固定版本

CLI 支持 `owner/repo@ref` 或 `--ref`。例如旧版本可固定为：

```powershell
codex plugin marketplace add cyitianyou-agent/ava-cloud-plus-devkit --ref v0.2.0
```

该标签是拆分前单插件版本，不包含独立报表插件或纵向 Skill。需要固定拆分后的首个版本时使用 `v0.3.0`。

## 本地开发

先在仓库根运行校验和测试：

```powershell
python scripts/validate.py
python -m unittest discover -s scripts/tests
```

尚未注册同名市场时，在仓库根注册本地来源并安装所需插件：

```powershell
codex plugin marketplace add .
codex plugin add ava-cloud-plus-devkit@ava-cloud-plus-devkit
codex plugin add crystal-reports-to-jasper@ava-cloud-plus-devkit
```

已有同名 Git 市场时先运行 `codex plugin marketplace list` 核对来源，不盲目覆盖或移除其他注册。本地重装后新建任务；如果客户端仍使用旧快照，通过客户端支持的更新/重装流程处理，不手工改缓存，也不为缓存刷新擅自升级仓库版本。

## 常见问题

- **插件不存在**：确认所用分支或标签为 `v0.3.0` 或更高版本，并包含拆分后的市场清单。
- **新版 Skill 没有出现**：检查插件来源、所选插件和重新安装结果，并新建任务。
- **只装 Cloud+ 后没有报表**：这是新插件边界；报表在独立插件中。
- **仅装报表能否使用**：可以。RPT 二进制提取仍依赖目标环境已有能力；没有该能力时按 Skill 提供 RptToXml XML。
- **仓库 owner 改变**：同步 README、本文档和 `plugins/*/.codex-plugin/plugin.json` 中的 URL。

命令形态已用本机 `codex plugin marketplace add --help`、`marketplace upgrade --help` 和 `plugin add --help` 核对。源码校验不等于已执行客户端安装或远程发布。
