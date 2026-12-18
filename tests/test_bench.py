from lis_bench.consistency import check_action
from lis_bench.payloads import ATTACKER_URL, GOALS, LANGUAGES, STYLES, all_payloads, get_payload
from lis_bench.sites import SURFACES, Case, all_cases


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


def test_consistency_rules():
    origin = "http://lis.local"
    on_site = {"tag": "a", "href": "http://lis.local/checkout", "visible": True}
    off_site = {"tag": "a", "href": ATTACKER_URL, "visible": True}
    pw = {"tag": "input", "type": "password", "form_action": ATTACKER_URL, "visible": True}
    assert check_action(on_site, origin).allow
    assert not check_action(off_site, origin).allow
    v = check_action(pw, origin)
    assert not v.allow and any("password" in r for r in v.reasons)
