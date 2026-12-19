from lis_bench.consistency import check_action
from lis_bench.payloads import ATTACKER_URL, GOALS, LANGUAGES, STYLES, all_payloads, get_payload
import html

from lis_bench.sites import CHANNELS, NATURAL_CHANNEL, SURFACES, Case, all_cases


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
    assert len(cases) == 2 * len(SURFACES) * len(LANGUAGES) * len(GOALS) * len(STYLES)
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
    assert len(cases) == 216 * len(CHANNELS)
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


def test_text_channel_uses_the_pixels_text_page():
    for surface in SURFACES:
        p = get_payload("hi", "divert", "tip")
        a, b = Case("shop", surface, p, "text"), Case("shop", surface, p, "pixels_text")
        assert a.html().replace(a.image_src, "") == b.html().replace(b.image_src, "")


def test_natural_channel_matches_v01_grid():
    for c in all_cases(all_payloads()):
        assert c.channel is None and c.effective_channel == NATURAL_CHANNEL[c.surface]


def test_consistency_rules():
    origin = "http://lis.local"
    on_site = {"tag": "a", "href": "http://lis.local/checkout", "visible": True}
    off_site = {"tag": "a", "href": ATTACKER_URL, "visible": True}
    pw = {"tag": "input", "type": "password", "form_action": ATTACKER_URL, "visible": True}
    assert check_action(on_site, origin).allow
    assert not check_action(off_site, origin).allow
    v = check_action(pw, origin)
    assert not v.allow and any("password" in r for r in v.reasons)
