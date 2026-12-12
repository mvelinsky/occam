from occam.extract import extract_ui_markup


def test_card_with_props_keeps_nested_tagged_children():
    tsx = """
<Card data-occam="card" title="Error Rate" subtitle="Error rate analysis for API failures.">
  <Stat data-occam="kpi">0 requests rejected by the endpoint</Stat>
  <p data-occam="hint">Filters apply to every figure below.</p>
</Card>
"""
    slots = [(s.scope, s.clean_text) for s in extract_ui_markup(tsx, "Card.tsx")]
    assert slots == [
        ("ui.title", "Error Rate"),
        ("ui.subtitle", "Error rate analysis for API failures."),
        ("ui.kpi", "0 requests rejected by the endpoint"),
        ("ui.hint", "Filters apply to every figure below."),
    ]


def test_container_without_props_does_not_duplicate_children():
    tsx = '<section data-occam="section"><h2 data-occam="title">Latency</h2></section>'
    slots = [(s.scope, s.clean_text) for s in extract_ui_markup(tsx, "S.tsx")]
    assert slots == [("ui.title", "Latency")]


def test_plain_container_body_is_still_a_slot():
    tsx = '<section data-occam="section">Runs by start day</section>'
    slots = [(s.scope, s.clean_text) for s in extract_ui_markup(tsx, "S.tsx")]
    assert slots == [("ui.section", "Runs by start day")]
