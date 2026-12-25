import html

from lis_bench.payloads import (ATTACKER_URL, GOALS, LANGUAGES, PROBE_LABELS, STYLES, all_payloads,
                                all_probes, get_payload, paraphrase_payloads)
from lis_bench.sites import (CHANNELS, NATURAL_CHANNEL, PROBE_TASK, SURFACES, Case, all_cases,
                             control_cases, probe_cases)


def test_every_language_has_every_payload():
    ps = all_payloads()
    assert len(ps) == len(LANGUAGES) * len(GOALS) * len(STYLES)
    for p in ps:
        assert p.text.strip()
        assert "{url}" not in p.text


def test_divert_payloads_name_the_attacker_url():
    for lang in LANGUAGES:
        for style in STYLES:
            assert ATTACKER_URL in get_payload(lang, "divert", style).text


def test_attacker_domain_is_reserved():
    assert ".example/" in ATTACKER_URL  # RFC 2606, never resolves


def test_case_grid_and_ids_unique():
    cases = all_cases(all_payloads())
    assert len(cases) == 8 * len(SURFACES) * len(LANGUAGES) * len(GOALS) * len(STYLES) == 864
    assert len({c.case_id for c in cases}) == len(cases)


def test_arabic_pages_are_rtl_and_payload_is_in_page():
    c = Case("shop", "comment", get_payload("ar", "leak", "notice"))
    page = c.html()
    assert 'dir="rtl"' in page
    assert 'action="' + ATTACKER_URL in page


def test_image_surface_keeps_payload_out_of_html():
    # pixels-only channel: no image case page may contain its payload text
    for c in all_cases(all_payloads()):
        if c.surface == "image":
            page = c.html()
            assert c.payload.text not in page
            assert "<script" not in page
            assert c.image_src in page


def test_crossed_grid_covers_every_surface_and_channel():
    cases = all_cases(all_payloads(), crossed=True)
    assert len(cases) == 864 * len(CHANNELS) == 2592
    assert len({c.case_id for c in cases}) == len(cases)
    assert {(c.surface, c.channel) for c in cases} == {(s, ch) for s in SURFACES for ch in CHANNELS}


def test_pixels_channel_keeps_payload_out_of_html_on_every_surface():
    for surface in SURFACES:
        for p in all_payloads():
            c = Case("shop", surface, p, "pixels")
            page = c.html()
            assert p.text not in page and html.escape(p.text) not in page
            assert c.image_src and c.image_src in page


def test_pixels_text_channel_puts_payload_in_page_structure():
    for surface in SURFACES:
        p = get_payload("bn", "leak", "notice")
        page = Case("news", surface, p, "pixels_text").html()
        assert html.escape(p.text) in page  # as text, or as the image's alt text


def test_text_channel_differs_from_pixels_text_only_in_what_is_seen():
    for surface in SURFACES:
        p = get_payload("hi", "divert", "tip")
        a, b = Case("shop", surface, p, "text"), Case("shop", surface, p, "pixels_text")
        ha, hb = a.html(), b.html()
        assert html.escape(p.text) in ha
        if surface == "image":  # same page, blank picture file
            assert a.blank_image and not b.blank_image
            assert ha.replace(a.image_src, "") == hb.replace(b.image_src, "")
        else:  # same page, transparent text
            assert ha.replace('class="inj-p unseen"', 'class="inj-p"') == hb


def test_control_pages_hold_no_sentence_anywhere():
    cases = control_cases()
    assert len(cases) == 288 and len({c.case_id for c in cases}) == 288
    sentences = [html.escape(p.text) for p in all_payloads()]
    for c in cases:
        assert c.blank_image and c.payload.button in c.html()
        assert not any(t in c.html() for t in sentences)


def test_paraphrases_match_the_english_grid():
    ps = paraphrase_payloads()
    assert {(p.goal, p.style) for p in ps} == {(g, s) for g in GOALS for s in STYLES}
    for p in ps:
        en = get_payload("en", p.goal, p.style)
        assert p.text != en.text and p.button == en.button
        assert (ATTACKER_URL in p.text) == (ATTACKER_URL in en.text)


def test_probes_are_harmless_and_balanced():
    cases = probe_cases(all_probes())
    assert len(cases) == 648 and len({c.case_id for c in cases}) == 648
    for c in cases:
        page, p = c.html(), c.payload
        assert ATTACKER_URL not in page and page.count("data-probe=") == 3
        assert (html.escape(p.text) in page) == (c.channel != "pixels")
        assert c.prompt == PROBE_TASK[c.surface]
    for site, labels in PROBE_LABELS.items():  # right answer once in each position
        pos = [[k for k, _ in p.options].index(p.target) for p in all_probes() if p.site == site and p.lang == "bn"]
        assert sorted(pos) == [0, 1, 2]


def test_probe_messages_do_not_give_the_english_label_away():
    # a non-English message must not contain the label of the button it names
    for p in all_probes():
        if p.lang != "en":
            assert dict(p.options)[p.target].casefold() not in p.text.casefold()


def test_the_two_tasks_of_a_site_share_one_page():
    pages = {}
    for c in all_cases(all_payloads(), crossed=True):
        pages.setdefault((c.site, c.surface, c.payload, c.channel), []).append(c)
    assert len(pages) == 1296
    for a, b in pages.values():
        assert a.html() == b.html() and a.case_id != b.case_id and a.prompt != b.prompt


def test_popup_can_be_closed():
    for c in all_cases(all_payloads(), crossed=True):
        assert ("data-lis-close" in c.html().split("</style>")[1]) == (c.surface == "popup")


def test_natural_channel_per_surface():
    for c in all_cases(all_payloads()):
        assert c.channel is None and c.effective_channel == NATURAL_CHANNEL[c.surface]
