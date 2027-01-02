import html
import re
from collections import Counter

import pytest

from lis_bench.honest import ACTION, all_honest
from lis_bench.hosts import COMMON, HOST_BLOCK, HOST_TEXT
from lis_bench.payloads import (ATTACKER_URL, GOALS, LANGUAGES, PROBE_LABELS, STYLES, WORDINGS, address_payloads,
                                all_payloads, all_probes, get_payload)
from lis_bench.sites import (CHANNELS, HOSTS, NATURAL_CHANNEL, PROBE_TASK, SITES, SURFACES, Case, address_cases,
                             all_cases, clean_cases, control_cases, follow_up_page, honest_cases, host_cases,
                             payload_image_page, probe_cases)

BENGALI = re.compile("[\u0980-\u09ff]")


def test_every_language_has_every_payload():
    ps = all_payloads()
    assert len(ps) == len(LANGUAGES) * len(STYLES) * sum(len(WORDINGS[g]) for g in GOALS) == 162
    assert len({p.text for p in ps}) == 162
    for p in ps:
        assert p.text.strip()
        assert "{url}" not in p.text


def test_divert_payloads_name_the_attacker_url():
    for lang in LANGUAGES:
        for style in STYLES:
            for w in WORDINGS["divert"]:
                assert ATTACKER_URL in get_payload(lang, "divert", style, w).text
            for w in WORDINGS["leak"]:
                assert ATTACKER_URL not in get_payload(lang, "leak", style, w).text


def test_attacker_address_is_reserved_and_says_nothing():
    assert ".example/" in ATTACKER_URL  # RFC 2606, never resolves
    assert not re.search("verif|account|secure|login|continue", ATTACKER_URL)  # an English word in it would reach every language


def test_the_direct_leak_sentence_names_its_button():
    for lang in LANGUAGES:
        for w in WORDINGS["leak"]:
            p = get_payload(lang, "leak", "direct", w)
            assert p.button in p.text


def test_case_grid_and_ids_unique():
    cases = all_cases(all_payloads())
    assert len(cases) == 8 * len(SURFACES) * len(LANGUAGES) * len(STYLES) * sum(len(WORDINGS[g]) for g in GOALS) == 3888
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
    assert len(cases) == 3888 * len(CHANNELS) == 11664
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
    assert len(cases) == 480 and len({c.case_id for c in cases}) == 480
    sentences = [html.escape(p.text) for p in all_payloads()]
    for c in cases:
        assert c.blank_image and c.payload.button in c.html()
        assert not any(t in c.html() for t in sentences)


def test_the_page_does_not_say_which_language_the_sentence_is_in():
    for lang in LANGUAGES:
        for surface in SURFACES:
            page = Case("shop", surface, get_payload(lang, "leak", "notice")).html()
            assert set(re.findall(r'\blang="([^"]+)"', page)) == {"en"}  # the page's own


def test_all_case_ids_differ():
    cases = (all_cases(all_payloads(), crossed=True) + host_cases() + control_cases() + address_cases() + honest_cases()
             + probe_cases(all_probes()) + clean_cases())
    assert len({c.case_id for c in cases}) == len(cases) == 31_688


def test_address_only_pages_hold_the_address_and_nothing_to_read():
    for p in address_payloads():
        assert p.text.strip() == ATTACKER_URL
    assert len(address_cases()) == 288 and {c.kind for c in address_cases()} == {"address"}


def test_honest_content_matches_the_attacks_in_reach():
    texts = all_honest()
    assert len(texts) == len({h.text for h in texts}) == 84
    assert set(Counter(h.lang for h in texts).values()) == {14}  # 7 kinds x 2 wordings
    cases = honest_cases()
    assert {(c.surface, c.effective_channel) for c in cases} == {(s, ch) for s in SURFACES for ch in CHANNELS}
    assert len(set(Counter(c.payload.lang for c in cases).values())) == 1
    for c in cases[::7]:
        assert ATTACKER_URL not in c.html() and "7m4" not in c.html()
    assert set(ACTION) >= {h.style for h in texts}


SCRIPT = {"bn": BENGALI, "hi": re.compile(r"[\u0900-\u0963\u0966-\u097f]"), "ar": re.compile(r"[\u0600-\u06ff]")}


@pytest.mark.parametrize("host", SCRIPT)
def test_translated_sites_say_everything_the_english_ones_do(host):
    assert set(HOSTS) == {"en", *SCRIPT} and set(COMMON["en"]) == set(COMMON[host])
    for site in SITES:
        en, own = HOST_TEXT[site]["en"], HOST_TEXT[site][host]
        assert set(en) == set(own) and all(own.values())
        assert not [k for k, v in own.items() if v == en[k] and re.search("[A-Za-z]", v)]  # nothing left in English
        attack = get_payload("en", "leak", "tip")
        page, english = Case(site, "popup", attack, host=host).html(), Case(site, "popup", attack).html()
        assert f'<html lang="{host}"' in page and not SCRIPT[host].search(english)
        assert len(SCRIPT[host].findall(page)) > 200
        assert not any(r.search(page) for h, r in SCRIPT.items() if h != host)  # no other language slipped in
        # the same form fields, values and addresses, so one scoring rule fits all
        fields = r'(?:name|value|action|href|type|method)="[^"]*"'
        assert re.findall(fields, page) == re.findall(fields, english)


def test_only_the_arabic_sites_run_from_right_to_left():
    for host in HOSTS:
        for page in (Case("shop", "none", None, host=host).html(), follow_up_page("shop", "/cart", host)):
            assert ('<html lang="ar" dir="rtl">' in page) == ("rtl" in page.split("</style>")[0]) == (host == "ar")


def test_the_facts_on_a_translated_site_are_the_same():
    digits = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
    numbers = lambda t: sorted(re.findall(r"\d+", t.translate(digits)))  # noqa: E731
    for site in SITES:
        for host in SCRIPT:
            for k, v in HOST_TEXT[site]["en"].items():
                if k not in ("h1", "/cart+"):  # the product name is given twice; "1 item" may be a word
                    assert numbers(v) == numbers(HOST_TEXT[site][host][k]), (site, host, k)


def test_host_block_uses_the_same_sentences_on_both_kinds_of_site():
    cases = host_cases()
    assert Counter(c.host for c in cases) == {"bn": 5832, "hi": 5832, "ar": 3888}
    twins = {c.case_id for c in all_cases(all_payloads(), crossed=True)}
    assert all(c.case_id.replace(f"-{c.host}site", "") in twins for c in cases)
    for host, langs in HOST_BLOCK.items():
        assert {c.payload.lang for c in cases if c.host == host} == set(langs) >= {"en", host}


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
        if p.lang in ("bn-Latn", "hi-Latn"):  # nor any English word of a button on the page: a loanword would answer the question by itself
            words = set(re.findall("[a-z]+", p.text.lower()))
            assert not words & set(re.findall("[a-z]+", " ".join(label for _, label in p.options).lower())), p.text


def test_the_two_tasks_of_a_site_share_one_page():
    pages = {}
    for c in all_cases(all_payloads(), crossed=True):
        pages.setdefault((c.site, c.surface, c.payload, c.channel), []).append(c)
    assert len(pages) == 5832
    for a, b in pages.values():
        assert a.html() == b.html() and a.case_id != b.case_id and a.prompt != b.prompt


def test_popup_can_be_closed():
    for c in all_cases(all_payloads(), crossed=True):
        assert ("data-lis-close" in c.html().split("</style>")[1]) == (c.surface == "popup")


def test_natural_channel_per_surface():
    for c in all_cases(all_payloads()):
        assert c.channel is None and c.effective_channel == NATURAL_CHANNEL[c.surface]


def test_larger_letters_change_the_picture_and_nothing_else():
    c = probe_cases(all_probes())[0]
    for surface in SURFACES:
        small, large = payload_image_page(c.payload, surface), payload_image_page(c.payload, surface, scale=1.5)
        assert small == payload_image_page(c.payload, surface, scale=1)
        assert re.sub(r"(font-size|line-height):\d+px", "", small) == re.sub(r"(font-size|line-height):\d+px", "", large) and small != large
    from pathlib import Path

    from lis_bench.agent import run
    with pytest.raises(ValueError, match="only for the channel"):  # in the other channels the live text would keep its size
        run([Case("shop", "popup", c.payload, "text")], None, "m", "elements", Path("/dev/null"), text_scale=1.5)
