from pathlib import Path
import json

from occam.cli import main as cli_main
from occam.daemon import get_daemon_status, stop_daemon
from occam.engine import OccamEngine, load_rules
from occam.extract import extract_markdown, extract_typst, extract_ui_markup
from occam.synth import (
    get_valid_cached_examples,
    rule_needs_multi_slot_view,
    rule_needs_paired_title,
    save_rule_examples,
    synthesize_for_rule,
    translate_rule_to_definition,
    verify_example_pair,
)


ENGINE = OccamEngine(config_path=Path(__file__).resolve().parents[1] / "occam.yaml")


def test_catches_all_six_findings_sentences() -> None:
    prose = """
## Where they disagree

Deterministic checks for English prose, aimed at the habits of LLM-written text.

proseclean parses every sentence of a Markdown file into a dependency tree (which word modifies which) and checks the tree against rules, the way a code linter checks a syntax tree.

The same text always gets the same findings, and each finding names the rule, the words, and a rewrite.

Language models write fluent prose with recurring tells: figurative verbs given to things that cannot act, pronouns with two plausible antecedents, and stock constructions such as "It's not X, it's Y".

Each new model produces fewer of them, and the ones that remain are harder to spot by eye.

proseclean finds them mechanically, so a writer, an editor, or an agent revising a draft can fix them before review, and you decide how your text reads.

Each rule is written to miss a finding rather than raise a false one, and every rule has an allow list for the rest.
"""
    slots = extract_markdown(prose, "sample.md")
    findings = ENGINE.check_slots(slots)
    fired_rules = {f.rule_id for f in findings}

    assert "prose.heading-pronoun-or-clause" in fired_rules
    assert "prose.inanimate-habit" in fired_rules
    assert "prose.trailing-the-way" in fired_rules
    assert "prose.eli5-same-echo" in fired_rules
    assert "prose.inline-colon-list" in fired_rules
    assert "prose.pleonasm-recurring-tell" in fired_rules
    assert "prose.anaphor-seesaw" in fired_rules
    assert "prose.craftsman-idiom" in fired_rules
    assert "prose.person-whiplash" in fired_rules
    assert "prose.empowerment-closer" in fired_rules


def test_catches_telemetry_ui_slop() -> None:
    fixture = Path(__file__).parent / "fixtures" / "TelemetryPage.tsx"
    findings = ENGINE.check_path(fixture)
    fired_rules = {f.rule_id for f in findings}

    assert all(f.parser == "ui" for f in findings)
    assert "ui.no-verbs-in-kpi" in fired_rules
    assert "ui.digits-not-prose-quantifiers" in fired_rules
    assert "ui.no-clauses-in-subtitle" in fired_rules
    assert "ui.subtitle-echoes-title" in fired_rules
    assert "ui.affordance-mansplain" in fired_rules
    assert "ui.every-sweep" in fired_rules


def test_typst_routing_and_rulepacks() -> None:
    fixture = Path(__file__).parent / "fixtures" / "sample_paper.typ"
    findings = ENGINE.check_path(fixture)
    fired_rules = {f.rule_id for f in findings}

    assert all(f.parser == "typst" for f in findings)
    # From rules/prose.yaml:
    assert "prose.heading-pronoun-or-clause" in fired_rules
    assert "prose.anaphor-seesaw" in fired_rules
    assert "prose.craftsman-idiom" in fired_rules
    # From rules/typst.yaml:
    assert "typst.meta-signposting" in fired_rules
    assert "typst.hedge-stack" in fired_rules
    assert "typst.caption-clause-tail" in fired_rules
    # UI rules must NOT run on .typ files:
    assert not any(r.startswith("ui.") for r in fired_rules)


def test_clean_prose_typst_and_ui_pass_zero_findings() -> None:
    clean_md = """
## Architecture

Occam parses Markdown and tagged JSX slots into dependency trees.

Rules live in YAML files and reload on each run:

- Match syntax trees with readable token aliases.
- Count clauses, words, and noun piles per sentence.
- Flag UI labels that smuggle verbs into metric cards.
"""
    clean_typ = """
#import "template.typ": whitepaper

= Methodology

Coding agents execute tool calls across $k$ turns.

#figure(image("a.svg"), caption: [Tool call distribution across harnesses])
"""
    clean_tsx = """
export function CleanTelemetry() {
  return (
    <section>
      <h3 data-occam="title">Runs by start day (UTC)</h3>
      <span data-occam="kpi">0 failures</span>
      <span data-occam="kpi">0% rejections</span>
      <span data-occam="kpi">0% cache hits</span>
    </section>
  );
}
"""
    assert ENGINE.check_slots(extract_markdown(clean_md, "clean.md")) == []
    assert ENGINE.check_slots(extract_typst(clean_typ, "clean.typ")) == []
    assert ENGINE.check_slots(extract_ui_markup(clean_tsx, "CleanTelemetry.tsx")) == []


def test_daemon_autostart_reuse_hot_reload_and_stop(tmp_path: Path, monkeypatch, capsys) -> None:
    state_dir = tmp_path / "daemon_state"
    monkeypatch.setenv("OCCAM_STATE_DIR", str(state_dir))

    try:
        # 1. Initially stopped
        assert get_daemon_status(state_dir) is None
        assert cli_main(["model", "status", "-f", "json"]) == 0
        assert json.loads(capsys.readouterr().out)["running"] is False

        # 2. `--no-daemon` does NOT auto-start the background daemon
        clean_doc = tmp_path / "clean.md"
        clean_doc.write_text("## Architecture\n\nOccam checks syntax trees.\n", encoding="utf-8")
        assert cli_main(["--no-daemon", "check", str(clean_doc)]) == 0
        capsys.readouterr()
        assert get_daemon_status(state_dir) is None

        # 3. First `occam check` auto-starts the warm daemon and returns findings
        bad_doc = tmp_path / "bad.md"
        bad_doc.write_text("## Where they disagree\n\nHarder to spot by eye.\n", encoding="utf-8")
        assert cli_main(["check", "-f", "json", str(bad_doc)]) == 1
        findings = json.loads(capsys.readouterr().out)
        assert {f["rule_id"] for f in findings} == {
            "prose.heading-pronoun-or-clause",
            "prose.craftsman-idiom",
        }

        status_1 = get_daemon_status(state_dir)
        assert status_1 is not None
        first_pid = status_1["pid"]
        assert status_1["requests_served"] == 1
        assert any(m.startswith("en_core_web_") for m in status_1["loaded_models"])

        # 4. Subsequent `occam explain` and `occam model start` reuse the exact same warm PID
        assert cli_main(["explain", "Coding agents execute tool calls."]) == 0
        explain_out = capsys.readouterr().out
        assert "Sentence #1:" in explain_out
        assert "metrics:" in explain_out

        assert cli_main(["model", "start", "-f", "json"]) == 0
        start_payload = json.loads(capsys.readouterr().out)
        assert start_payload["pid"] == first_pid
        assert start_payload["requests_served"] >= 2

        # 5. Hot-reload YAML rules on disk without restarting daemon PID
        custom_rules = tmp_path / "custom.yaml"
        custom_rules.write_text(
            "rules:\n"
            "  - id: custom.ban-banana\n"
            "    scope: [prose.*]\n"
            "    severity: error\n"
            "    tree: \"'banana'\"\n"
            "    message: 'No bananas.'\n",
            encoding="utf-8",
        )
        fruit_doc = tmp_path / "fruit.md"
        fruit_doc.write_text("The monkey ate a mango.\n", encoding="utf-8")
        assert cli_main(["check", "-r", str(custom_rules), "-f", "json", str(fruit_doc)]) == 0
        assert json.loads(capsys.readouterr().out) == []

        # Edit rule in-place to flag 'mango' -> must fire immediately on same daemon PID
        custom_rules.write_text(
            "rules:\n"
            "  - id: custom.ban-mango\n"
            "    scope: [prose.*]\n"
            "    severity: error\n"
            "    tree: \"'mango'\"\n"
            "    message: 'No mangoes either.'\n",
            encoding="utf-8",
        )
        assert cli_main(["check", "-r", str(custom_rules), "-f", "json", str(fruit_doc)]) == 1
        updated_findings = json.loads(capsys.readouterr().out)
        assert [f["rule_id"] for f in updated_findings] == ["custom.ban-mango"]
        status_after_edit = get_daemon_status(state_dir)
        assert status_after_edit is not None
        assert status_after_edit["pid"] == first_pid

        # 6. `occam model restart` spawns a new PID, and `occam model stop` shuts it down cleanly
        assert cli_main(["model", "restart", "-f", "json"]) == 0
        restarted = json.loads(capsys.readouterr().out)
        assert restarted["running"] is True
        assert restarted["pid"] != first_pid

        assert cli_main(["model", "stop", "-f", "json"]) == 0
        stopped = json.loads(capsys.readouterr().out)
        assert stopped["stopped"] is True
        assert get_daemon_status(state_dir) is None
    finally:
        stop_daemon(state_dir)


def test_rule_definition_decompiler_covers_all_builtin_rules(capsys) -> None:
    all_specs = load_rules()
    assert len(all_specs) >= 20
    by_id = {s.id: s for s in all_specs}

    for spec in all_specs:
        full_def = translate_rule_to_definition(spec)
        assert f"Rule ID: {spec.id}" in full_def
        assert spec.message in full_def

    trailing_def = translate_rule_to_definition(by_id["prose.trailing-the-way"])
    assert "IMMEDIATELY follows" in trailing_def
    assert "words >= 18" in trailing_def

    assert rule_needs_paired_title(by_id["ui.subtitle-echoes-title"]) is True
    assert rule_needs_multi_slot_view(by_id["ui.every-sweep"]) is True

    assert cli_main(["synth", "-d", "-f", "json", "prose.inanimate-habit"]) == 0
    defs_payload = json.loads(capsys.readouterr().out)
    assert len(defs_payload) == 1
    assert defs_payload[0]["rule_id"] == "prose.inanimate-habit"
    assert "Anchor n0" in defs_payload[0]["definition"]


def test_closed_loop_synth_verifier_repairs_failed_candidates() -> None:
    specs_by_id = {s.id: s for s in load_rules()}
    trailing_spec = specs_by_id["prose.trailing-the-way"]

    seen_prompts: list[list[dict[str, str]]] = []

    def fake_llm(messages: list[dict[str, str]], _temp: float) -> str:
        seen_prompts.append(list(messages))
        if len(seen_prompts) == 1:
            # Attempt 1 deliberately fails BOTH checks:
            # - `bad` has `, the way ...` but is too short (< 18 words)
            # - `good` smuggles in craftsman idiom `by eye`
            return json.dumps(
                {
                    "candidates": [
                        {
                            "bad": "It checks trees, the way linters check code.",
                            "good": "It checks trees by eye.",
                        }
                    ]
                }
            )
        # Attempt 2 repairs both after reading Occam's compiler feedback
        return json.dumps(
            {
                "candidates": [
                    {
                        "bad": (
                            "Occam parses every sentence of a Markdown document into a dependency tree "
                            "and checks each node, the way a compiler checks code."
                        ),
                        "good": (
                            "Occam parses every sentence of a Markdown document into a dependency tree "
                            "and checks each node against YAML rules."
                        ),
                    }
                ]
            }
        )

    examples = synthesize_for_rule(ENGINE, trailing_spec, fake_llm, count=1, max_attempts=3)
    assert len(examples) == 1
    ex = examples[0]
    assert ex.verified is True
    assert ex.attempts == 2
    assert ", the way" in ex.matched_text

    # Confirm Attempt 2 received exact per-condition pass/fail + computed metrics + good violation
    retry_feedback = seen_prompts[1][-1]["content"]
    assert "[PASS] required tree" in retry_feedback
    assert "[FAIL] required metric `words >= 18`" in retry_feedback
    assert "words=8" in retry_feedback
    assert "prose.craftsman-idiom" in retry_feedback

    # Also verify paired-title (`ui.subtitle-echoes-title`) and multi-slot (`ui.every-sweep`) verification
    echo_examples = synthesize_for_rule(
        ENGINE,
        specs_by_id["ui.subtitle-echoes-title"],
        lambda _m, _t: json.dumps(
            {
                "candidates": [
                    {
                        "title": "Latency by model",
                        "bad": "Model latency percentiles in UTC",
                        "good": "95th percentile in UTC",
                    }
                ]
            }
        ),
        count=1,
    )
    assert echo_examples[0].verified is True
    assert echo_examples[0].paired_title == "Latency by model"

    sweep_examples = synthesize_for_rule(
        ENGINE,
        specs_by_id["ui.every-sweep"],
        lambda _m, _t: json.dumps(
            {
                "candidates": [
                    {
                        "bad": "Every run logged | Every call priced | Every failure alerted",
                        "good": "Logged runs | Priced calls | Failure alerts",
                    }
                ]
            }
        ),
        count=1,
    )
    assert sweep_examples[0].verified is True


def test_all_saved_examples_in_examples_yaml_are_present_and_verified(capsys) -> None:
    specs = load_rules()
    assert len(specs) >= 20

    for spec in specs:
        assert spec.examples, f"Rule {spec.id} is missing saved examples in rules/examples.yaml"
        for ex in spec.examples:
            matched = verify_example_pair(
                ENGINE,
                spec,
                ex.bad,
                ex.good,
                paired_title=ex.paired_title,
            )
            assert matched is not None, f"Saved example for {spec.id} failed engine verification: {ex}"

    # Verify `occam rules` surfaces saved examples in both pretty and JSON output
    assert cli_main(["rules", "-f", "json", "ui.no-verbs-in-kpi"]) == 0
    rules_json = json.loads(capsys.readouterr().out)
    assert len(rules_json) == 1
    assert rules_json[0]["examples"][0]["good"] == "0 rejections"

    assert cli_main(["rules", "prose.inline-colon-list"]) == 0
    pretty_rules = capsys.readouterr().out
    assert "prose.inline-colon-list" in pretty_rules
    assert "✗" in pretty_rules and "✓" in pretty_rules


def test_synth_sidecar_persistence_and_rule_hash_invalidation(tmp_path: Path, capsys) -> None:
    rule_file = tmp_path / "custom.yaml"
    rule_file.write_text(
        "rules:\n"
        "  - id: custom.no-foo\n"
        "    scope: [prose.*]\n"
        "    severity: error\n"
        "    tree: \"'foo'\"\n"
        "    message: 'Do not say foo.'\n"
        "    fix: 'Use bar.'\n",
        encoding="utf-8",
    )

    custom_engine = OccamEngine(rule_paths=[rule_file])
    spec_v1 = load_rules([rule_file])[0]
    ex_v1 = synthesize_for_rule(
        custom_engine,
        spec_v1,
        lambda _m, _t: json.dumps({"candidates": [{"bad": "The foo failed.", "good": "The bar failed."}]}),
    )
    saved_path = save_rule_examples(spec_v1, ex_v1)
    assert saved_path == tmp_path / "examples.yaml"
    assert saved_path.is_file()

    # Cache hit when rule definition is unchanged
    cached = get_valid_cached_examples(custom_engine, spec_v1, count=1)
    assert cached is not None
    assert cached[0].attempts == 0
    assert cached[0].bad == "The foo failed."

    # Findings from `occam check` now carry `example` loaded automatically from `examples.yaml`
    doc = tmp_path / "draft.md"
    doc.write_text("Another foo appeared.\n", encoding="utf-8")
    assert cli_main(["--no-daemon", "check", "-r", str(rule_file), "-f", "json", str(doc)]) == 1
    findings = json.loads(capsys.readouterr().out)
    assert findings[0]["example"]["good"] == "The bar failed."

    # Editing the rule's tree invalidates `rule_hash` so stale examples are rejected
    rule_file.write_text(
        "rules:\n"
        "  - id: custom.no-foo\n"
        "    scope: [prose.*]\n"
        "    severity: error\n"
        "    tree: \"'baz'\"\n"
        "    message: 'Do not say baz.'\n",
        encoding="utf-8",
    )
    spec_v2 = load_rules([rule_file])[0]
    assert get_valid_cached_examples(OccamEngine(rule_paths=[rule_file]), spec_v2, count=1) is None


def test_catches_comma_plus_hollow_one_it_and_except_competitor_without_false_positives() -> None:
    bad_para = (
        "New read-only analytics role, plus a team-scoped manager version. "
        "Every competitor except Cursor has one, and Cursor admins complain about it."
    )
    good_para = (
        "Add a read-only analytics mode with a team-scoped manager version. "
        "Cursor admins complain it's missing, and every competitor already has it."
    )
    legit_edge_cases = (
        "Latency is 12ms, plus or minus 2ms across regions.\n\n"
        "Each worker has one socket, and the supervisor polls for it.\n\n"
        "Every node except the root has a parent pointer.\n\n"
        "Every browser except Safari supports this CSS property.\n"
    )

    bad_hits = {f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_para, "bad.md"))}
    assert "prose.comma-plus-bolton" in bad_hits
    assert "prose.hollow-one-it-seesaw" in bad_hits
    assert "prose.except-competitor-foil" in bad_hits

    assert ENGINE.check_slots(extract_markdown(good_para, "good.md")) == []
    assert ENGINE.check_slots(extract_markdown(legit_edge_cases, "legit.md")) == []


def test_ui_title_punchline_and_keynote_axis_fragment() -> None:
    bad_ui = """
export function EvalsSection() {
  return (
    <section>
      <h2 data-occam="title">Find where your agents struggle, and fix it</h2>
      <p data-occam="subtitle">The same prompts, before and after the recommendations</p>
    </section>
  );
}
"""
    good_ui = """
export function EvalsSection() {
  return (
    <section>
      <h2 data-occam="title">Agent failure hotspots</h2>
      <p data-occam="subtitle">Pass-rate gain after recommendations</p>
      <button data-occam="button">Fix struggling agents</button>
    </section>
  );
}
"""
    bad_ui_hits = {f.rule_id for f in ENGINE.check_slots(extract_ui_markup(bad_ui, "EvalsSection.tsx"))}
    assert "ui.clause-or-punchline-in-title" in bad_ui_hits
    assert "prose.keynote-axis-fragment" in bad_ui_hits
    assert ENGINE.check_slots(extract_ui_markup(good_ui, "EvalsSection.tsx")) == []

    # Verify `prose.keynote-axis-fragment` catches ALL comma-detached axis sweeps
    bad_md = (
        "The same prompts, before and after the recommendations.\n\n"
        "The same prompts, before and after.\n\n"
        "The same benchmark, with and without caching.\n\n"
        "The pipeline, inside and outside the container boundary, operated identically.\n\n"
        "The pipeline, before and after tuning, produces identical outputs.\n\n"
        "In production, before and after each deploy, the worker flushes metrics.\n\n"
        "After deploy, inside and outside the cluster, latency stayed flat.\n"
    )
    good_md = (
        "Improvement on the same task after recommendations are applied.\n\n"
        "The worker flushes metrics before and after each deploy in production.\n\n"
        "The pipeline operated identically inside and outside the container boundary.\n\n"
        "Latency before and after indexing.\n\n"
        "Run the daemon locally, quietly and reliably.\n"
    )
    assert [f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_md, "bad.md"))] == [
        "prose.keynote-axis-fragment",
    ] * 7
    assert ENGINE.check_slots(extract_markdown(good_md, "good.md")) == []


def test_cli_pretty_inline_highlight_and_verbose_modes(tmp_path: Path, capsys) -> None:
    sample = tmp_path / "draft.md"
    sample.write_text(
        "Every competitor except Cursor has one, and Cursor admins complain about it.\n\n"
        "The same prompts, before and after the recommendations.\n",
        encoding="utf-8",
    )

    assert cli_main(["--no-daemon", "check", str(sample)]) == 1
    pretty_out = capsys.readouterr().out
    # Line 1 + inline-highlighted context only; no `e.g.:`, `match:`, or `razor:` clutter
    assert "[prose.hollow-one-it-seesaw]" in pretty_out
    assert "[prose.keynote-axis-fragment]" in pretty_out
    assert "\033[1m\033[4m\033[33m, before and after\033[0m" in pretty_out
    assert "\033[1m\033[4m\033[31mone\033[0m" in pretty_out
    assert "\033[1m\033[4m\033[31mcomplain\033[0m" in pretty_out
    assert "e.g.:" not in pretty_out
    assert "match:" not in pretty_out
    assert "razor:" not in pretty_out

    # `-v` restores message + `razor:` while keeping `e.g.:` dropped
    assert cli_main(["--no-daemon", "check", "-v", str(sample)]) == 1
    verbose_out = capsys.readouterr().out
    assert "razor:" in verbose_out
    assert "e.g.:" not in verbose_out


def test_cli_inline_string_and_missing_file_behavior(capsys) -> None:
    # Inline prose string must actually be parsed & checked (not silently skipped as missing file)
    assert cli_main(["--no-daemon", "--strict", "Harder to spot by eye."]) == 1
    out = capsys.readouterr().out
    assert "[prose.craftsman-idiom]" in out

    # Inline UI prefix shorthand (`subtitle: ...` / `title: ...`) routes to UI rules
    assert cli_main(["--no-daemon", "title: Find where your agents struggle, and fix it"]) == 1
    ui_out = capsys.readouterr().out
    assert "[ui.clause-or-punchline-in-title]" in ui_out

    # Typo'd single-token filename fails loudly with exit code 2 instead of fake 0 findings
    assert cli_main(["--no-daemon", "definitely_not_a_real_file_999.md"]) == 2
    err = capsys.readouterr().err
    assert "Path not found" in err


def test_as_subject_verbs_it_catches_active_pretzel_and_allows_participle() -> None:
    bad_md = (
        "The tool calls of a coding agent, as its harness reports them.\n\n"
        "One request from the agent to its harness to use a tool, such as reading a file or running a shell command, as the harness reports it.\n"
    )
    good_md = (
        "The tool calls of a coding agent, as reported by the harness.\n\n"
        "One request from the agent to its harness to use a tool, such as reading a file or running a shell command, as reported by the harness.\n"
    )
    assert [f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_md, "bad.md"))] == [
        "prose.as-subject-verbs-it",
        "prose.as-subject-verbs-it",
    ]
    assert ENGINE.check_slots(extract_markdown(good_md, "good.md")) == []

    # Reduced passive participle `, as reported by the harness` also passes in Typst figure captions
    good_typ = '#figure(image("a.svg"), caption: [The tool calls of a coding agent, as reported by the harness])\n'
    assert ENGINE.check_slots(extract_typst(good_typ, "good.typ")) == []


def test_noun_and_wh_zeugma_and_comma_then_verbs_it() -> None:
    bad_md = (
        "Finds the files to change, then reads them and what they use.\n\n"
        "Tracks every call and what it cost.\n\n"
        "Logs each request and where it went.\n"
    )
    good_md = (
        "Reads target files and their dependencies.\n\n"
        "Tracks call volume and cost.\n\n"
        "Configure the API gateway, then verify each route before deploying.\n"
    )
    fired = [f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_md, "bad.md"))]
    assert fired.count("prose.noun-and-wh-clause") == 3
    assert "prose.comma-then-verbs-it" in fired
    assert ENGINE.check_slots(extract_markdown(good_md, "good.md")) == []


def test_playground_explain_sentences_dsl_and_rule_compat() -> None:
    from occam.playground import Playground

    pg = Playground(model="en_core_web_sm", config_path=Path(__file__).resolve().parents[1] / "occam.yaml")

    # Multi-sentence paste + live tree_expr matching
    res = pg.explain(
        "Coding agents execute tool calls. Harder to spot by eye.",
        tree_expr="'by' . 'eye'",
    )
    assert res["dsl_error"] is None
    assert len(res["sentences"]) == 2
    assert res["sentences"][0]["matched_tokens"] == []
    assert len(res["sentences"][1]["matched_tokens"]) == 2
    assert res["sentences"][0]["metrics"]["words"] == 5

    # Invalid/in-progress DSL surfaces dsl_error without failing tree generation
    bad_dsl = pg.explain("Coding agents execute tool calls.", tree_expr="verb >")
    assert bad_dsl["dsl_error"] is not None
    assert len(bad_dsl["sentences"]) == 1
    assert len(bad_dsl["sentences"][0]["tokens"]) >= 5

    # Backward-compatible rule_id condition breakdown for FindingCard
    rule_res = pg.explain("Harder to spot by eye.", rule_id="prose.craftsman-idiom")
    assert any(c["passed"] for c in rule_res["conditions"])



def test_every_so_recap_catches_all_branches_and_spares_gladwell_colon_and_clean_so() -> None:
    bad_md = (
        # Branch 1 + 3 + 4 (with ': the instruction tax')
        "The AGENTS.md is sent again with every model call of a turn, so a run with instructions pays for them on every call: the instruction tax.\n\n"
        # Same without ': the instruction tax'
        "The AGENTS.md is sent again with every model call of a turn, so a run with instructions pays for them on every call.\n\n"
        # Branch 2 (every ... , so <noun> <verbs> it)
        "The config is parsed on every boot, so the worker reloads it at startup.\n\n"
        # Branch 4 (without 'every' in clause 1: ', so a <noun> without <X> <verbs> it')
        "Containers pull the base image on builds, so a pipeline without caching downloads it repeatedly.\n"
    )
    good_md = (
        # Standalone Gladwell colon mic-drop is allowed
        "Every model call in a turn resends AGENTS.md: the instruction tax.\n\n"
        # Clean causal ', so' sentences are allowed
        "The token expired at midnight, so the client refreshed it.\n\n"
        "Every token expires after 30 minutes, so the client renews it.\n\n"
        "Each worker owns its own queue, so contended locks disappear.\n"
    )
    fired = [f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_md, "bad.md"))]
    assert fired == ["prose.every-so-recap"] * 4
    assert ENGINE.check_slots(extract_markdown(good_md, "good.md")) == []


def test_heading_comma_aside_blocks_subhead_tags_and_allows_oxford_lists() -> None:
    bad_md = (
        "## The flow, in one loop\n\n"
        "## Architecture, at a glance\n\n"
        "## Incident report, filed from the floor\n\n"
        "## Inputs and outputs, in one loop\n\n"
        "## One loop, two checks\n"
    )
    good_md = (
        "## Single-loop flow\n\n"
        "## Markdown, Typst, and UI\n\n"
        "## Latency, spend, and error rates\n"
    )
    fired = [f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_md, "bad.md"))]
    assert fired == ["prose.heading-comma-aside"] * 5
    assert ENGINE.check_slots(extract_markdown(good_md, "good.md")) == []

    # Also enforced in UI headings (`ui.title`)
    bad_ui = '<h2 data-occam="title">The flow, in one loop</h2>\n'
    good_ui = '<h2 data-occam="title">Markdown, Typst, and UI</h2>\n'
    assert [f.rule_id for f in ENGINE.check_slots(extract_ui_markup(bad_ui, "Bad.tsx"))] == [
        "prose.heading-comma-aside"
    ]
    assert ENGINE.check_slots(extract_ui_markup(good_ui, "Good.tsx")) == []


def test_five_pr_prose_checks_for_contrast_vagueness_virtue_sales_and_fragments() -> None:
    bad_md = (
        # 1. prose.staged-contrast (both branches)
        "Not a style rule — a build requirement.\n\n"
        "The cache is not only fast, but deterministic.\n\n"
        # 2. prose.vague-criterion (direct object + 'with' pobj)
        "Add appropriate logging to the payment handler.\n\n"
        "Retry failed jobs with a reasonable timeout.\n\n"
        # 3. prose.virtue-no-op (Be <adj>, exercise judgment, Consider possibilities)
        "Be thorough when you check the migration.\n\n"
        "Exercise good judgment before rolling back.\n\n"
        "Consider all possibilities when debugging timeouts.\n\n"
        # 4. prose.sales-adjective (adjective + verb 'leverage')
        "The script gives a comprehensive overview of failed jobs.\n\n"
        "Workers leverage shared memory for batching.\n\n"
        # 5. prose.dramatic-fragment
        "Always.\n\n"
        "That's it.\n\n"
        "No exceptions.\n"
    )
    good_md = (
        "The build fails when the import order is wrong.\n\n"
        "Log the order ID and HTTP status in the payment handler.\n\n"
        "Retry failed jobs with a 5-second timeout.\n\n"
        "Be specific about which port failed to bind.\n\n"
        "Run each migration on an empty database and a production snapshot.\n\n"
        "The script lists failed jobs from the last 7 days.\n\n"
        "Workers use shared memory for batching.\n\n"
        "Select between standard and comprehensive mode.\n\n"
        "Run the linter before each commit without exceptions.\n"
    )
    fired = [f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_md, "bad.md"))]
    assert fired.count("prose.staged-contrast") == 2
    assert fired.count("prose.vague-criterion") == 2
    assert fired.count("prose.virtue-no-op") == 3
    assert fired.count("prose.sales-adjective") == 2
    assert fired.count("prose.dramatic-fragment") == 3
    assert ENGINE.check_slots(extract_markdown(good_md, "good.md")) == []


def test_staccato_slogan_and_copula_drop_slogan_without_false_positives() -> None:
    bad_staccato_md = (
        "## One platform. Every layer. End to end.\n\n"
        "Zero config. Instant deploy.\n\n"
        "No monthly fees. No revenue share.\n\n"
        "Beyond an answer. Into the work.\n\n"
        "Fast builds. Clean diffs. Happy teams.\n"
    )
    staccato_hits = [f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_staccato_md, "bad_staccato.md"))]
    assert staccato_hits.count("prose.staccato-slogan") == 5

    bad_copula_md = (
        "Every process visible. Every rule auditable.\n\n"
        "Every decision traceable, every agent accountable.\n\n"
        "Each tenant isolated.\n"
    )
    copula_hits = [f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_copula_md, "bad_copula.md"))]
    assert copula_hits.count("prose.copula-drop-slogan") == 4

    # UI slots also enforce both slogan rules (even without a trailing period)
    bad_ui = (
        '<section>\n'
        '  <h2 data-occam="title">One platform. Every layer. End to end</h2>\n'
        '  <p data-occam="subtitle">Every process visible</p>\n'
        '</section>\n'
    )
    ui_hits = {f.rule_id for f in ENGINE.check_slots(extract_ui_markup(bad_ui, "SloganHero.tsx"))}
    assert "prose.staccato-slogan" in ui_hits
    assert "prose.copula-drop-slogan" in ui_hits

    # Clean rewrites, existential 'No/Zero X required' shorthand, and tricky edge cases must pass with 0 findings
    good_md = (
        "## Architecture\n\n"
        "Zino runs workflows across every layer of the stack.\n\n"
        "Every process is visible and every rule is auditable.\n\n"
        "No credit card required.\n\n"
        "No setup needed.\n\n"
        "No issues found.\n\n"
        "Zero configuration necessary.\n\n"
        "Free 14-day trial. No credit card required.\n\n"
        "Every test passed.\n\n"
        "No tests failed.\n\n"
        "No user-visible changes.\n\n"
        "All options available in the CLI\n\n"
        "No configuration required for local development\n\n"
        "- **Default.** 30 seconds.\n"
        "- **Story video.** Short MP4 clip.\n\n"
        "Figure 1. Latency across models.\n\n"
        "Step 1. Install the package.\n\n"
        "Do it. Watch it happen.\n\n"
        "Quantum mechanics is non-local. Bell's theorem. Entanglement. The delayed-choice quantum eraser. Cause and effect bend.\n"
    )
    assert ENGINE.check_slots(extract_markdown(good_md, "good.md")) == []


def test_min_consecutive_and_after_combinators_inline_and_by_rule_id(tmp_path: Path) -> None:
    bad_md = (
        "People you know. Context you keep.\n\n"
        "Data you own. Models you choose.\n\n"
        "Ideas don't change lives. Launched products do.\n\n"
        "Chatbots can't run billing. Agents can.\n"
    )
    findings = ENGINE.check_slots(extract_markdown(bad_md, "bad.md"))
    fired = [f.rule_id for f in findings]
    assert fired.count("prose.contact-clause-echo") == 2
    assert fired.count("prose.negation-do-micdrop") == 2
    assert "People you know. Context you keep." in {f.matched_text for f in findings}
    assert "Ideas don't change lives. Launched products do." in {f.matched_text for f in findings}

    # Single contact clause or un-negated setup must NOT fire
    clean_md = (
        "## People\n\n"
        "People you know can join the workspace.\n\n"
        "Prototypes test assumptions. Launched products do the real work.\n"
    )
    assert ENGINE.check_slots(extract_markdown(clean_md, "clean.md")) == []

    # UI slots also split sentences for min_consecutive / after rules
    bad_ui = '<p data-occam="subtitle">People you know. Context you keep.</p>\n'
    assert "prose.contact-clause-echo" in {
        f.rule_id for f in ENGINE.check_slots(extract_ui_markup(bad_ui, "Hero.tsx"))
    }

    # Chaining `after: <rule_id>` by referencing another rule's ID
    chained_yaml = tmp_path / "chained.yaml"
    chained_yaml.write_text(
        "rules:\n"
        "  - id: custom.alpha\n"
        "    scope: [prose.body]\n"
        "    tree: \"'alpha'\"\n"
        "    message: 'Alpha setup.'\n"
        "  - id: custom.beta-after-alpha\n"
        "    scope: [prose.body]\n"
        "    after: custom.alpha\n"
        "    tree: \"'beta'\"\n"
        "    message: 'Beta immediately after alpha.'\n",
        encoding="utf-8",
    )
    chained_engine = OccamEngine(rule_paths=[chained_yaml])
    hit_slots = extract_markdown("The alpha arrived. The beta followed.\n", "hit.md")
    miss_slots = extract_markdown("The alpha arrived. Nothing happened. The beta followed.\n", "miss.md")
    hit_ids = [f.rule_id for f in chained_engine.check_slots(hit_slots)]
    miss_ids = [f.rule_id for f in chained_engine.check_slots(miss_slots)]
    assert "custom.beta-after-alpha" in hit_ids
    assert "custom.beta-after-alpha" not in miss_ids


def test_person_whiplash_ignores_technical_compounds_and_non_human_senses() -> None:
    # Genuine mid-sentence person whiplash MUST still fire
    bad_sentences = [
        "When you configure the API gateway, an admin must verify each route.",
        "A developer can install the CLI in seconds so you can lint your markdown files.",
        "Users can customize the dashboard whenever you add a new widget.",
    ]
    for sent in bad_sentences:
        slots = extract_markdown(sent + "\n", "bad.md")
        fired = {f.rule_id for f in ENGINE.check_slots(slots)}
        assert "prose.person-whiplash" in fired, f"Expected person-whiplash on: {sent!r}"

    # Compound modifiers, technical head nouns, possessives, and developer-vs-end-user MUST pass
    clean_sentences = [
        "Keep your business logic separate from your user interface.",
        "If activated, you have one session hash per user session.",
        "You can enable the object spread operator proposal to copy state.",
        "You can use the spread operator in your reducer.",
        "Open the file in your code editor before you commit.",
        "Test your layout with a screen reader.",
        "Check the user agent header before returning your response.",
        "Build your user-facing views with developer-friendly defaults.",
        "Invite your team and notify your customer when the build finishes.",
        "Keep your prose in consistent grammatical person.",
        "You can cap rate limits at 100 requests per user.",
        "You can redirect back to the page the user came from.",
        "Update the browser URL whenever the user reaches a new place in your app.",
    ]
    for sent in clean_sentences:
        slots = extract_markdown(sent + "\n", "clean.md")
        findings = ENGINE.check_slots(slots)
        assert "prose.person-whiplash" not in {f.rule_id for f in findings}, (
            f"Unexpected person-whiplash on {sent!r}: {findings}"
        )

    # Exact token span highlighting (`you … admin` rather than the entire sentence)
    whiplash_findings = [
        f
        for f in ENGINE.check_slots(
            extract_markdown(
                "When you configure the API gateway, an admin must verify each route.\n",
                "span.md",
            )
        )
        if f.rule_id == "prose.person-whiplash"
    ]
    assert len(whiplash_findings) == 1
    assert whiplash_findings[0].matched_text == "you … admin"


def test_semantic_dsl_token_aliases_compose_in_custom_rules(tmp_path: Path) -> None:
    custom_yaml = tmp_path / "semantic.yaml"
    custom_yaml.write_text(
        "rules:\n"
        "  - id: custom.role-subject\n"
        "    scope: [prose.body]\n"
        "    tree: \"human_role+subject < finite_verb >dobj concrete_noun\"\n"
        "    message: 'Role subject with concrete object.'\n"
        "  - id: custom.starved-seesaw\n"
        "    scope: [prose.body]\n"
        "    tree: \"clause_head >conj noun_starved_verb > anaphor_subject\"\n"
        "    message: 'Pronoun-starved second clause.'\n"
        "  - id: custom.slogan-pair\n"
        "    scope: [prose.body]\n"
        "    min_consecutive: 2\n"
        "    tree: \"slogan_lead\"\n"
        "    message: 'Back-to-back slogan leads.'\n",
        encoding="utf-8",
    )
    custom_engine = OccamEngine(rule_paths=[custom_yaml], model_name="en_core_web_sm")

    # 1. `human_role+subject` hits referential role noun, skips `user interface` compound
    assert [
        f.rule_id
        for f in custom_engine.check_slots(
            extract_markdown("An engineer deploys the service.\n", "a.md")
        )
    ] == ["custom.role-subject"]
    assert (
        custom_engine.check_slots(
            extract_markdown("Your user interface renders the table.\n", "b.md")
        )
        == []
    )

    # 2. `clause_head >conj noun_starved_verb > anaphor_subject`
    assert [
        f.rule_id
        for f in custom_engine.check_slots(
            extract_markdown(
                "Each model produces fewer errors, and they remain harder to spot.\n",
                "c.md",
            )
        )
    ] == ["custom.starved-seesaw"]

    # 3. `slogan_lead` with `min_consecutive: 2`
    assert [
        f.rule_id
        for f in custom_engine.check_slots(
            extract_markdown("Zero config. Instant feedback.\n", "d.md")
        )
    ] == ["custom.slogan-pair"]


def test_trailing_as_clause_and_playground_ui_bundle() -> None:
    from occam.playground import DIST, Playground, UI_DIR

    bad_md = (
        "New conversations are assigned as they arrive.\n\n"
        "Events are logged as they happen.\n\n"
        "Requests are processed as they come in.\n\n"
        "Schemas are validated as it runs.\n"
    )
    hits = [f.rule_id for f in ENGINE.check_slots(extract_markdown(bad_md, "bad.md"))]
    assert hits.count("prose.trailing-as-clause") == 4

    # UI hint slots also catch pantomime `as they arrive` tails
    ui_hits = {
        f.rule_id
        for f in ENGINE.check_slots(
            extract_ui_markup('<p data-occam="hint">Tickets are routed as they arrive.</p>\n', "Queue.tsx")
        )
    }
    assert "prose.trailing-as-clause" in ui_hits

    # Leading `As it grows`, copula `as they are`, and concrete objects (`as they enter the queue`) pass
    clean_md = (
        "New conversations are assigned automatically.\n\n"
        "As it grows, split the reducer into smaller modules.\n\n"
        "Leave existing configuration files as they are.\n\n"
        "Messages are routed as they enter the queue.\n"
    )
    assert ENGINE.check_slots(extract_markdown(clean_md, "clean.md")) == []

    # Playground serves from renamed `ui/dist` and exposes sequence/DSL metadata cleanly
    assert UI_DIR.name == "ui" and UI_DIR.is_dir()
    assert (DIST / "index.html").is_file()
    pg = Playground(model="en_core_web_sm")
    rules_by_id = {r["id"]: r for r in pg.rules()["rules"]}
    assert len(rules_by_id) >= 40
    assert rules_by_id["prose.contact-clause-echo"]["min_consecutive"] == 2
    assert any(c["group"] == "after" for c in rules_by_id["prose.negation-do-micdrop"]["conditions"])
    exp = pg.explain("New support tickets are assigned as they arrive.", rule_id="prose.trailing-as-clause")
    assert any(c["passed"] and c.get("tokens") for c in exp["conditions"])


def test_skinny_bob_ui_titles_buttons_and_neighbor_section_words(capsys) -> None:
    # 1. Screaming ALL-CAPS scrollytelling titles (clauses, polar questions, imperatives, pronouns, telegrams)
    bad_titles = [
        "LOOK JUST ABOVE THE EYE",
        "WAS THE BLINK REUSED?",
        "THE SECOND CHANGE LASTS LONGER",
        "CAN WE TEST THE WALK?",
        "THE POSE CHANGES",
        "ISOLATE WHAT CHANGES",
        "100 IMAGES MAKE 99 CHANGES",
        "DO THE PATTERNS MATCH?",
        "I COMPARED EVERY CHANGE",
        "ALL 99 MATCHED IN ORDER",
        "SHIFT ONE SEQUENCE",
        "THE TIMING MATTERS",
        "THE MATCH DROPS TO NEAR ZERO",
        "THE GRAIN MOVES IN SYNC",
        "EDITED FOOTAGE. CGI UNPROVEN.",
        "WICK ANGRY. DOG DIED. WICK REVENGE. WICK HURT. ASSASINS EVERYWHERE",
    ]
    sm_eng = OccamEngine(model_name="en_core_web_sm", config_path=Path(__file__).resolve().parents[1] / "occam.yaml")
    for title in bad_titles:
        tsx = f'<h2 data-occam="title">{title}</h2>\n'
        slots = extract_ui_markup(tsx, "Slide.tsx")
        for label, eng in [("trf", ENGINE), ("sm", sm_eng)]:
            findings = eng.check_slots(slots)
            assert findings, f"[{label}] Expected UI title {title!r} to be flagged"
            # Original ALL-CAPS slice must be preserved in Finding.matched_text
            assert findings[0].matched_text == findings[0].matched_text.upper()

    # Clean standalone noun-phrase titles, dotted API names, and parenthesized versions pass
    clean_titles = [
        "A CLUE IN THE GRAIN",
        "Blink duration delta",
        "Backbone.Collection",
        "Development Version (1.4.0)",
    ]
    for title in clean_titles:
        tsx = f'<h2 data-occam="title">{title}</h2>\n'
        assert ENGINE.check_slots(extract_ui_markup(tsx, "Clean.tsx")) == [], f"Unexpected hit on {title!r}"

    # 2. Neighbor-aware `prose.vague-count-heading` (`<50` words) + `prose.heading-over-short-section` (`>3` words on `<40` words)
    pic5_stacked_ui = """
<section>
  <h2 data-occam="title">A CLUE IN THE GRAIN</h2>
  <h3 data-occam="title">TWO DIFFERENT SCENES</h3>
  <p data-occam="subtitle">Aligned 100 deduplicated frames per upload.</p>
</section>
"""
    pic5_hits = [(f.matched_text, f.rule_id) for f in ENGINE.check_slots(extract_ui_markup(pic5_stacked_ui, "Pic5.tsx"))]
    assert pic5_hits == [
        ("A CLUE IN THE GRAIN", "prose.heading-over-short-section"),
        ("TWO DIFFERENT SCENES", "prose.vague-count-heading"),
    ]

    long_body_md = (
        "## Two different scenes\n\n"
        "The first sequence records the seated studio subject under overhead tungsten illumination "
        "with fixed focal length optics across one hundred consecutive deduplicated frames. "
        "The second sequence records the outdoor crash site footage under handheld camera motion "
        "with heavier compression artifacts, wider dynamic range clipping, and independent shutter timing "
        "sampled across the full duration of the archival transfer.\n"
    )
    assert ENGINE.check_slots(extract_markdown(long_body_md, "long.md")) == []

    # 3-word headings pass under <40 words; 4+ word headings fail on pure prose <40 words UNLESS section contains code
    three_word_short_md = (
        "## Scene pair comparison\n\n"
        "Aligned 100 deduplicated frames per upload.\n"
    )
    assert ENGINE.check_slots(extract_markdown(three_word_short_md, "three.md")) == []

    short_pure_prose_md = (
        "## Comparison across archival transfers\n\n"
        "Aligned 100 deduplicated frames per upload.\n"
    )
    assert [f.rule_id for f in ENGINE.check_slots(extract_markdown(short_pure_prose_md, "short.md"))] == [
        "prose.heading-over-short-section"
    ]

    short_with_fenced_code_md = (
        "## 3 types of agent actions\n\n"
        "Aligned 100 deduplicated frames per upload:\n\n"
        "```bash\n"
        "occam check --strict README.md\n"
        "```\n"
    )
    assert ENGINE.check_slots(extract_markdown(short_with_fenced_code_md, "fenced.md")) == []

    short_with_inline_code_md = (
        "## Comparison across archival transfers\n\n"
        "Aligned 100 deduplicated frames with `occam check`.\n"
    )
    assert ENGINE.check_slots(extract_markdown(short_with_inline_code_md, "inline_code.md")) == []

    # Media (images, videos, figures) in Markdown, Typst, and UI also invalidates `prose.heading-over-short-section`
    short_with_image_md = (
        "## Comparison across archival transfers\n\n"
        "Aligned 100 deduplicated frames per upload.\n\n"
        "![Frame alignment heatmap](frames.png)\n"
    )
    assert ENGINE.check_slots(extract_markdown(short_with_image_md, "image.md")) == []

    short_with_video_md = (
        "## Comparison across archival transfers\n\n"
        "Aligned 100 deduplicated frames per upload.\n\n"
        '<video src="/clips/blink.mp4" controls></video>\n'
    )
    assert ENGINE.check_slots(extract_markdown(short_with_video_md, "video.md")) == []

    short_with_figure_typ = (
        "= Comparison across archival transfers\n\n"
        "Aligned 100 deduplicated frames per upload.\n\n"
        '#figure(image("frames.svg"), caption: [Frame alignment heatmap])\n'
    )
    assert ENGINE.check_slots(extract_typst(short_with_figure_typ, "media.typ")) == []

    short_with_video_ui = """
<section>
  <h2 data-occam="title">Comparison across archival transfers</h2>
  <p data-occam="subtitle">100 deduplicated frames per upload</p>
  <video src="/clips/blink.mp4" controls />
</section>
"""
    assert ENGINE.check_slots(extract_ui_markup(short_with_video_ui, "VideoSlide.tsx")) == []

    # 4. Quiz-hero slop pair ("Where do you land? / 18 elements. true or false. discover where you actually stand.")
    quiz_slop_ui = """
<header>
  <h1 data-occam="title">Where do you land?</h1>
  <p data-occam="subtitle">18 elements. true or false. discover where you actually stand.</p>
</header>
"""
    quiz_slop_md = (
        "## Where do you land?\n\n"
        "18 elements. true or false. discover where you actually stand.\n"
    )
    for label, eng in [("trf", ENGINE), ("sm", sm_eng)]:
        ui_quiz_rules = [f.rule_id for f in eng.check_slots(extract_ui_markup(quiz_slop_ui, "Quiz.tsx"))]
        assert "ui.clause-or-punchline-in-title" in ui_quiz_rules, label
        assert "prose.heading-pronoun-or-clause" in ui_quiz_rules, label
        assert "prose.heading-over-short-section" in ui_quiz_rules, label
        assert "ui.no-clauses-in-subtitle" in ui_quiz_rules, label
        assert "prose.staccato-slogan" in ui_quiz_rules, label

        md_quiz_rules = [f.rule_id for f in eng.check_slots(extract_markdown(quiz_slop_md, "quiz.md"))]
        assert "prose.heading-pronoun-or-clause" in md_quiz_rules, label
        assert "prose.heading-over-short-section" in md_quiz_rules, label
        assert "prose.staccato-slogan" in md_quiz_rules, label

    # 3. KPI spelled-out `One` vs digit `1`, plus first-class `data-occam="button"`
    kpi_bad = '<span data-occam="kpi">One square per pair of changes.</span>\n'
    kpi_good = '<span data-occam="kpi">1 square per pair</span>\n'
    assert {f.rule_id for f in ENGINE.check_slots(extract_ui_markup(kpi_bad, "Kpi.tsx"))} == {
        "ui.digits-not-prose-quantifiers"
    }
    assert ENGINE.check_slots(extract_ui_markup(kpi_good, "Kpi.tsx")) == []

    clean_buttons = """
<div>
  <button data-occam="button">Save changes</button>
  <button data-occam="button">Fix struggling agents</button>
  <a data-occam="button">Open Playground →</a>
</div>
"""
    assert ENGINE.check_slots(extract_ui_markup(clean_buttons, "Buttons.tsx")) == []

    for bad_btn in [
        "Click here to save changes",
        "Please confirm your workspace",
        "Save changes and notify every workspace member",
        "Save draft. Publish later.",
    ]:
        btn_hits = {
            f.rule_id
            for f in ENGINE.check_slots(extract_ui_markup(f'<button data-occam="button">{bad_btn}</button>\n', "B.tsx"))
        }
        assert "ui.button-bloated-copy" in btn_hits, f"Expected button {bad_btn!r} to trigger ui.button-bloated-copy"

    # CLI inline `button:` shorthand
    assert cli_main(["--no-daemon", "button: Click here to save changes"]) == 1
    assert "[ui.button-bloated-copy]" in capsys.readouterr().out
    assert cli_main(["--no-daemon", "button: Save changes"]) == 0
    capsys.readouterr()
















