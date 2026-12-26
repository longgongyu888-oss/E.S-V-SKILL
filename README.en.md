# E.S-V SKILL

[中文说明](README.md) · [Design notes and source projects](docs/design-notes.md) · [Test record](docs/tests.md)

E.S-V teaches from the materials you choose. Start with your instructor’s slides and textbook, bring a problem, or ask for a reading list. Once you have chosen the materials for a course, the agent opens with a map that shows how the main questions fit together. You can ask for lessons in your preferred language.

[![Watch the E.S-V introduction with Chinese and English subtitles](media/E.S-V-intro.jpg)](https://raw.githubusercontent.com/longgongyu888-oss/E.S-V-SKILL/main/media/E.S-V-intro.mp4)

[Watch the 1 min 52 s introduction](https://raw.githubusercontent.com/longgongyu888-oss/E.S-V-SKILL/main/media/E.S-V-intro.mp4) · [MP4 on GitHub](media/E.S-V-intro.mp4) · [Chinese subtitles](media/E.S-V-intro.zh-CN.srt) · [English subtitles](media/E.S-V-intro.en.srt)

The animated guide shows how E.S-V turns a question into a worked example. It features synthesized Mandarin narration and on-screen subtitles in Chinese and English.

## Keep the course requirements across revisions

Start with “Use E.S-V to build a course from these materials.” The tutor reads the available course brief, sources and earlier work before asking for missing decisions. When you add slides, it carries forward your scope, goals, study order and exam format. A new session needs access to the same project or a short handover.

A full course opens with six links to the browser reader, course map, Word handout, workbook, worked solutions and interactive quiz. Eight searchable views cover the textbook, overlapping priorities, instructor notes, slide pages, question numbers, bilingual terms, original video links and corrections. The reader supports adjustable type, clickable diagrams and copyable source addresses. Practice includes topic sets, a weighted mock exam, chapter review and another attempt at missed questions. Learners can export and restore progress.

The tutor rereads each explanation from a beginner’s perspective, solves examples without the sources, checks the outputs and corrects defects before delivery. The [review criteria](skills/e-s-v/references/course-standards.md), [authoring guide](skills/e-s-v/references/course-templates.md) and [page templates](skills/e-s-v/assets/) ship with the skill.

## Choose a goal

The tutor asks about your experience with the topic, what you want to do, and whether you want a second stage. You can answer in your own words.

| Starting point | Goal | What the tutor does |
|---|---|---|
| Beginner | Hands-on work | Shows a finished example, explains each decision, then helps you check your own result on new inputs. |
| Beginner | Prepare for an assessment | Builds the concepts and explains a worked example before asking you to try another problem. |
| Prior knowledge | Review for a test | Uses your recent work to identify a gap or misconception, then checks it again under different conditions. |
| Prior knowledge | Explore research or improve an application | Compares the closest alternatives and their evidence. For an improvement, defines a fair test and a result that would change the decision. |

A second stage is optional. Ask to move from introductory lessons to exam review, or from a working example to testing an improvement. Without that choice, the tutor stays with your current goal. If you ask to read the full handout before practice, interactive questions wait until you are ready.

## Choosing research papers and reviews

For optional papers, E.S-V starts with two requirements. The journal must rank in the top 10% by Journal Impact Factor within the relevant category. The paper must also rank in the top 10% by citations among works in the same subfield, year and document type. Reviews and research articles have separate comparison groups.

You see the first results before choosing whether to keep, tighten or relax either threshold. The project records both thresholds and the comparison data for future updates. Missing ranks stay unverified. Instructor assignments and readings you explicitly require stay on a separate list. The tutor checks claims against the original sources. [Selection guide](skills/e-s-v/references/source-selection.md)

## Use it with your agent

Choose the setup your agent supports.

| Your agent can… | How to start |
| --- | --- |
| Load an Agent Skills directory | Download this repository. Use your agent’s skill import or installation feature to add the entire [e-s-v folder](skills/e-s-v/), keeping its references alongside SKILL.md. Start a new session if your host requires it, then select **e-s-v** in its skill picker or name it in your request. |
| Read an attached or local file | Download [E.S-V.portable.md](E.S-V.portable.md). Attach it to the chat or give the agent access to the file. Say “Use the attached E.S-V guide to tutor me in this course. Work in English.” Then describe your course and add any materials you have chosen. |
| Accept pasted text | Open the [standalone guide](E.S-V.portable.md) and paste its contents into the chat as instructions. Add “Apply this guide to the course I describe next.” Paste the relevant course excerpts in subsequent messages, keeping slide and page numbers. |

The portable file includes the teaching instructions and reference guides in one document. The guide is written in Chinese. You can request lessons, explanations and feedback in English or your preferred language. In a text-only chat, the agent can draw a visible map with branch characters and labelled arrows, then deliver the lesson and practice in the conversation. Web access enables it to verify video and reading links. File generation enables a DOCX handout for WPS. Ask the agent to identify which files it created and which pages or media it could open.

## Studying from the handout

Each worked example brings the question, essential figures, data and every subquestion together. The solution explains how to choose a method and what the answer means. Repeated definitions can be combined. Keep the conditions that change the answer. Test each example with the original materials and answer key closed.

Source links appear next to the claims they support. Each video has a linked title and a separate, fully visible, clickable URL next to the relevant explanation. Both lead to the same episode. Readers can copy the URL if their editor blocks a click. A link check, a verified page and successful playback are reported separately.

### Optional installation for Codex

With Node.js and the Skills CLI available, run the following command. You can then invoke the skill in a new Codex chat with `$e-s-v`.

```sh
npx skills add longgongyu888-oss/E.S-V-SKILL --skill e-s-v -a codex -g
```

## Try it on a course

**Choose a reading path**

> I’m studying epigenetics for the first time. Help me choose a textbook, a review and a classic methods paper. Tell me what each covers and which chapters or figures to read. Wait for my selection, then show me the course map and teach the first lesson.

**Study from materials you have already chosen**

> Use my instructor’s slides and the textbook I attached. I have five days. Start with the course map, then explain each chapter so I can study from your handout. Put the slide reference beside each topic. For each difficult mechanism, include a classic figure with reading guidance and the full original video URL. Label any reposts separately. Give me a separate answer key. Please deliver a WPS-compatible DOCX if you can generate files.

**Work on a specific mistake**

> I can calculate eigenvalues, but I keep misjudging whether a matrix is diagonalizable. Give me one example to diagnose the mistake. After I explain my reasoning, change the matrix and check me again.

## When to include a chapter map

The course opens with a branching mind map. Another map goes before a chapter only when one task calls for at least four distinct ideas at once, the learner may confuse them or need to search across sections, and a tree makes a useful distinction missing from the existing material. Four is a teaching heuristic. A clear table may already do the job. Use flowcharts for dependent steps and conditional decisions. Retain figures that explain the actual subject. See the [evidence and limitations](docs/map-evidence.md).

## What a lesson looks like

An opening map for a short linear algebra lesson can fit in a plain-text chat.

```text
When does Ax = b have a solution?
├─ Geometry
│  ├─ Span of the columns
│  └─ Membership of b in that span
└─ Elimination
   ├─ Augmented matrix
   └─ Inconsistent rows
```

Suppose the columns of a matrix are (1, 2) and (2, 4). Can the system *Ax = b* reach (3, 6)? Three copies of the first column give (3, 6). Every combination of the columns lies on the line *y = 2x*, so changing the target to (3, 7) makes the system inconsistent.

For a fresh test, change the columns to (1, 3) and (2, 6). Which of (4, 11) and (4, 12) can you reach? Write down the new line, then use elimination to check your reasoning. The [test record](docs/tests.md) includes the answers and examples from other subjects.

## What has been checked

The project’s development tests covered material selection, map construction, teaching examples and feedback in epigenetics, linear algebra, circuit physics and history. The epigenetics pilot used ten instructor slide decks to build a course map and a focused sample lesson. Further trials covered all four learning goals, optional progression and source attribution. The [test record](docs/tests.md) gives the scope of each check and the revisions it prompted. Installation and document rendering depend on the host and its available tools.

## Reusable files and checks

The native folder and portable attachment contain the same three page templates and supporting scripts. The tutor prepares the course data, compares it with the original sources and checks the exported files. For a handout or a single question, it keeps to the requested scope. Continuity across sessions depends on access to the same course agreement or conversation.

[Teaching and delivery checks](skills/e-s-v/references/course-standards.md) · [Template guide](skills/e-s-v/references/course-templates.md) · [Regression tests](docs/tests.md)

## License

The original skill is distributed under the [MIT License](LICENSE). Course materials and third-party illustrations retain their respective licenses.
