# 贡献指南

## 开发约定

- 插件放在 `plugins/<plugin-name>/`，同目录 `.codex-plugin/plugin.json` 为其 manifest。
- Skill 放在 `plugins/<plugin-name>/skills/<skill-name>/`，目录名必须与 frontmatter 的 `name` 一致。
- 每个插件必须可独立分发；相对文件引用不能越过所属插件边界。同插件的纵向入口可以按需引用横向规范。
- Cloud+ 保留横向技能，以单对象入口说明跨层对应，以交付入口协调多对象和环境；避免重复维护同一规则或增加强制全阶段流程。
- 报表迁移是独立插件，不能要求 Cloud+ 代码库或技能作为前置条件。
- 模板和参考资料只提交可公开内容，不提交客户数据、报表凭据、数据库连接串或生成产物。
- 插件/Skill 新增、移除或迁移时，同步市场、归属校验、README 和 `CHANGELOG.md`。

## 提交前检查

```powershell
python scripts/validate.py
python -m unittest discover -s scripts/tests
git diff --check
```

使用 Conventional Commits，例如 `feat:`、`fix:`、`docs:` 或 `chore:`。PR 应说明影响的插件和 Skill、验证方式以及是否需要迁移。

版本统一由根 `VERSION` 管理；只有准备发布时才运行版本脚本，不能为普通本地验证擅自升级版本。
