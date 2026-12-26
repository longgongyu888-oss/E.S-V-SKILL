"""Build the single-file edition from the native Agent Skills sources."""

import argparse
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "e-s-v"
GUIDES = (
    ("course-standards", "standards"),
    ("learning-goals", "goals"),
    ("source-selection", "sources"),
    ("learning-map", "map"),
    ("lesson-writing", "writing"),
    ("visual-media", "media"),
    ("coverage-delivery", "lessons"),
    ("practice", "practice"),
    ("course-templates", "templates"),
)
BUNDLED = ("assets/navigation.html","assets/reader.html","assets/quiz.html",
           "scripts/build_course.py","scripts/reader.py","scripts/check_links.py",
           "scripts/audit_course.py","scripts/make_word.py")
INTRO = """# E.S-V SKILL · 通用单文件

将本文件作为附件、知识文件或对话文字交给智能体，然后说“请按 E.S-V 教我这门课”。若要分次粘贴，先发送全部内容，再发出课程任务。本文件写给授课智能体，课程资料由学习者另行提供或选定。

正文与九份中文指南先说明教学与审核。能制作文件的助手可直接使用末尾的[成品模板与配套程序](#files)。只有在制作成品时才需要读取代码。学生无需手动填写数据或运行程序。

Attach this file, add it to the agent’s instructions, or paste its text. Then ask “Teach me this course using E.S-V.” Teach in the learner’s language.

"""


def render():
    front, _, body = (SKILL / "SKILL.md").read_text(encoding="utf-8").partition("\n---\n")
    if not front.startswith("---\n") or not body.startswith("\n# E.S-V SKILL\n"):
        raise ValueError("Unexpected SKILL.md front matter or title")
    body = body.removeprefix("\n# E.S-V SKILL\n").strip()
    listed = {name for name, _ in GUIDES}
    actual = {p.stem for p in (SKILL / "references").glob("*.md")}
    if listed != actual or len(listed) != len(GUIDES):
        raise ValueError(f"Check guide list and duplicates: {listed ^ actual}")
    if len({anchor for _, anchor in GUIDES}) != len(GUIDES):
        raise ValueError("Duplicate portable anchor")
    sections = []
    for filename, anchor in GUIDES:
        link = f"references/{filename}.md"
        if f"]({link})" not in body:
            raise ValueError(f"Missing guide link: {link}")
        body = body.replace(f"]({link})", f"](#{anchor})")
        guide = (SKILL / link).read_text(encoding="utf-8").strip()
        sections.append(f'<a id="{anchor}"></a>\n\n{guide}')
    if "](references/" in body or any("](references/" in part for part in sections):
        raise ValueError("Unresolved skill reference in portable edition")
    files = ["<a id=\"files\"></a>\n\n## 附录　成品模板与配套程序\n\n以下文件仅供具备文件能力的助手使用。各自保留为模板和程序，不作为课程材料交付。保持标明的子目录关系，按前文的制作和审查步骤使用。"]
    available = {p.relative_to(SKILL).as_posix() for p in SKILL.rglob("*") if p.suffix in (".html",".py")}
    if set(BUNDLED) != available or len(BUNDLED) != len(available):
        raise ValueError(f"Check template and script list: {available ^ set(BUNDLED)}")
    for name in BUNDLED:
        content = (SKILL / name).read_text("utf-8")
        if not content.endswith("\n") or "````" in content:
            raise ValueError(f"Unsafe portable fence or missing newline: {name}")
        kind = "html" if name.endswith("html") else "python"
        fence = chr(96)*4
        files.append(f"### {name}\n\n{fence}{kind}\n{content}{fence}")
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8").strip()
    return INTRO + "\n\n".join([body, *sections, *files, "## License\n\n" + license_text]) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check that the published edition is current")
    args = parser.parse_args()
    output = ROOT / "E.S-V.portable.md"
    content = render()
    if args.check:
        if not output.is_file() or output.read_text(encoding="utf-8") != content:
            raise SystemExit("Rebuild E.S-V.portable.md with this script")
        print(f"Portable edition matches the native skill with {len(GUIDES)} guides and {len(BUNDLED)} bundled files.")
    else:
        output.write_bytes(content.encode("utf-8"))


if __name__ == "__main__":
    main()
