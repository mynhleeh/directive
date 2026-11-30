import pytest
from skill_router import discover_skills, select_skills


def _write_skill(base_dir, rel_skill_path, content):
    p = base_dir / rel_skill_path / "SKILL.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return p


def test_skill_router_workspace_overrides_global_and_parses_multiline_yaml(tmp_path):
    ws = tmp_path / "course_ws"
    gbl_claude = tmp_path / "global_claude"
    gbl_plugins = tmp_path / "global_plugins"

    ws_pdf = _write_skill(
        ws / ".agents" / "skills",
        "pdf",
        "---\n"
        "name: pdf\n"
        "description: >-\n"
        "  Extract tables and run OCR on scanned course PDFs\n"
        "  directly inside the workspace.\n"
        "tags:\n"
        "  - pdf\n"
        "  - ocr\n"
        "---\n\n# Workspace PDF\n",
    )
    _write_skill(
        gbl_claude,
        "synced/session-1/pdf",
        "---\nname: pdf\ndescription: Global PDF copy.\n---\n\n# Global PDF\n",
    )
    _write_skill(
        gbl_plugins,
        "superpowers/skills/systematic-debugging",
        '---\nname: systematic-debugging\ndescription: "Root-cause bug hunting before proposing fixes."\ntags: [debug, bugs]\n---\n\n# Debug\n',
    )

    res = discover_skills(workspace_roots=[ws], global_roots=[gbl_claude, gbl_plugins])
    by_name = {item["name"]: item for item in res["skills"]}
    assert set(by_name) == {"pdf", "systematic-debugging"}
    assert by_name["pdf"]["scope"] == "workspace"
    assert by_name["pdf"]["skill_md"] == str(ws_pdf)
    assert "Extract tables and run OCR" in by_name["pdf"]["description"]
    assert by_name["pdf"]["tags"] == ["pdf", "ocr"]
    assert by_name["pdf"]["shadowed_count"] == 1
    assert by_name["systematic-debugging"]["scope"] == "global"


def test_skill_router_suppresses_conflicts_and_off_domain(tmp_path):
    ws = tmp_path / "ws"
    skills_dir = ws / ".agents" / "skills"

    _write_skill(
        skills_dir,
        "study",
        "---\nname: study\ndescription: Runs a whole term study plan.\n---\nReads ~/Clawic/data/study/config.yaml\n",
    )
    _write_skill(
        skills_dir,
        "learning-coach",
        "---\nname: learning-coach\ndescription: Study planning across subjects.\n---\nStores under data/subjects/<subject-slug>/\n",
    )
    _write_skill(
        skills_dir,
        "state",
        "---\nname: state\ndescription: Mermaid state diagram for BA SRS.\n---\nWrite to docs/{feature}/srs/{feature}-states.md\n",
    )
    _write_skill(
        skills_dir,
        "primary-school-homework",
        "---\nname: primary-school-homework\ndescription: Grade 1-3 homework tracker.\n---\n",
    )
    _write_skill(
        skills_dir,
        "doc-drill",
        '---\nname: doc-drill\ndescription: Adaptive document quiz rounds for slides and PDFs.\ntags: [quiz, study]\n---\n',
    )
    _write_skill(
        skills_dir,
        "tech-mentor",
        '---\nname: tech-mentor\ndescription: Explains and debugs C code and algorithms.\ntags: [debug, code]\n---\n',
    )

    visible = discover_skills(workspace_roots=[ws], include_global=False, include_suppressed=False)
    assert [s["name"] for s in visible["skills"]] == ["doc-drill", "tech-mentor"]
    assert visible["suppressed_count"] == 4

    all_entries = discover_skills(workspace_roots=[ws], include_global=False, include_suppressed=True)
    statuses = {s["name"]: s["status"] for s in all_entries["skills"]}
    assert statuses["study"] == "suppressed_conflict"
    assert statuses["learning-coach"] == "suppressed_conflict"
    assert statuses["state"] == "suppressed_conflict"
    assert statuses["primary-school-homework"] == "off_domain"
    assert statuses["doc-drill"] == "available"

    # Even querying "study plan" must keep conflicting study/learning-coach suppressed
    sel = select_skills("study quiz plan", workspace_roots=[ws], include_global=False, limit=5)
    selected_names = [s["name"] for s in sel["candidates"]]
    assert "study" not in selected_names
    assert "learning-coach" not in selected_names
    assert "doc-drill" in selected_names


def test_skill_router_bilingual_os_intent_matching_and_validation(tmp_path):
    ws = tmp_path / "ws"
    skills_dir = ws / ".agents" / "skills"

    _write_skill(
        skills_dir,
        "tech-mentor",
        "---\nname: tech-mentor\ndescription: Dissects C functions, fixes software bugs, and explains kernel systems.\ntags: [debug, code, system]\n---\n",
    )
    _write_skill(
        skills_dir,
        "liteparse",
        "---\nname: liteparse\ndescription: Local PDF parsing with OCR on scans, spatial bounding boxes, and PNG page rendering.\ntags: [pdf, ocr]\n---\n",
    )
    _write_skill(
        skills_dir,
        "pdf",
        "---\nname: pdf\ndescription: Extract tables from PDFs, split pages, merge documents, and run OCR on scanned PDFs.\n---\n",
    )
    _write_skill(
        skills_dir,
        "doc-drill",
        "---\nname: doc-drill\ndescription: Adaptive document-grounded quiz drill from PDF slides or notes.\ntags: [quiz, adaptive]\n---\n",
    )
    _write_skill(
        skills_dir,
        "deep-flashcard-generator",
        "---\nname: deep-flashcard-generator\ndescription: Exhaustively extracts Anki flashcards from attached PDFs and slides.\ntags: [anki, flashcards]\n---\n",
    )
    _write_skill(
        skills_dir,
        "markdown-mermaid-writing",
        "---\nname: markdown-mermaid-writing\ndescription: Writes Markdown notes and Mermaid state or sequence diagrams.\ntags: [markdown, mermaid, diagram]\n---\n",
    )

    r_code = select_skills("gỡ lỗi code C absread FAT16", workspace_roots=[ws], include_global=False, limit=3)
    assert r_code["candidates"][0]["name"] == "tech-mentor"

    r_ocr = select_skills("OCR đề thi PDF scan image_heavy", workspace_roots=[ws], include_global=False, limit=3)
    assert {c["name"] for c in r_ocr["candidates"][:2]} == {"liteparse", "pdf"}

    r_quiz = select_skills("tạo quiz ôn tập tài liệu pdf", workspace_roots=[ws], include_global=False, limit=3)
    assert r_quiz["candidates"][0]["name"] == "doc-drill"

    r_cards = select_skills("tạo flashcard anki cho slide chương 3", workspace_roots=[ws], include_global=False, limit=3)
    assert r_cards["candidates"][0]["name"] == "deep-flashcard-generator"

    r_diag = select_skills("vẽ sơ đồ mermaid trạng thái PCB trong obsidian", workspace_roots=[ws], include_global=False, limit=3)
    assert r_diag["candidates"][0]["name"] == "markdown-mermaid-writing"

    with pytest.raises(ValueError, match="query"):
        select_skills("   ", workspace_roots=[ws], include_global=False)
    with pytest.raises(ValueError, match="integer"):
        select_skills("pdf", workspace_roots=[ws], include_global=False, limit=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="positive"):
        select_skills("pdf", workspace_roots=[ws], include_global=False, limit=0)
    with pytest.raises(ValueError, match="workspace_roots"):
        discover_skills(workspace_roots="bad", include_global=False)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="empty"):
        discover_skills(workspace_roots=[""], include_global=False)


def test_skill_router_full_description_boundaries_precedence_and_yaml(tmp_path):
    ws = tmp_path / "ws"
    extra = tmp_path / "extra"
    gbl = tmp_path / "gbl"
    ws_skills = ws / ".agents" / "skills"

    # Description truncated right inside "context" at char 240 must NOT invent spurious token "c"
    pad = "help users " + ("word " * 47)
    # Index 239 falls on 'c' of 'context' so [:240] slices right after 'c'
    offset_text = pad[:239] + "context cleanly across files."
    _write_skill(
        ws_skills,
        "doc-coauthoring",
        f"---\nname: doc-coauthoring\ndescription: \"{offset_text}\"\n---\n",
    )
    # Post-240 keywords must still match while returned description stays <= 240 chars
    _write_skill(
        ws_skills,
        "pdf",
        "---\nname: pdf\ndescription: >-\n  " + ("General PDF helper " * 13) + "OCR on scanned PDFs and tables.\n---\n",
    )
    _write_skill(
        ws_skills,
        "tech-mentor",
        '---\nname: tech-mentor\ndescription: "'
        + ("Unified AI mentor explaining concepts and fixing bugs. " * 4)
        + "Trigger on 'giải thích', 'fix this', debug C functions. Do NOT trigger for rote flashcard generation.\"\n"
        + "tags: [mentorship, debug, function-anatomist, bug-fixer]\n---\n",
    )
    _write_skill(
        gbl,
        "receiving-code-review",
        '---\nname: receiving-code-review\ndescription: "Use when receiving code review feedback before implementing PR suggestions."\n---\n',
    )
    _write_skill(
        ws_skills,
        "shap",
        '---\nname: shap\ndescription: "Feature attribution plots with SHAP."\n---\n',
    )
    _write_skill(
        ws_skills,
        "modal",
        '---\nname: modal\ndescription: "Serverless GPU cloud containers."\n---\n',
    )
    _write_skill(
        ws_skills,
        "relsa-severity-assessment",
        '---\nname: relsa-severity-assessment\ndescription: "Animal welfare severity assessment scores."\n---\n',
    )
    _write_skill(
        ws_skills,
        "doc-drill",
        '---\nname: doc-drill\ndescription: "Adaptive document quiz rounds from slides."\ntags: [quiz, adaptive]\n---\n',
    )
    _write_skill(
        ws_skills,
        "xlsx",
        '---\nname: xlsx\ndescription: "Spreadsheet editing for xlsx and tsv files."\n---\n',
    )
    _write_skill(
        ws_skills,
        "deep-flashcard-generator",
        '---\nname: deep-flashcard-generator\ndescription: "Extracts Anki flashcards from slides."\ntags: [anki, flashcards]\n---\n',
    )
    # Precedence: extra > global, workspace direct + .agents/skills must not inflate shadowed_count
    _write_skill(
        ws,
        "direct-note-helper",
        '---\nname: direct-note-helper\ndescription: "Direct helper"\n---\n',
    )
    _write_skill(
        extra,
        "shared-skill",
        '---\nname: shared-skill\ndescription: >2\n  Multiline chomp\n  extra description.\n---\n',
    )
    _write_skill(
        gbl,
        "shared-skill",
        '---\nname: shared-skill\ndescription: "Global copy."\n---\n',
    )
    # Late conflict marker below line 40 must still be suppressed
    _write_skill(
        ws_skills,
        "late-clawic",
        "---\nname: late-clawic\ndescription: \"Generic study note helper.\"\n---\n" + ("\n" * 45) + "Save in ~/Clawic/data/notes/\n",
    )

    disc = discover_skills(workspace_roots=[ws], extra_roots=[extra], global_roots=[gbl], include_suppressed=True)
    by_name = {s["name"]: s for s in disc["skills"]}
    assert by_name["doc-drill"]["shadowed_count"] == 0
    assert by_name["shared-skill"]["scope"] == "extra"
    assert by_name["shared-skill"]["shadowed_count"] == 1
    assert by_name["late-clawic"]["status"] == "suppressed_conflict"
    assert len(by_name["pdf"]["description"]) <= 240

    # Important #1 & #3: post-240 OCR matches pdf; doc-coauthoring does not match fake "c"; tech-mentor beats receiving-code-review
    r_ocr = select_skills("OCR scan PDF bounding boxes", workspace_roots=[ws], global_roots=[gbl])
    assert r_ocr["candidates"][0]["name"] == "pdf"
    r_code = select_skills("gỡ lỗi code C absread FAT16", workspace_roots=[ws], global_roots=[gbl])
    assert r_code["candidates"][0]["name"] == "tech-mentor"
    assert "doc-coauthoring" not in [c["name"] for c in r_code["candidates"]]

    # Important #2: word/hyphen boundaries prevent substring false positives
    assert select_skills("shape of matrix", workspace_roots=[ws], include_global=False)["candidates"] == []
    assert select_skills("multimodal model", workspace_roots=[ws], include_global=False)["candidates"] == []

    # Important #3: tight aliases avoid pulling relsa/xlsx via broad tokens
    r_quiz = select_skills("tạo quiz drill adaptive tài liệu", workspace_roots=[ws], include_global=False)
    assert r_quiz["candidates"][0]["name"] == "doc-drill"
    assert "relsa-severity-assessment" not in [c["name"] for c in r_quiz["candidates"]]

    r_cards = select_skills("tạo flashcard anki cloze", workspace_roots=[ws], include_global=False)
    assert r_cards["candidates"][0]["name"] == "deep-flashcard-generator"
    assert "xlsx" not in [c["name"] for c in r_cards["candidates"]]

    r_sup = select_skills("study", workspace_roots=[ws], include_global=False, include_suppressed=True)
    assert any(c["name"] == "late-clawic" for c in r_sup["candidates"])


def test_skill_router_spreadsheet_mcq_excel_csv_xlsx_routing(tmp_path):
    ws = tmp_path / "ws"
    skills_dir = ws / ".agents" / "skills"

    _write_skill(
        skills_dir,
        "doc-drill",
        '---\nname: doc-drill\ndescription: "Adaptive document quiz drill from PDF slides or notes."\ntags: [quiz, adaptive]\n---\n',
    )
    _write_skill(
        skills_dir,
        "exam-blueprint",
        '---\nname: exam-blueprint\ndescription: "Build a practice exam or quiz with MCQ and answer key."\ntags: [assessment, practice, eduhub]\n---\n',
    )
    _write_skill(
        skills_dir,
        "universal-flashcard-generator",
        '---\nname: universal-flashcard-generator\ndescription: "Trích xuất từ vựng từ bài kiểm tra và xuất bộ flashcards 6 cột TSV."\ntags: [vocab, flashcards, universal]\n---\n',
    )
    _write_skill(
        skills_dir,
        "it-english-coach",
        '---\nname: it-english-coach\ndescription: "IT English Coach kiểm tra nội dung bài viết tiếng Anh."\ntags: [english, it]\n---\n',
    )
    _write_skill(
        skills_dir,
        "xlsx",
        '---\nname: xlsx\ndescription: "Create or edit .xlsx, .xlsm, .csv, or .tsv spreadsheet files."\n---\n',
    )

    r_excel = select_skills("tạo bài kiểm tra trắc nghiệm ra file excel", workspace_roots=[ws], include_global=False, limit=5)
    assert "xlsx" in [c["name"] for c in r_excel["candidates"][:3]]

    r_csv_xlsx = select_skills("tạo bài kiểm tra trắc nghiệm mcq csv xlsx", workspace_roots=[ws], include_global=False, limit=5)
    assert "xlsx" in [c["name"] for c in r_csv_xlsx["candidates"][:3]]
    assert "exam-blueprint" in [c["name"] for c in r_csv_xlsx["candidates"][:4]]

    r_cards = select_skills("tạo flashcard anki cloze", workspace_roots=[ws], include_global=False, limit=5)
    assert "xlsx" not in [c["name"] for c in r_cards["candidates"]]


def test_skill_router_separates_interactive_visualizer_diagrams_and_plots(tmp_path):
    ws = tmp_path / "ws"
    skills_dir = ws / ".agents" / "skills"

    _write_skill(
        skills_dir,
        "knowledge-visualizer",
        "---\nname: knowledge-visualizer\n"
        "description: \"Use when the learner needs an offline, interactive HTML/SVG/Canvas simulation or clickable concept explorer for deep study. Trigger on 'mô phỏng tương tác', 'trực quan hóa cơ chế', 'click soi cấu trúc', 'algorithm stepper', or 'anatomy explorer'. Do NOT use for static Markdown diagrams or quantitative charts.\"\n"
        "tags: [visualization, learning, simulation, offline-html, svg, active-recall]\n---\n",
    )
    _write_skill(
        skills_dir,
        "markdown-mermaid-writing",
        "---\nname: markdown-mermaid-writing\n"
        'description: "Writes scientific Markdown documentation and Mermaid diagrams for workflows, relationships, timelines, and schemas."\n---\n',
    )
    _write_skill(
        skills_dir,
        "drawio",
        "---\nname: drawio\n"
        'description: "Create or design a diagram, flowchart, architecture diagram, ER diagram, sequence diagram, network diagram, or wireframe in draw.io."\n---\n',
    )
    _write_skill(
        skills_dir,
        "matplotlib",
        "---\nname: matplotlib\n"
        'description: "Creates and customizes scientific plots, histograms, and publication PNG/PDF/SVG figures with Matplotlib."\n---\n',
    )
    _write_skill(
        skills_dir,
        "scientific-visualization",
        "---\nname: scientific-visualization\n"
        'description: "Creates publication-ready scientific figures, distributions, and statistical plots with Matplotlib, Seaborn, or Plotly."\n---\n',
    )
    _write_skill(
        skills_dir,
        "teaching-app-builder",
        "---\nname: teaching-app-builder\n"
        'description: "Build web interactive teaching pages using external CDNs such as ECharts and Bootstrap."\n---\n',
    )
    _write_skill(
        skills_dir,
        "frontend-design",
        "---\nname: frontend-design\n"
        'description: "Guidance for distinctive visual UI design for product web applications."\n---\n',
    )

    r_lru = select_skills("mô phỏng tương tác thuật toán LRU offline", workspace_roots=[ws], include_global=False, limit=5)
    assert r_lru["candidates"][0]["name"] == "knowledge-visualizer"

    r_anat = select_skills("click soi cấu trúc anatomy explorer", workspace_roots=[ws], include_global=False, limit=5)
    assert r_anat["candidates"][0]["name"] == "knowledge-visualizer"

    r_plot = select_skills("vẽ biểu đồ thống kê plot histogram", workspace_roots=[ws], include_global=False, limit=5)
    assert r_plot["candidates"], "Expected plot query to return chart skills"
    top_plot = [c["name"] for c in r_plot["candidates"][:2]]
    assert "matplotlib" in top_plot or "scientific-visualization" in top_plot
    assert "knowledge-visualizer" not in top_plot

    r_plot_vi = select_skills("vẽ biểu đồ phân bố thống kê", workspace_roots=[ws], include_global=False, limit=5)
    assert r_plot_vi["candidates"], "Expected Vietnamese plot query to return chart skills"
    assert r_plot_vi["candidates"][0]["name"] in {"matplotlib", "scientific-visualization"}

    r_mermaid = select_skills("vẽ sơ đồ sequence diagram markdown", workspace_roots=[ws], include_global=False, limit=5)
    assert r_mermaid["candidates"][0]["name"] == "markdown-mermaid-writing"

    r_drawio = select_skills("vẽ kiến trúc hệ thống drawio", workspace_roots=[ws], include_global=False, limit=5)
    assert r_drawio["candidates"][0]["name"] == "drawio"
